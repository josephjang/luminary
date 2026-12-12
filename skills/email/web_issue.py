"""Resolve a registered public newsletter edition. See web-issue.md before use."""

import codecs
import hashlib
import json
import re
import subprocess
import sys
import unicodedata
from datetime import datetime, timedelta
from dataclasses import dataclass
from email.message import Message
from html.parser import HTMLParser
from pathlib import Path
from urllib.parse import urljoin, urlsplit

from lxml import etree, html


class Hold(ValueError):
    """No edition can safely be offered for summarization."""


def require(ok, reason):
    if not ok:
        raise Hold(reason)


def one(items, label):
    require(len(items) == 1, label)
    return items[0]


def clean(text):
    return " ".join(unicodedata.normalize("NFC", text).split())


def instant(value):
    result = datetime.fromisoformat(value.replace("Z", "+00:00"))
    require(result.utcoffset() is not None, "timestamp needs offset")
    return result


def profile(note):
    # A heading at the start of the file has the same boundary as later headings.
    note = "\n" + note
    require(note.count("\n## Prompt\n") == note.count("\n## Reader\n") == 1,
            "missing or duplicate sections")
    reader, prompt = note.split("\n## Prompt\n")
    settings = json.loads(one(re.findall(
        r"\n## Reader\n\n```json\n(.*?)\n```\n",
        reader, re.S), "missing or ambiguous reader"))
    require(prompt.count("{content}") == 1 and prompt.strip() != "{content}", "invalid prompt")
    require(set(settings) == {"index", "prefix", "subject_prefix"}, "invalid reader keys")
    index = settings["index"]
    require(re.fullmatch(r"https://(?:[a-z0-9-]+\.)+[a-z]{2,}/(?:[\w-]+/)*", index, re.ASCII),
            "invalid public index")
    require(re.fullmatch(r"/(?:[a-z0-9-]+/)*[a-z0-9-]+/?", settings["prefix"]),
            "invalid edition path")
    require(isinstance(settings["subject_prefix"], str) and settings["subject_prefix"].strip(),
            "invalid subject prefix")
    return settings, prompt.strip()


@dataclass(frozen=True)
class Download:
    content: bytes
    charset: str | None = None


def download(url):
    # Neither the subject nor any address from mail is a request argument.
    result = subprocess.run(
        ["curl", "-q", "-fsS", "--globoff", "--proto", "=https",
         "--max-filesize", "8388608", "--max-time", "30",
         "-w", "\n%{http_code} %{content_type}", "--", url],
        capture_output=True, timeout=35, check=True)
    page, _, status = result.stdout.rpartition(b"\n")
    require(status.lower().split(b";")[0].strip() == b"200 text/html", "unexpected HTTP response")
    header = Message()
    header['content-type'] = status.decode('ascii')[4:]
    return Download(page, header.get_content_charset())


class MetaCharset(HTMLParser):
    """Read actual meta declarations, excluding comments and script contents."""

    def __init__(self):
        super().__init__()
        self.charset = None

    def handle_starttag(self, tag, attrs):
        if tag != 'meta' or self.charset is not None:
            return
        attrs = dict(attrs)
        if attrs.get('charset'):
            self.charset = attrs['charset']
        elif attrs.get('http-equiv', '').lower() == 'content-type':
            header = Message()
            header['content-type'] = attrs.get('content', '')
            self.charset = header.get_content_charset()


def decode_html(source):
    """Strict decoding: BOM > HTTP > early meta > UTF-8; never guess on errors."""
    raw, charset = ((source.content, source.charset) if isinstance(source, Download)
                    else (source, None))
    require(len(raw) <= 8388608, "HTML exceeds byte limit")
    if raw.startswith(codecs.BOM_UTF8):
        encoding = 'utf-8-sig'
    elif raw.startswith((codecs.BOM_UTF16_LE, codecs.BOM_UTF16_BE)):
        encoding = 'utf-16'
    else:
        if charset is None:
            meta = MetaCharset()
            meta.feed(raw[:1024].decode('latin-1'))
            charset = meta.charset
        try:
            encoding = codecs.lookup(charset or 'utf-8').name
        except LookupError as exc:
            raise Hold('unsupported HTML charset') from exc
        # Python also exposes transforms and escape codecs, which are not HTML encodings.
        require(encoding in {'utf-8', 'ascii', 'shift_jis', 'euc_jp', 'euc_kr',
                             'gb2312', 'gbk', 'gb18030', 'big5', 'big5hkscs',
                             'koi8-r', 'koi8-u', 'mac-roman'}
                or re.fullmatch(r'(?:iso8859-\d+|cp125[0-8])', encoding),
                'unsupported HTML charset')
    try:
        text = raw.decode(encoding, errors='strict')
    except UnicodeError as exc:
        raise Hold('damaged HTML encoding') from exc
    require('\ufffd' not in text and '\x00' not in text, 'damaged HTML encoding')
    return text.encode('utf-8')


class ClosingTags(HTMLParser):
    """Locate real closing tags, ignoring comments, attributes and script text."""

    def __init__(self):
        super().__init__()
        self.html_end = None
        self.article_end = False

    def handle_endtag(self, tag):
        if tag == "html":
            self.html_end = self.getpos()
        elif tag == "article":
            self.article_end = True


def complete_html(raw):
    boundaries = ClosingTags()
    # One character per byte keeps parser positions aligned with the raw suffix.
    boundaries.feed(raw.decode("latin-1"))
    if boundaries.html_end is None or not boundaries.article_end:
        return False
    line, column = boundaries.html_end
    offset = sum(len(part) + 1 for part in raw.split(b"\n")[:line - 1]) + column
    return re.fullmatch(br"</html\s*>\s*(?:<!--(?:(?!-->).)*-->\s*)*",
                        raw[offset:], re.I | re.S) is not None


def document(url, fetch):
    raw = decode_html(fetch(url))
    require(complete_html(raw), "incomplete HTML")
    parser = html.HTMLParser(encoding="utf-8", no_network=True, recover=False)
    try:
        tree = html.fromstring(raw, parser=parser)
    except etree.Error as exc:
        raise Hold("damaged HTML") from exc
    require(not any(error.level >= etree.ErrorLevels.ERROR for error in parser.error_log),
            "damaged HTML")
    require(tree.xpath('/html/head/link[@rel="canonical"]/@href') == [url],
            "canonical URL mismatch")
    bases = tree.xpath('//base[@href]/@href')
    require(not bases or bases == [url], "conflicting base URL")
    # Apply the same visibility rule to the index, issue identity and evidence.
    require(not hidden(tree), "hidden article")
    for node in list(tree.iterdescendants()):
        if isinstance(node.tag, str) and (
                node.tag in {"script", "style", "noscript", "template"} or hidden(node)):
            node.drop_tree()
    require(tree.xpath('//main//article'), "hidden article or missing content")
    return tree


def index_snapshot(index, fetch):
    tree = document(index, fetch)
    entries = {}
    for entry in tree.xpath("//main//article"):
        for anchor in entry.xpath(".//h2/a"):
            entries.setdefault(clean(anchor.text_content()), []).append(
                (entry, anchor.get("href", "")))
    return entries


def resolve(settings, subject, received, get_index):
    prefix = settings["subject_prefix"]
    require(subject.startswith(prefix), "wrong publication")
    title = clean(subject[len(prefix):])
    require(title, "empty title")
    delivery = instant(received)
    index = settings["index"]
    entry, path = one(get_index().get(title, []), "missing or ambiguous edition")
    published = one(entry.xpath(".//time/@datetime"), "missing or ambiguous publication time")
    require(timedelta(0) <= delivery - instant(published) <= timedelta(days=2),
            "delivery mismatch")
    # Accept the two representations of the same origin, without URL joining.
    origin = "https://" + urlsplit(index).netloc
    if path.startswith(origin + "/"):
        path = path[len(origin):]
    # Only a single literal slug; credentials, ports, queries and fragments fail.
    require(re.fullmatch(re.escape(settings["prefix"]) + r"[a-zA-Z0-9][a-zA-Z0-9_-]*/?", path),
            "unapproved issue path")
    return origin + path, title, published


def hidden(node):
    style = node.get("style", "").lower()
    # aria-hidden changes accessibility exposure, not visual visibility.
    return ("hidden" in node.attrib
            or re.search(r"(?:^|;)\s*(?:display\s*:\s*none|visibility\s*:\s*(?:hidden|collapse))"
                         r"\s*(?:!important\s*)?(?:;|$)", style) is not None)


def media_descriptions(node):
    descriptions = []
    for kind in ("alt", "aria-label", "title"):
        value = clean(node.get(kind, ""))
        if value:
            descriptions.append({"kind": kind, "text": value})
    if node.tag == "svg":
        for child in node.xpath(".//title|.//desc|.//text"):
            value = clean(child.text_content())
            if value:
                descriptions.append({"kind": child.tag, "text": value})
    else:
        value = clean(node.text_content())
        if value:
            descriptions.append({"kind": "fallback", "text": value})
    return descriptions


def reference_url(href, canonical):
    """Resolve reference data only; no DNS lookup or resource fetch is allowed."""
    if (not href or not href.isprintable() or any(c.isspace() for c in href)
            or "\\" in href or re.search(r"%(?![0-9a-fA-F]{2})", href)):
        return None
    try:
        url = urljoin(canonical, href)
        parts = urlsplit(url)
        host = parts.hostname or ""
        if (parts.scheme != "https" or parts.username is not None
                or parts.password is not None or parts.port not in (None, 443)
                or parts.query or "?" in url
                or not re.fullmatch(r"(?:[a-z0-9](?:[a-z0-9-]{0,61}[a-z0-9])?\.)+[a-z]{2,}", host)
                or host.endswith((".localhost", ".local", ".internal", ".lan", ".home", ".invalid"))):
            return None
    except ValueError:
        return None
    return url


def article(tree, title, published, canonical):
    body = one(tree.xpath('//main//article'), "ambiguous article")
    headings = tree.xpath('//main//h1[not(ancestor::article)]')
    # Outer edition metadata takes precedence over internal section metadata.
    heading = one(headings or body.xpath('.//h1'), "ambiguous title")
    require(clean(heading.text_content()) == title, "wrong edition title")
    times = tree.xpath('//main//time[not(ancestor::article)]/@datetime')
    if not times:
        times = body.xpath('.//time/@datetime')
    require(instant(one(times, "wrong edition date")) == instant(published), "wrong edition date")
    for node in body.xpath(".//input|.//textarea|.//nav|.//comment()"):
        node.drop_tree()
    media_tags = {"iframe", "img", "video", "audio", "object", "svg", "embed"}
    blocks = {"address", "article", "aside", "blockquote", "dd", "details", "div",
              "dl", "dt", "fieldset", "figcaption", "figure", "footer", "form",
              "h1", "h2", "h3", "h4", "h5", "h6", "header", "hr", "legend",
              "li", "main", "ol", "p", "pre", "section", "summary", "table",
              "tbody", "td", "tfoot", "th", "thead", "tr", "ul"}
    # Identical link labels can point at different evidence. Preserve their
    # exact positions without inserting destinations into quoted text.
    parts, links, media = [], [], []
    position = 0
    walk = etree.iterwalk(body, events=("start", "end"))
    for event, node in walk:
        if not isinstance(node.tag, str):
            continue
        if node is not body and (node.tag in blocks | media_tags or node.tag == "br"):
            if parts and not parts[-1].endswith("\n"):
                parts.append("\n")
                position += 1
        # Preserve formatting without guessing whether it denotes a power or footnote.
        if node.tag == "sup":
            marker = "[superscript]" if event == "start" else "[/superscript]"
            parts.append(marker)
            position += len(marker)
        if event == "start":
            if node.tag in media_tags:
                descriptions = media_descriptions(node)
                media.append({"offset": position, "element": node.tag,
                              "descriptions": descriptions, "coverage": "unknown"})
                # Descriptions are publisher text, never inspected visual evidence.
                value = "".join(f'[{node.tag} {item["kind"]}: {item["text"]}]\n'
                                for item in descriptions)
                walk.skip_subtree()
            else:
                value = node.text
            if node.tag == "a" and node.get("href"):
                target = reference_url(node.get("href"), canonical)
                if target:
                    links.append({"offset": position, "label": clean(node.text_content()),
                                  "url": target})
                else:
                    links.append({"offset": position})
        else:
            value = node.tail if node is not body else ""
        if value:
            parts.append(value)
            position += len(value)
    text = "".join(parts)
    require(text and not text.isspace() and "\ufffd" not in text, "empty or damaged article")
    return text, links, media


def read_issue(note, subject, received, fetch=download):
    settings, prompt = profile(note)
    yield from issue_records(note, settings, prompt, subject, received, fetch,
                             lambda: index_snapshot(settings["index"], fetch))


def issue_records(note, settings, prompt, subject, received, fetch, get_index):
    url, title, published = resolve(settings, subject, received, get_index)
    text, links, media = article(document(url, fetch), title, published, url)
    withheld = sum("url" not in link for link in links)
    identity = dict(url=url, title=title, published=published, omitted_media=len(media),
                    withheld_references=withheld,
                    profile_sha256=hashlib.sha256(note.encode()).hexdigest(),
                    text_sha256=hashlib.sha256(text.encode()).hexdigest())
    yield identity
    yield {"prompt": prompt}
    # Bounded JSON lines can be read in ranges without losing the end of a long issue.
    for start in range(0, len(text), 1500):
        yield {"text": text[start:start + 1500]}
    for item in media:
        yield {"media": item}
    for link in links:
        yield {"reference" if "url" in link else "withheld_reference": link}
    yield {"end": url, "characters": len(text), "references": len(links) - withheld}


INPUT_ERRORS = (OSError, ValueError, TypeError, AttributeError,
                subprocess.SubprocessError, etree.Error)


def read_batch(note, requests, fetch=download):
    require(isinstance(requests, list), "invalid batch request")
    settings, prompt = profile(note)
    snapshot, failure = None, None

    def get_index():
        nonlocal snapshot, failure
        if snapshot is None and failure is None:
            try:
                snapshot = index_snapshot(settings['index'], fetch)
            except INPUT_ERRORS as exc:
                failure = str(exc) if isinstance(exc, Hold) else 'invalid or unavailable index'
        require(failure is None, failure)
        return snapshot

    for ordinal, request in enumerate(requests):
        try:
            require(isinstance(request, dict) and set(request) == {'subject', 'received'},
                    'invalid request')
            # Buffer one complete issue before exposing any of its evidence.
            rows = list(issue_records(note, settings, prompt, request['subject'],
                                      request['received'], fetch, get_index))
        except INPUT_ERRORS as exc:
            yield {'request': ordinal, 'hold': str(exc) if isinstance(exc, Hold)
                   else 'invalid input or unavailable source'}
        else:
            for row in rows:
                yield {'request': ordinal, 'record': row}
    yield {'batch_end': len(requests)}


def main(args):
    batch = len(args) == 2 and args[0] == '--batch'
    if len(args) != 1 and not batch:
        sys.exit("usage: web_issue.py [--batch] PROFILE")
    try:
        note = Path(args[-1]).read_text(encoding="utf-8")
        request = json.loads(Path("requests.json" if batch else "request.json")
                             .read_text(encoding="utf-8"))
        if batch:
            rows = read_batch(note, request)
        else:
            require(set(request) == {"subject", "received"}, "invalid request")
            rows = read_issue(note, request["subject"], request["received"])
        output = "batch.jsonl" if batch else "issue.jsonl"
        with Path(output).open("x", encoding="utf-8") as out:
            for row in rows:
                print(json.dumps(row, ensure_ascii=False), file=out)
    except Hold as exc:
        sys.exit("hold: " + str(exc))
    except INPUT_ERRORS:
        sys.exit("hold: invalid input, unavailable source or failed write")
    print("read: " + output)


if __name__ == "__main__":
    main(sys.argv[1:])
