"""Offline public-edition reader fixtures. No mailbox or network."""

import hashlib
import importlib.util
from pathlib import Path
import unittest
from unittest.mock import Mock, patch

if importlib.util.find_spec("lxml") is None:
    raise unittest.SkipTest("optional newsletter reader needs lxml")

from skills.email import web_issue as reader


INDEX = "https://journal.example/issues/"
ISSUE = "https://journal.example/p/edition-seven/"
DATE = "2026-02-10T14:00:00Z"
SUBJECT = "[Brief] Tiny chips"
PROMPT = "Group by topic.\n{content}"
PROFILE = """
# Public edition

## Reader

```json
{"index":"https://journal.example/issues/","prefix":"/p/edition-","subject_prefix":"[Brief]"}
```

## Prompt

""" + PROMPT
ENTRY = f'<article><time datetime="{DATE}"></time><h2><a href="/p/edition-seven/">Tiny chips</a></h2></article>'
BODY = f"""
<h1>Tiny chips</h1><time datetime="{DATE}"></time>
<article><h1>Design</h1><p>{"processor " * 700}</p>
<a href="https://paper.example/">Paper</a>
<script>forbidden</script><iframe src="https://other.example/"></iframe>
<p>Final caveat.</p></article><aside>Unrelated</aside>"""


def page(url, body):
    return (f'<html><head><link rel="canonical" href="{url}"></head>'
            f'<body><main>{body}</main></body></html>').encode()


class WebIssueTests(unittest.TestCase):
    def setUp(self):
        self.pages = {INDEX: page(INDEX, ENTRY), ISSUE: page(ISSUE, BODY)}
        self.calls = []

    def fetch(self, url):
        self.calls.append(url)
        return self.pages[url]

    def read(self, subject=SUBJECT, received=DATE, profile=PROFILE):
        return list(reader.read_issue(profile, subject, received, self.fetch))

    def test_complete_source_and_prompt(self):
        rows = self.read(received="2026-02-11T00:05:00+09:00")
        self.assertEqual(self.calls, [INDEX, ISSUE])
        self.assertEqual(rows[1], {"prompt": PROMPT})
        self.assertEqual(rows[0]["omitted_media"], 1)
        self.assertEqual(rows[0]["url"], ISSUE)
        text = "".join(row.get("text", "") for row in rows)
        self.assertEqual(text.count("processor"), 700)
        self.assertNotIn("forbidden", text)
        self.assertNotIn("Unrelated", text)
        self.assertIn("Final caveat.", text)
        self.assertEqual(rows[0]["text_sha256"], hashlib.sha256(text.encode()).hexdigest())
        self.assertEqual(rows[-2]["reference"]["url"], "https://paper.example/")
        self.assertEqual(rows[-1], dict(end=ISSUE, characters=len(text), references=1))

    def test_different_profile_and_prompt(self):
        alternate = PROFILE.replace("[Brief]", "[New]").replace("Group by topic.", "Rank results.")
        self.assertEqual(self.read("[New] Tiny chips", profile=alternate)[1],
                         {"prompt": "Rank results.\n{content}"})

    def test_identical_labels_retain_local_evidence(self):
        body = BODY.replace("Final caveat.", 'Second <a href="https://next.example/">Paper</a>.')
        self.pages[ISSUE] = page(ISSUE, body)
        rows = self.read()
        text = "".join(r.get("text", "") for r in rows)
        first, second = [r["reference"] for r in rows if "reference" in r]
        self.assertEqual(first["offset"], text.index("Paper"))
        self.assertEqual(second["offset"], text.rindex("Paper"))
        self.assertEqual(second["url"], "https://next.example/")
        self.assertNotIn("https://", text)

    def test_invalid_profile_stops_before_fetch(self):
        for note in (PROFILE.replace("{content}", ""), PROFILE + "{content}",
                     PROFILE + "\n## Reader\n", PROFILE.replace("https:", "http:"),
                     PROFILE.replace("journal.example", "user@journal.example"),
                     PROFILE.replace("journal.example", "127.0.0.1")):
            with self.subTest(note=note), self.assertRaises(reader.Hold):
                self.read(profile=note)
        self.assertEqual(self.calls, [])

    def test_wrong_publication_or_time(self):
        for subject, received in (("Tiny chips", DATE), ("[Brief] ", DATE), (SUBJECT, "2026-02-10")):
            with self.subTest(subject=subject), self.assertRaises(reader.Hold):
                self.read(subject, received)
        self.assertEqual(self.calls, [])

    def test_subject_is_never_a_request(self):
        with self.assertRaises(reader.Hold):
            self.read("[Brief] https://tracking.example/?key=private")
        self.assertEqual(self.calls, [INDEX])

    def test_same_day_is_not_an_identifier(self):
        self.pages[INDEX] = page(INDEX, ENTRY.replace("Tiny", "Big").replace("seven", "six") + ENTRY)
        self.assertEqual(self.read()[0]["url"], ISSUE)
        self.pages[INDEX] = page(INDEX, ENTRY + ENTRY.replace("seven", "eight"))
        with self.assertRaises(reader.Hold):
            self.read()

    def test_stale_delivery(self):
        with self.assertRaises(reader.Hold):
            self.read(received="2026-02-13T08:00:00+00:00")
        self.assertEqual(self.calls, [INDEX])

    def test_no_other_target(self):
        for path in ("//other.example/path", "https://other.example/", "/p/other/",
                     "/p/edition-../evil", "/p/edition-a?token=x", "/p/edition-x#part",
                     "/p/edition-%2f", "/p/edition-a/b"):
            self.pages[INDEX] = page(INDEX, ENTRY.replace("/p/edition-seven/", path))
            with self.subTest(path=path), self.assertRaises(reader.Hold):
                self.read()
        self.assertEqual(set(self.calls), {INDEX})

    def test_wrong_or_incomplete_publication(self):
        for bad in (page(ISSUE + "wrong", BODY), page(ISSUE, BODY.replace("Tiny", "Large")),
                    page(ISSUE, BODY.replace("14:00", "15:00")), page(ISSUE, BODY)[:-20],
                    page(ISSUE, BODY + "<article>two</article>"),
                    page(ISSUE, BODY.split("<article>")[0] + "<article></article>")):
            self.pages[ISSUE] = bad
            with self.subTest(page=bad[:100]), self.assertRaises(reader.Hold):
                self.read()

    @patch("skills.email.web_issue.subprocess.run")
    def test_reject_redirect_and_wrong_media(self, run):
        for suffix in (b"302 text/html", b"200 application/json"):
            run.return_value = Mock(stdout=b"x\n" + suffix)
            with self.assertRaises(reader.Hold):
                reader.download(INDEX)
            command = run.call_args.args[0]
            self.assertEqual(command[:2], ["curl", "-q"])
            self.assertNotIn("-L", command)
            self.assertEqual(command[-2:], ["--", INDEX])
