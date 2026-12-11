"""Private X Post Lookup transport. Run only after the gates in SKILL.md.

Run from a new, owner-only scratch directory. Each invocation creates result.json
and its bounded reading view exclusively. Only a fixed status goes to the
terminal. No network operation or credential lookup occurs on import.
"""
import hashlib
import http.client
import ipaddress
import json
import os
import re
import socket
import ssl
import stat
import subprocess
import sys
import time
from decimal import Decimal
from urllib.parse import urlencode, urlsplit

HOST = "api.x.com"
ID = re.compile(r"[0-9]{1,20}")
BODY = "id,text,author_id,created_at,note_tweet,withheld,entities,attachments"
EXPANDED = BODY + ",referenced_tweets"
ARTICLE = "id,article,entities,withheld"
MODES = {
    "parent": (BODY, ""),
    "parent-refs": (EXPANDED, ""),
    "parent-media": (EXPANDED, "author_id,attachments.media_keys"),
    "classify": (ARTICLE, ""),
    "article-refs": (ARTICLE, ""),
    "article": (ARTICLE + ",author_id,created_at", "author_id,article.cover_media,article.media_entities"),
}
MAX_RESPONSE = 8 * 1024 * 1024
MAX_PROBLEM = 8192
READING_CHARS = 192
X_HOSTS = ("x.com", "www.x.com", "twitter.com", "www.twitter.com")
# Hosts whose Article links compete with a wrapper. Identity uses X_HOSTS only.
LINKED_HOSTS = X_HOSTS + ("mobile.x.com", "mobile.twitter.com")
# An Article address written in post text, in any scheme or none.
ARTICLE_LITERAL = re.compile(
    r"(?<![A-Za-z0-9.-])(?:(?:www|mobile)\.)?(?:x|twitter)\.com/i/article/([0-9]+)", re.IGNORECASE)
# The only names an "incomplete" outcome may carry. Each names a check in this
# file, never anything taken from the request or response.
CHECKS = frozenset((
    "invocation", "scratch", "dns-answer", "http-status", "content-type", "content-length",
    "body-length", "duplicate-key", "payload", "post-id", "credits-balance", "credential-echo",
    "reading-line", "url-entities", "url-alias-conflict", "base-text", "body-text",
    "long-body-urls", "attachments", "attachment-key", "references", "reference-type",
    "reference-id", "references-conflict", "user-includes", "author-id", "created-at",
    "author-user", "author-username", "media-includes", "media-key", "media-duplicate",
    "media-type", "media-url", "media-unrequested", "article-object", "article-id-format",
    "article-wrapper", "article-identity", "article-cover", "article-media-entities",
    "article-title", "article-plain-text", "article-preview-text", "article-url-entities",
    "classify-ordinary"))
# Why an Article URL span was counted as unverified instead of exposed.
REFERENCE_CHECKS = ("characters", "scheme", "host", "userinfo", "port")


class Refused(Exception):
    """A fixed local outcome, safe to report without the remote response.

    An "incomplete" outcome also names the failed check from CHECKS. The name
    is checked when raised, so a missing or unlisted name becomes "unlisted"
    and no reader of it can carry anything else.
    """

    def __init__(self, outcome, check=None):
        super().__init__(outcome)
        self.check = check if check in CHECKS else "unlisted"


class LongBodyConflict(Refused):
    """Validated identity and body fingerprints, never the rejected text."""

    def __init__(self, identity, author_id, first, second):
        super().__init__("long-body-conflict")
        self.diagnostic = {
            "reason": "long-body-conflict", "id": identity, "author_id": author_id,
            "bodies": [{"field": field, "sha256": hashlib.sha256(body.encode("utf-8")).hexdigest(),
                        "characters": len(body), "utf8_bytes": len(body.encode("utf-8"))}
                       for field, body in (("note_tweet", first), ("note_post", second))],
            "prefix_relationship": ("note_tweet-prefix-of-note_post" if second.startswith(first)
                                    else "note_post-prefix-of-note_tweet" if first.startswith(second)
                                    else "neither"),
        }


def require(condition, check):
    if not condition:
        raise Refused("incomplete", check)


def post_id(value, check):
    require(isinstance(value, str) and ID.fullmatch(value), check)
    return value


def make_request(args):
    if args == ["credits"]:
        return "/2/usage/credits"
    require(args and args[0] in MODES, "invocation")
    mode = args[0]
    needs_article = mode in ("article-refs", "article")
    inspect_articles = mode in ("parent-refs", "parent-media") and args[2:] == ["articles"]
    require(len(args) == (3 if needs_article or inspect_articles else 2), "invocation")
    carrier = post_id(args[1], "invocation")
    if needs_article:
        post_id(args[2], "invocation")
    fields, expansions = MODES[mode]
    query = {"tweet.fields": fields + (",article" if inspect_articles else "")}
    if expansions:
        query.update(expansions=expansions)
        query["user.fields"] = "id,username"
        query["media.fields"] = "media_key,type,url"
    return "/2/tweets/" + carrier + "?" + urlencode(query)


def session_bus():
    uid = os.getuid()
    if os.geteuid() != uid:
        raise Refused("unavailable")
    runtime = f"/run/user/{uid}"
    bus = runtime + "/bus"
    try:
        # A pathname stays within the user's control only if other users
        # cannot replace any directory entry along the way.
        for path, owner in (("/run", 0), ("/run/user", 0), (runtime, uid)):
            entry = os.lstat(path)
            if (not stat.S_ISDIR(entry.st_mode) or entry.st_uid != owner
                    or entry.st_mode & 0o022):
                raise Refused("unavailable")
        endpoint = os.lstat(bus)
    except OSError:
        raise Refused("unavailable") from None
    if not stat.S_ISSOCK(endpoint.st_mode) or endpoint.st_uid != uid:
        raise Refused("unavailable")
    return "unix:path=" + bus


def bearer():
    if sys.platform != "linux":
        raise Refused("unavailable")
    result = subprocess.run(
        ["/usr/bin/secret-tool", "lookup", "service", "luminary-x-api",
         "credential", "bearer-token"],
        stdin=subprocess.DEVNULL, stdout=subprocess.PIPE, stderr=subprocess.DEVNULL,
        env={"DBUS_SESSION_BUS_ADDRESS": session_bus()}, timeout=10, check=False)
    value = result.stdout.removesuffix(b"\n")
    if result.returncode or not re.fullmatch(rb"[A-Za-z0-9._~+/%=-]{1,4096}", value):
        raise Refused("unavailable")
    return value.decode("ascii")


def pinned_socket():
    answers = socket.getaddrinfo(HOST, 443, type=socket.SOCK_STREAM,
                                 proto=socket.IPPROTO_TCP)
    require(answers, "dns-answer")
    destinations = {}
    for family, kind, proto, _, address in answers:
        ip = ipaddress.ip_address(address[0])
        require(family in (socket.AF_INET, socket.AF_INET6) and address[1] == 443, "dns-answer")
        require(ip.is_global and not ip.is_multicast and not ip.is_reserved, "dns-answer")
        if isinstance(ip, ipaddress.IPv6Address):
            require(not ip.is_site_local and not ip.ipv4_mapped and not address[3], "dns-answer")
        destinations.setdefault((family, address), (kind, proto))
    # Validate the entire answer set before any connection. Share one deadline
    # across distinct destinations, leaving time for each reachable alternative.
    # This is TCP establishment only: get() dispatches the authenticated GET once.
    deadline = time.monotonic() + 15
    for index, ((family, address), (kind, proto)) in enumerate(destinations.items()):
        remaining = deadline - time.monotonic()
        if remaining <= 0:
            raise TimeoutError("connection deadline expired")
        sock = None
        try:
            sock = socket.socket(family, kind, proto)
            sock.settimeout(remaining / (len(destinations) - index))
            sock.connect(address)
            sock.settimeout(15)
            return sock
        except OSError as error:
            if sock is not None:
                sock.close()
            last_error = error
        except BaseException:
            if sock is not None:
                sock.close()
            raise
    raise last_error


def get(path, token):
    # Use the compiled-in trust store. No proxy, redirect, netrc, SSLKEYLOGFILE,
    # user curl configuration, or second DNS resolution participates in this GET.
    context = ssl.SSLContext(ssl.PROTOCOL_TLS_CLIENT)
    paths = ssl.get_default_verify_paths()
    context.load_verify_locations(cafile=paths.openssl_cafile
                                  if os.path.isfile(paths.openssl_cafile) else None,
                                  capath=paths.openssl_capath)
    with pinned_socket() as raw, context.wrap_socket(raw, server_hostname=HOST) as tls:
        conn = http.client.HTTPSConnection(HOST, context=context)
        conn.sock = tls
        conn.auto_open = False
        try:
            conn.request("GET", path, headers={"Authorization": "Bearer " + token,
                                               "Accept": "application/json"})
            with conn.getresponse() as response:
                if response.status == 403:
                    try:
                        return 403, read_json_body(response, MAX_PROBLEM,
                                                   ("application/problem+json", "application/json"))
                    except (Refused, OSError, ValueError, http.client.HTTPException):
                        return 403, b""
                if response.status != 200:
                    return response.status, b""
                return 200, read_json_body(response, MAX_RESPONSE, ("application/json",))
        finally:
            conn.close()


def read_json_body(response, limit, content_types):
    require(response.getheader("Content-Type", "").split(";")[0].strip().lower() in content_types,
            "content-type")
    length = response.getheader("Content-Length")
    if length is not None:
        require(re.fullmatch(r"[0-9]+", length) and int(length) <= limit, "content-length")
    body = response.read(limit + 1)
    require(len(body) <= limit and (length is None or len(body) == int(length)), "body-length")
    return body


def forbidden_outcome(raw):
    restricted = "restricted-or-unresolved"
    if len(raw) > MAX_PROBLEM:
        return restricted
    try:
        problem = json.loads(raw, object_pairs_hook=distinct_object)
    except (ValueError, Refused, RecursionError):
        return restricted
    if isinstance(problem, dict) and set(problem) == {"errors"}:
        errors = problem["errors"]
        if not isinstance(errors, list) or len(errors) != 1:
            return restricted
        problem = errors[0]
    if not isinstance(problem, dict):
        return restricted

    # Only singular documented app-level problems qualify. Unknown extensions
    # (including resource IDs and nested errors) invalidate the discriminator.
    kind = problem.get("type")
    allowed = {"type", "status", "title", "detail"}
    if kind == "https://api.x.com/2/problems/client-forbidden":
        allowed.update(("client_id", "required_enrollment", "registration_url", "reason"))
        if "reason" in problem and problem["reason"] != "client-not-enrolled":
            return restricted
    elif kind == "https://api.x.com/2/problems/unsupported-authentication":
        # The provider documents these two type-specific members. They are
        # local evidence only, and do not change the exact problem-type gate.
        allowed.update(("provided_auth_type", "supported_auth_types"))
        if "provided_auth_type" in problem and (
                not isinstance(problem["provided_auth_type"], str)
                or not problem["provided_auth_type"].strip()):
            return restricted
        if "supported_auth_types" in problem:
            supported = problem["supported_auth_types"]
            if (not isinstance(supported, list) or not supported
                    or any(not isinstance(item, str) or not item.strip() for item in supported)
                    or problem.get("provided_auth_type") in supported):
                return restricted
    else:
        return restricted
    status = problem.get("status", 403)
    if problem.keys() - allowed or type(status) is not int or status != 403:
        return restricted
    if any(not isinstance(value, str) for key, value in problem.items()
           if key not in ("status", "supported_auth_types")):
        return restricted
    return "unavailable"


def distinct_object(pairs):
    result = {}
    for key, value in pairs:
        require(key not in result, "duplicate-key")
        result[key] = value
    return result


def objects(mapping, key, check):
    values = mapping.get(key, [])
    require(isinstance(values, list) and all(isinstance(v, dict) for v in values), check)
    return values


def text_field(mapping, key, check):
    value = mapping[key]
    require(isinstance(value, str) and value.strip(), check)
    return value


def url_entities(part):
    return [{"url": text_field(entity, "url", "url-entities"),
             "expanded_url": text_field(entity, "expanded_url", "url-entities")}
            for entity in objects(part.get("entities", {}), "urls", "url-entities")]


def url_mapping(entities):
    mapping = {}
    for entity in entities:
        alias, target = entity["url"], entity["expanded_url"]
        require(alias not in mapping or mapping[alias] == target, "url-alias-conflict")
        mapping[alias] = target
    return mapping


def reference_problem(url):
    """Return why url is not a checkable absolute http(s) URL, or None."""
    if (not url.isprintable() or any(c.isspace() for c in url) or "\\" in url
            or re.search(r"%(?![0-9A-Fa-f]{2})", url)):
        return "characters"
    try:
        parts = urlsplit(url)
    except ValueError:
        return "host"
    if parts.scheme not in ("http", "https"):
        return "scheme"
    if not parts.hostname:
        return "host"
    if parts.username is not None or parts.password is not None:
        return "userinfo"
    try:
        if parts.port not in (None, 443 if parts.scheme == "https" else 80):
            return "port"
    except ValueError:
        return "port"
    try:
        host = parts.hostname.encode("idna").decode("ascii").removesuffix(".")
        if ":" in host or re.fullmatch(r"[0-9.]+", host):
            ipaddress.ip_address(host)
        elif not (len(host) <= 253 and all(
                re.fullmatch(r"[A-Za-z0-9](?:[A-Za-z0-9-]{0,61}[A-Za-z0-9])?", label)
                for label in host.split("."))):
            return "host"
    except ValueError:
        return "host"
    return None


def article_references(article):
    # Article URL entities store the tagged text in "text", which may be a
    # literal URL or display text without a scheme. They can exist outside
    # plain_text. They are evidence only, never request targets.
    result = []
    withheld = 0
    unverified = dict.fromkeys(REFERENCE_CHECKS, 0)
    for entity in objects(article.get("entities", {}), "urls", "article-url-entities"):
        url = text_field(entity, "text", "article-url-entities")
        problem = reference_problem(url)
        # Count a span that is not a checkable URL by a fixed reason only. Its
        # text never reaches the output, and the Article stays readable.
        if problem:
            unverified[problem] += 1
            continue
        # These opaque components may carry access grants. Keep the omission
        # explicit instead of reporting a different URL as the literal target.
        parts = urlsplit(url)
        if parts.query or parts.fragment:
            withheld += 1
        else:
            result.append(url)
    return {"internal_urls": result, "withheld_internal_urls": withheld,
            "unverified_internal_urls": sum(unverified.values()),
            "unverified_internal_url_checks": {k: n for k, n in unverified.items() if n}}


def public_x_path(url):
    # Normalize only scheme/host identity; the path remains literal and exact.
    if (not url.isprintable() or any(c.isspace() for c in url)
            or any(c in url for c in "\\?#")):
        return None
    try:
        parts = urlsplit(url)
        if (parts.scheme != "https"
                or parts.hostname not in X_HOSTS
                or parts.username is not None or parts.password is not None
                or parts.port not in (None, 443) or parts.netloc.endswith(":")):
            return None
    except ValueError:
        return None
    return parts.path


def canonical_article_id(url):
    match = re.fullmatch(r"/i/article/([0-9]{1,20})/?", public_x_path(url) or "")
    return match[1] if match else None


def linked_article_id(url):
    # Any spelling of a link to an Article, including a share query, a
    # fragment or plain http. It only finds competing Articles and never
    # establishes an identity, which stays with canonical_article_id.
    try:
        parts = urlsplit(url)
        host = parts.hostname
    except ValueError:
        return None
    if parts.scheme not in ("http", "https") or host not in LINKED_HOSTS:
        return None
    match = re.fullmatch(r"/i/article/([0-9]+)/?", parts.path, re.IGNORECASE)
    return match[1] if match else None


def wrapper_article_ids(data, appended=False):
    # A carrier without an explicit Article ID can identify its Article by
    # its own canonical wrapper link: the whole default text or, when the
    # response attaches an Article object, the final token after the
    # author's own words. A literal may use either provider spelling.
    # Include every mapping of its alias before deciding identity, so a
    # non-Article or different Article target cannot vanish.
    text = data.get("text", "").strip()
    wrapper = text.split()[-1] if appended and text else text
    entities = url_entities(data)
    aliases = {entity["url"] for entity in entities
               if wrapper in (entity["url"], entity["expanded_url"])}
    targets = {entity["expanded_url"] for entity in entities if entity["url"] in aliases}
    identities = {canonical_article_id(target) for target in targets}
    if identities - {None}:
        require(len(identities) == 1, "article-wrapper")
        # A different Article linked in the author's words, in any spelling,
        # leaves the carrier's own Article uncertain.
        # An address written in the text counts even when no entity covers it.
        linked = {linked_article_id(entity["expanded_url"]) for entity in entities}
        linked.update(ARTICLE_LITERAL.findall(text))
        require(wrapper == text or linked - {None} == identities, "article-wrapper")
        return identities
    require(len(targets) <= 1, "article-wrapper")
    return set()


def article_id(data):
    article = data["article"]
    require(isinstance(article, dict) and article, "article-object")
    identities = wrapper_article_ids(data, appended=True)
    if "id" in article:
        identities.add(post_id(article["id"], "article-id-format"))
    require(len(identities) == 1, "article-identity")
    return identities.pop()


def media_key(value, check):
    if isinstance(value, dict):
        value = value.get("media_key")
    require(isinstance(value, str) and re.fullmatch(r"[0-9]+_[0-9]+", value), check)
    return value


def attach_media(result, includes, keys):
    # Keep the required keys even when their expansions are missing.
    rows = {}
    for entry in objects(includes, "media", "media-includes"):
        key = media_key(entry, "media-key")
        require(key not in rows, "media-duplicate")
        row = {"media_key": key, "type": text_field(entry, "type", "media-type")}
        if row["type"] == "photo":
            row["url"] = text_field(entry, "url", "media-url")
        rows[key] = row
    require(rows.keys() <= set(keys), "media-unrequested")
    result["media"] = [rows[k] for k in dict.fromkeys(keys) if k in rows]
    result["missing_media"] = sorted(set(keys) - rows.keys())


def author(result, data, includes, expanded):
    author_id = post_id(data["author_id"], "author-id")
    result["author_id"] = author_id
    if "created_at" in data:
        result["created_at"] = text_field(data, "created_at", "created-at")
    if expanded:
        users = objects(includes, "users", "user-includes")
        require(len(users) == 1 and users[0].get("id") == author_id, "author-user")
        handle = text_field(users[0], "username", "author-username")
        require(re.fullmatch(r"[A-Za-z0-9_]+", handle), "author-username")
        result["username"] = handle


def body_evidence(body, entities):
    # Compare complete URL tokens by their evidenced targets, never by a
    # substring replacement. Keep URLs atomic so a URL prefix is not treated
    # as evidence of a different target. This copy never replaces literal text.
    aliases = {}
    for entity in entities:
        short, target = entity["url"], entity["expanded_url"]
        if short in aliases and aliases[short] != target:
            return None
        aliases[short] = target
    targets = set(aliases.values())
    evidence = []
    end = 0
    for match in re.finditer(r"https?://[^\s<>\"']+", body):
        evidence.extend(body[end:match.start()])
        literal = match[0]
        # Prefer an exact entity token; otherwise leave sentence punctuation
        # outside the URL when comparing the surrounding prose.
        token = literal if literal in aliases or literal in targets else literal.rstrip(".,;:!?)]}…")
        evidence.append((aliases.get(token, token),))
        evidence.extend(literal[len(token):])
        end = match.end()
    evidence.extend(body[end:])
    return evidence


def reconcile_bodies(base, body, base_urls, urls):
    prefix = base
    for ending in ("…", "..."):
        if prefix.rstrip().endswith(ending):
            prefix = prefix.rstrip()[:-len(ending)].rstrip()
            break
    base_evidence = body_evidence(prefix, base_urls)
    long_evidence = body_evidence(body, urls)
    return bool(base_evidence and long_evidence
                and long_evidence[:len(base_evidence)] == base_evidence)


def teaser_locator(data, base, base_urls, body, long_mapping, keys, includes):
    # The default representation may append its own short pointer after a
    # teaser. Strip only a terminal, provider-associated locator in the
    # comparison copy. A media locator must also name an actual attachment.
    suffix = re.search(r"\s+(https://t\.co/[A-Za-z0-9]+)\s*\Z", base)
    if not suffix:
        return None
    alias = suffix[1]
    targets = {e["expanded_url"] for e in base_urls if e["url"] == alias}
    if len(targets) != 1 or alias in long_mapping or alias in body:
        return None
    path = public_x_path(targets.pop())
    if path is None:
        return None
    match = re.fullmatch(r"/(?:[A-Za-z0-9_]+|i/web)/status/([0-9]{1,20})"
                         r"(?:/(photo|video)/([1-9][0-9]{0,3}))?/?", path)
    if not match:
        return None
    owner, kind, position = match.groups()
    if kind is None:
        if owner != data["id"]:
            return None
    else:
        slot = int(position) - 1
        if slot >= len(keys):
            return None
        if owner != data["id"]:
            owners = data["attachments"].get("media_source_tweet_id")
            if not isinstance(owners, list) or len(owners) != len(keys) or owners[slot] != owner:
                return None
        for entity in objects(data.get("entities", {}), "urls", "url-entities"):
            if entity["url"] == alias and entity.get("media_key", keys[slot]) != keys[slot]:
                return None
        allowed_types = ("photo",) if kind == "photo" else ("video", "animated_gif")
        for media in objects(includes, "media", "media-includes"):
            if media.get("media_key") == keys[slot] and media.get("type") not in allowed_types:
                return None
    return base[:suffix.start()], alias


def typed_references(data, key):
    relations = set()
    for reference in objects(data, key, "references"):
        kind = text_field(reference, "type", "reference-type")
        require(kind in ("quoted", "retweeted", "replied_to"), "reference-type")
        relations.add((kind, post_id(reference["id"], "reference-id")))
    return relations


def parent(mode, data, includes):
    result = {}
    author(result, data, includes, mode == "parent-media")
    long_forms = [data[key] for key in ("note_tweet", "note_post") if key in data]
    form = long_forms[0] if long_forms else data
    body = text_field(form, "text", "body-text")
    for other in long_forms[1:]:
        other_body = text_field(other, "text", "body-text")
        if other_body != body:
            raise LongBodyConflict(data["id"], result["author_id"], body, other_body)
    base = text_field(data, "text", "base-text")
    base_urls, urls = url_entities(data), url_entities(form)
    mapping = url_mapping(urls)
    for other in long_forms[1:]:
        other_mapping = url_mapping(url_entities(other))
        require(other_mapping == mapping, "long-body-urls")
    field = "note_tweet" if "note_tweet" in data else "note_post" if long_forms else "text"
    attachments = data.get("attachments", {})
    require(isinstance(attachments, dict), "attachments")
    raw_keys = attachments.get("media_keys", [])
    require(isinstance(raw_keys, list), "attachments")
    keys = [media_key(v, "attachment-key") for v in raw_keys]
    consistent = not long_forms or reconcile_bodies(base, body, base_urls, urls)
    locator = None
    if not consistent:
        suffix = teaser_locator(data, base, base_urls, body, mapping, keys, includes)
        if suffix and reconcile_bodies(suffix[0], body, base_urls, urls):
            consistent = True
            locator = suffix[1]
    result.update(text=body, field=field, base_text=base, base_urls=base_urls, urls=urls,
                  base_teaser_locator=locator,
                  body_consistency=("consistent" if consistent else "conflicting")
                  if long_forms else "uncompared",
                  partial_reasons=[] if consistent else ["base-long-text-conflict"])
    result["attachments"] = keys
    result["other_attachment"] = bool(attachments.keys() - {"media_keys", "media_source_tweet_id"})
    result["dependency_coverage"] = {
        "base_urls": "known" if "entities" in data else "unknown",
        "urls": "known" if "entities" in form else "unknown",
        "attachments": "known" if "attachments" in data else "unknown",
    }
    if mode != "parent":
        references = typed_references(data, "referenced_tweets")
        if "referenced_posts" in data:
            alternate = typed_references(data, "referenced_posts")
            require("referenced_tweets" not in data or references == alternate,
                    "references-conflict")
            references = alternate
        result["quoted"] = sorted(target for kind, target in references if kind == "quoted")
        if mode == "parent-media":
            attach_media(result, includes, keys)
    return result


def project(args, payload):
    require(isinstance(payload, dict), "payload")
    if payload.get("errors", []) != []:
        # Even a 200 can include a withheld, deleted or protected resource.
        raise Refused("restricted-or-unresolved")
    data = payload["data"]
    require(isinstance(data, dict), "payload")
    mode = args[0]
    if mode == "credits":
        balance = Decimal(str(data["total_balance"]))
        require(balance.is_finite() and balance >= 0, "credits-balance")
        return {"total_balance_usd": str(balance)}
    require(post_id(data["id"], "post-id") == args[1], "post-id")
    if "withheld" in data:
        raise Refused("restricted-or-unresolved")
    includes = payload.get("includes", {})
    counts = {"posts": 1, "users": len(objects(includes, "users", "user-includes")),
              "media": len(objects(includes, "media", "media-includes"))}
    result = {"id": args[1], "resources": counts}
    if mode.startswith("parent"):
        result.update(parent(mode, data, includes))
        if args[2:] == ["articles"] and "article" in data:
            result["carrier_article_id"] = article_id(data)
    elif mode == "classify":
        if "article" in data:
            result.update(disposition="article", article_id=article_id(data))
        else:
            # Default text establishes a usable post under this response
            # contract. Inspect it locally; classification never exposes it.
            text_field(data, "text", "base-text")
            require("article_title" not in data, "classify-ordinary")
            require(not wrapper_article_ids(data), "classify-ordinary")
            result.update(disposition="ordinary")
    else:
        identity = article_id(data)
        require(identity == args[2], "article-identity")
        article = data["article"]
        cover = (media_key(article["cover_media"], "article-cover")
                 if "cover_media" in article else None)
        entities = article.get("media_entities", [])
        require(isinstance(entities, list), "article-media-entities")
        inline = [media_key(entry, "article-media-entities") for entry in entities]
        result.update(article_id=identity, cover=cover, inline=inline)
        if mode == "article":
            author(result, data, includes, True)
            result.update(title=text_field(article, "title", "article-title"),
                          plain_text=text_field(article, "plain_text", "article-plain-text"))
            result.update(article_references(article))
            if "preview_text" in article:
                result["preview_text"] = text_field(article, "preview_text",
                                                    "article-preview-text")
            attach_media(result, includes, ([cover] if cover else []) + inline)
    return result


def write_reading_view(projection):
    """Render only the locally validated projection. No input path or transport."""
    fd = os.open("reading.jsonl", os.O_CREAT | os.O_EXCL | os.O_WRONLY, 0o600)
    try:
        with os.fdopen(fd, "wb") as output:
            for field, value in projection.items():
                is_text = isinstance(value, str)
                text = value if is_text else json.dumps(value, ensure_ascii=False,
                                                         separators=(",", ":"), allow_nan=False)
                total = len(text)
                for start in range(0, max(1, total), READING_CHARS):
                    end = min(start + READING_CHARS, total)
                    record = {"field": field, "format": "text" if is_text else "json",
                              "start": start, "end": end, "total": total,
                              "chunk": text[start:end], "field_end": end == total}
                    line = json.dumps(record, ensure_ascii=False, separators=(",", ":"))
                    # JSON escapes CR/LF and controls. Escape the other Unicode
                    # line separators as well, keeping offsets usable in line readers.
                    line = line.replace("\x85", "\\u0085").replace("\u2028", "\\u2028").replace("\u2029", "\\u2029")
                    encoded = line.encode("utf-8") + b"\n"
                    require(len(encoded) <= 2048, "reading-line")
                    output.write(encoded)
            trailer = {"projection_end": True, "fields": len(projection)}
            output.write(json.dumps(trailer).encode("ascii") + b"\n")
    except BaseException:
        os.unlink("reading.jsonl")
        raise


def write_conflict(diagnostic, token):
    created = False
    try:
        encoded = json.dumps(diagnostic, ensure_ascii=True, allow_nan=False)
        require(token not in encoded, "credential-echo")
        fd = os.open("diagnostic.json", os.O_CREAT | os.O_EXCL | os.O_WRONLY, 0o600)
        created = True
        with os.fdopen(fd, "wb") as output:
            output.write(encoded.encode("ascii"))
        return "long-body-conflict"
    except (OSError, Refused):
        if created:
            try:
                os.unlink("diagnostic.json")
            except OSError:
                pass  # The no-diagnostic outcome forbids reading a partial file.
        return "long-body-conflict-no-diagnostic"


def run(args, keyring=bearer, transport=get):
    """Call once. A failed call can have been billed; never retry internally."""
    try:
        path = make_request(args)
        directory = os.stat(".")
        require(directory.st_uid == os.getuid() and stat.S_IMODE(directory.st_mode) == 0o700,
                "scratch")
        fd = os.open("result.json", os.O_CREAT | os.O_EXCL | os.O_WRONLY, 0o600)
    except (OSError, Refused):
        return "invalid-invocation-or-scratch"
    try:
        with os.fdopen(fd, "wb") as output:
            token = keyring()
            status, raw = transport(path, token)
            if status == 403:
                raise Refused(forbidden_outcome(raw))
            if status in (404, 410, 451):
                raise Refused("restricted-or-unresolved")
            if status != 200:
                if status in (401, 402, 429) or status >= 500:
                    raise Refused("unavailable")
                raise Refused("incomplete", "http-status")
            payload = json.loads(raw, object_pairs_hook=distinct_object, parse_float=Decimal)
            projection = project(args, payload)
            result = json.dumps(projection, ensure_ascii=True, allow_nan=False)
            require(token not in result, "credential-echo")
            output.write(result.encode("ascii"))
        write_reading_view(projection)
        return "ok"
    except LongBodyConflict as error:
        os.unlink("result.json")
        return write_conflict(error.diagnostic, token)
    except Refused as error:
        outcome = str(error)
        if outcome == "incomplete":
            # Refused checked the name against the closed list when raised.
            outcome += ":" + error.check
    except (KeyError, IndexError, ValueError, ArithmeticError, AttributeError, TypeError,
            OSError, subprocess.SubprocessError, http.client.HTTPException, RecursionError):
        outcome = "unavailable-or-incomplete"
    os.unlink("result.json")
    return outcome


if __name__ == "__main__":
    status = run(sys.argv[1:])
    print(status)
    sys.exit(0 if status == "ok" else 1)
