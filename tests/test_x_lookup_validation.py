"""Offline regressions for validation of external Post Lookup evidence."""
import importlib.util
import json
import os
from pathlib import Path
import socket
import subprocess
import tempfile
import unittest
from unittest.mock import MagicMock, patch


SCRIPT = Path(__file__).resolve().parents[1] / "skills/summary/x_lookup.py"
spec = importlib.util.spec_from_file_location("x_lookup_validation", SCRIPT)
x = importlib.util.module_from_spec(spec)
spec.loader.exec_module(x)


class Validation(unittest.TestCase):
    def setUp(self):
        scratch = tempfile.TemporaryDirectory()
        self.addCleanup(scratch.cleanup)
        cwd = os.getcwd()
        os.chdir(scratch.name)
        self.addCleanup(os.chdir, cwd)
        for owner, name in ((socket, "socket"), (socket, "getaddrinfo"), (subprocess, "run")):
            self.enterContext(patch.object(owner, name, side_effect=AssertionError("live I/O")))

    def run_args(self, args, data):
        payload = {"data": data, "includes": {"users": [{"id": "12", "username": "writer"}]}}
        outcome = x.run(args, lambda: "SyntheticBearerOnly",
                        lambda path, token: (200, json.dumps(payload).encode()))
        result = Path("result.json")
        if outcome != "ok":
            self.assertFalse(result.exists())
            return outcome
        projected = json.loads(result.read_text())
        result.unlink()
        Path("reading.jsonl").unlink()
        return projected

    def project(self, mode, data):
        args = [mode, "41"] + (["93"] if mode in ("article", "article-refs") else [])
        return self.run_args(args, data)

    def parent_articles(self, mode, data):
        return self.run_args([mode, "41", "articles"], data)

    def article(self, urls):
        return self.project("article", {
            "id": "41", "author_id": "12", "article": {
                "id": "93", "title": "Title", "plain_text": "Body",
                "entities": {"urls": [{"text": url} for url in urls]}}})

    def test_article_counts_malformed_hosts_and_escapes_without_exposing_them(self):
        for url, reason in (("https://%/ref", "characters"), ("https://example.test/%zz", "characters"),
                            ("https://example.test/%", "characters"),
                            ("https://example.test/%0", "characters"),
                            ("https://bad..test/ref", "host"), ("https://-bad.test/ref", "host"),
                            ("https://bad_.test/ref", "host"),
                            ("https://999.999.999.999/ref", "host"),
                            ("https://example.test/ref?grant=%zz", "characters"),
                            ("https://%/ref#grant", "characters")):
            with self.subTest(url=url):
                result = self.article([url])
                self.assertIsInstance(result, dict, "Article body was discarded for one reference")
                self.assertEqual((result["internal_urls"], result["withheld_internal_urls"],
                                  result["unverified_internal_urls"],
                                  result["unverified_internal_url_checks"]),
                                 ([], 0, 1, {reason: 1}), "malformed reference was accepted")
                self.assertNotIn(url, json.dumps(result))
                self.assertNotIn("grant", json.dumps(result))

    def test_article_preserves_valid_literals_and_withholds_grants(self):
        urls = ["https://Example.test/ref%20name", "http://example.test:80/ref",
                "https://example.test.:443/ref", "https://例え.test/資料",
                "https://192.0.2.1/ref", "https://[2001:db8::1]/ref"]
        result = self.article(urls + ["https://example.test/ref?grant=%20",
                                      "https://example.test/ref#fragment"])
        self.assertEqual(result["internal_urls"], urls)
        self.assertEqual(result["withheld_internal_urls"], 2)
        self.assertEqual(result["unverified_internal_urls"], 0)

    def test_classifier_requires_nonempty_default_text(self):
        for fields in ({}, {"text": ""}, {"text": " \n"}, {"text": None},
                       {"text": 42}, {"text": []}, {"text": {}}):
            with self.subTest(fields=fields):
                self.assertIsInstance(self.project("classify", {"id": "41", **fields}), str,
                                      "insufficient response settled ordinary scope")

    def test_classifier_valid_ordinary_text_stays_private(self):
        result = self.project("classify", {"id": "41", "text": "PRIVATE_ORDINARY_TEXT"})
        self.assertEqual(result, {"id": "41", "disposition": "ordinary",
                                  "resources": {"posts": 1, "users": 1, "media": 0}})
        self.assertNotIn("PRIVATE", json.dumps(result))

    def test_classifier_keeps_uncertain_article_evidence_pending(self):
        for fields in ({"article_title": "Title"}, {"article": None}, {"article": {}},
                       {"entities": {"urls": [{"url": "https://t.co/a",
                                               "expanded_url": "https://x.com/i/article/93"}]}}):
            with self.subTest(fields=fields):
                self.assertIsInstance(self.project("classify", {
                    "id": "41", "text": "https://t.co/a", **fields}), str)

    def parent(self, mode, base, body, base_urls=(), long_urls=()):
        return self.project(mode, {
            "id": "41", "author_id": "12", "text": base,
            "entities": {"urls": list(base_urls)},
            "note_tweet": {"text": body, "entities": {"urls": list(long_urls)}}})

    def test_parent_conflicting_bodies_stay_partial_in_every_mode(self):
        for mode in ("parent", "parent-refs", "parent-media"):
            with self.subTest(mode=mode):
                result = self.parent(mode, "The vote passed.", "The vote failed.")
                self.assertEqual(result.get("body_consistency"), "conflicting")
                self.assertEqual(result["partial_reasons"], ["base-long-text-conflict"])
                self.assertEqual(result["base_text"], "The vote passed.")
                self.assertEqual(result["text"], "The vote failed.")

    def test_parent_literal_prefixes_and_ellipsis_reconcile(self):
        for base in ("First line", "First line…", "First line...", "First line\nLast line"):
            result = self.parent("parent", base, "First line\nLast line")
            self.assertEqual(result["body_consistency"], "consistent")
            self.assertEqual(result["partial_reasons"], [])
            self.assertEqual(result["base_text"], base)
            self.assertEqual(result["text"], "First line\nLast line")

    def test_parent_verified_url_aliases_reconcile_without_rewriting(self):
        target = "https://example.test/doc"
        base_urls = [{"url": "https://t.co/base", "expanded_url": target}]
        long_urls = [{"url": "https://t.co/long", "expanded_url": target}]
        for body in ("Read https://t.co/long.\nMore", "Read " + target + ".\nMore"):
            result = self.parent("parent", "Read https://t.co/base.", body, base_urls, long_urls)
            self.assertEqual(result["body_consistency"], "consistent")
            self.assertEqual(result["base_urls"], base_urls)
            self.assertEqual(result["urls"], long_urls)
            self.assertEqual(result["text"], body)

    def test_parent_unproven_or_conflicting_url_aliases_stay_partial(self):
        target = "https://example.test/doc"
        for base, body, base_urls, long_urls in (
                ("Read https://t.co/a", "Read https://t.co/b", [], []),
                ("Read https://t.co/a", "Read https://t.co/a/suffix",
                 [{"url": "https://t.co/a", "expanded_url": target}], []),
                ("Read https://t.co/a", "Read https://t.co/a",
                 [{"url": "https://t.co/a", "expanded_url": target}],
                 [{"url": "https://t.co/a", "expanded_url": target + "-different"}]),
                ("Read " + target, "Read " + target + "-different", [], []),
                ("…", "A whole body", [], [])):
            with self.subTest(base=base, body=body):
                result = self.parent("parent", base, body, base_urls, long_urls)
                self.assertEqual(result.get("body_consistency"), "conflicting")
                self.assertEqual(result["partial_reasons"], ["base-long-text-conflict"])

    def test_verified_teaser_suffix_preserves_literal_long_body_and_scope(self):
        alias = "https://t.co/teaser"
        for target, kind in (("https://twitter.com/i/web/status/41", "self"),
                             ("https://x.com/writer/status/41/photo/1", "photo"),
                             ("https://x.com/other/status/52/video/1", "video")):
            prefix = "긴 설명 " * 50 + "more"
            doc = {"url": "https://t.co/document", "expanded_url": "https://example.test/document"}
            body = prefix + " words and a link " + doc["url"]
            base = prefix + "… " + alias
            entity = {"url": alias, "expanded_url": target}
            attachments = {"media_keys": []} if kind == "self" else {
                "media_keys": ["3_1"], "media_source_tweet_id": ["52"]}
            data = {"id": "41", "author_id": "12", "text": base, "attachments": attachments,
                    "entities": {"urls": [entity]}, "note_tweet": {"text": body, "entities": {"urls": [doc]}},
                    "referenced_tweets": [{"type": "quoted", "id": "53"}]}
            with self.subTest(kind=kind):
                result = self.project("parent-refs", data)
                self.assertEqual(result["body_consistency"], "consistent")
                self.assertEqual((result["text"], result["base_text"]), (body, base))
                self.assertEqual((result["base_urls"], result["urls"]), ([entity], [doc]))
                self.assertEqual((result["quoted"], result["attachments"]), (["53"], attachments["media_keys"]))
                self.assertEqual(result["base_teaser_locator"], alias)

    def test_recorded_teaser_lengths_with_independent_document_aliases(self):
        alias = "https://t.co/0123456789"
        for base_length, long_length, suffix in ((277, 2117, ""), (304, 1306, "/photo/1")):
            target = "https://x.com/writer/status/41" + suffix
            short_doc = {"url": "https://t.co/base", "expanded_url": "https://example.test/doc"}
            long_doc = {"url": "https://t.co/long", "expanded_url": short_doc["expanded_url"]}
            prefix = ("Read " + short_doc["url"] + " for details. ").ljust(base_length - len(alias) - 1, "x")
            base = prefix + " " + alias
            body = (prefix.replace(short_doc["url"], long_doc["url"]) + " continued.").ljust(long_length, "y")
            data = {"id": "41", "author_id": "12", "text": base,
                    "entities": {"urls": [short_doc, {"url": alias, "expanded_url": target}]},
                    "note_tweet": {"text": body, "entities": {"urls": [long_doc]}},
                    "attachments": {"media_keys": ["3_1"] if suffix else []}}
            result = self.project("parent-refs", data)
            self.assertEqual((len(result["base_text"]), len(result["text"])), (base_length, long_length))
            self.assertEqual(result["body_consistency"], "consistent")
            self.assertEqual(result["urls"], [long_doc])

    def test_known_attachment_type_must_match_teaser_locator(self):
        alias = "https://t.co/media"
        data = {"id": "41", "author_id": "12", "text": "Opening " + alias,
                "note_tweet": {"text": "Opening and more words."},
                "entities": {"urls": [{"url": alias, "expanded_url": "https://x.com/w/status/41/photo/1"}]},
                "attachments": {"media_keys": ["13_1"]}}
        result = x.project(["parent-media", "41"], {"data": data, "includes": {
            "users": [{"id": "12", "username": "writer"}],
            "media": [{"media_key": "13_1", "type": "video"}]}})
        self.assertEqual(result["partial_reasons"], ["base-long-text-conflict"])
        self.assertIsNone(result["base_teaser_locator"])

    def test_unverified_teaser_suffix_cannot_clear_conflict(self):
        alias = "https://t.co/teaser"
        for target, keys, extra, base in (
                ("https://x.com/w/status/42", [], {}, "Opening"),
                ("https://x.com/w/status/41?share=1", [], {}, "Opening"),
                ("https://x.com.evil.test/w/status/41", [], {}, "Opening"),
                ("https://example.test/doc", [], {}, "Opening"),
                ("https://x.com/w/status/41/photo/1", [], {}, "Opening"),
                ("https://x.com/w/status/41/photo/2", ["3_1"], {}, "Opening"),
                ("https://x.com/w/status/42/photo/1", ["3_1"], {}, "Opening"),
                ("https://x.com/w/status/41/photo/1", ["3_1"], {"media_key": "3_2"}, "Opening"),
                ("https://x.com/w/status/41", [], {}, "False claim")):
            with self.subTest(target=target, base=base):
                data = {"id": "41", "author_id": "12", "text": base + " " + alias,
                        "attachments": {"media_keys": keys}, "note_tweet": {"text": "Opening words."},
                        "entities": {"urls": [{"url": alias, "expanded_url": target, **extra}]}}
                result = self.project("parent-refs", data)
                self.assertEqual(result["partial_reasons"], ["base-long-text-conflict"])
                self.assertIsNone(result["base_teaser_locator"])

    def test_parent_base_only_does_not_claim_reconciliation(self):
        result = self.project("parent", {"id": "41", "author_id": "12", "text": "Body"})
        self.assertEqual(result["body_consistency"], "uncompared")
        self.assertEqual(result["text"], result["base_text"])

    def test_parent_malformed_body_evidence_cannot_be_partial_content(self):
        for body in (None, "", 42):
            self.assertIsInstance(self.parent("parent", "Base", body), str)
        self.assertIsInstance(self.parent("parent", "Base", "Body", [{}]), str)

    def references(self, **fields):
        return self.project("parent-refs", {
            "id": "41", "author_id": "12", "text": "Body", **fields})

    def long_aliases(self, urls, alternate):
        body = "Read https://t.co/a and https://t.co/b"
        return self.project("parent", {
            "id": "41", "author_id": "12", "text": body,
            "note_tweet": {"text": body, "entities": {"urls": urls}},
            "note_post": {"text": body, "entities": {"urls": alternate}}})

    def test_long_aliases_ignore_url_order_and_duplicates(self):
        urls = [{"url": "https://t.co/" + key,
                 "expanded_url": "https://example.test/" + key} for key in ("a", "b")]
        for alternate in (urls[::-1], urls[::-1] + [urls[0]]):
            result = self.long_aliases(urls, alternate)
            self.assertIsInstance(result, dict, "equivalent URL mappings were rejected")
            self.assertEqual(result["urls"], urls)
            self.assertEqual(result["field"], "note_tweet")

    def test_long_aliases_reject_conflicting_or_malformed_mappings(self):
        urls = [{"url": "https://t.co/a", "expanded_url": "https://example.test/a"}]
        conflict = {"url": "https://t.co/a", "expanded_url": "https://example.test/other"}
        for alternate in ([], [conflict], urls + [conflict], [{}]):
            self.assertIsInstance(self.long_aliases(urls, alternate), str)
        self.assertIsInstance(self.long_aliases(urls + [conflict], urls + [conflict]), str)

    def dns_answers(self):
        return [(socket.AF_INET, socket.SOCK_STREAM, socket.IPPROTO_TCP, "", (ip, 443))
                for ip in ("1.1.1.1", "8.8.8.8")]

    def test_pinned_socket_tries_alternatives_once_before_dispatch(self):
        answers = self.dns_answers()
        first, second = MagicMock(), MagicMock()
        first.connect.side_effect = OSError("unreachable")
        with patch.object(socket, "getaddrinfo", return_value=[answers[0]] + answers) as dns, \
             patch.object(socket, "socket", side_effect=[first, second]) as sockets:
            try:
                connected = x.pinned_socket()
            except OSError:
                self.fail("reachable validated alternative was not attempted")
        self.assertIs(connected, second)
        dns.assert_called_once()
        self.assertEqual(sockets.call_count, 2)
        first.connect.assert_called_once_with(answers[0][4])
        first.close.assert_called_once()
        second.connect.assert_called_once_with(answers[1][4])
        second.close.assert_not_called()

    def test_pinned_socket_validates_all_answers_before_connecting(self):
        answers = self.dns_answers()
        answers.append((socket.AF_INET, socket.SOCK_STREAM, socket.IPPROTO_TCP, "",
                        ("127.0.0.1", 443)))
        with patch.object(socket, "getaddrinfo", return_value=answers), \
             patch.object(socket, "socket") as sockets:
            with self.assertRaises(x.Refused):
                x.pinned_socket()
            sockets.assert_not_called()

    def test_pinned_socket_shares_deadline_and_closes_failures(self):
        first, second = MagicMock(), MagicMock()
        first.connect.side_effect = TimeoutError("first timed out")
        second.connect.side_effect = OSError("second unreachable")
        with patch.object(socket, "getaddrinfo", return_value=self.dns_answers()), \
             patch.object(socket, "socket", side_effect=[first, second]), \
             patch.object(x.time, "monotonic", side_effect=[100, 100, 108]):
            with self.assertRaisesRegex(OSError, "second unreachable"):
                x.pinned_socket()
        self.assertEqual(first.settimeout.call_args.args, (7.5,))
        self.assertEqual(second.settimeout.call_args.args, (7,))
        first.close.assert_called_once()
        second.close.assert_called_once()

    def test_pinned_socket_deadline_and_cancellation_stop_attempts(self):
        for error, ticks, expected in ((TimeoutError("slow"), [100, 100, 115], TimeoutError),
                                       (KeyboardInterrupt(), [100, 100], KeyboardInterrupt)):
            with self.subTest(error=type(error)), \
                 patch.object(socket, "getaddrinfo", return_value=self.dns_answers()), \
                 patch.object(socket, "socket") as sockets, \
                 patch.object(x.time, "monotonic", side_effect=ticks):
                sockets.return_value.connect.side_effect = error
                with self.assertRaises(expected):
                    x.pinned_socket()
                sockets.assert_called_once()
                sockets.return_value.close.assert_called_once()

    def test_transport_never_retries_after_http_dispatch(self):
        with patch.object(x, "pinned_socket") as connect, \
             patch.object(x.ssl, "SSLContext"), \
             patch.object(x.http.client, "HTTPSConnection") as connections:
            connection = connections.return_value
            connection.request.side_effect = OSError("uncertain dispatch")
            with self.assertRaisesRegex(OSError, "uncertain dispatch"):
                x.get("/2/usage/credits", "SyntheticBearerOnly")
            connect.assert_called_once()
            connection.request.assert_called_once()
            connection.close.assert_called_once()

    def test_article_wrapper_accepts_equivalent_hosts_and_ports(self):
        for host in ("X.com", "WWW.X.COM", "Twitter.com", "www.TWITTER.com"):
            for scheme, suffix in (("https", ""), ("HTTPS", ":443")):
                url = scheme + "://" + host + suffix + "/i/article/93/"
                data = {"id": "41", "text": "https://t.co/a", "article": {"title": "Title"},
                        "entities": {"urls": [{"url": "https://t.co/a", "expanded_url": url}]}}
                with self.subTest(url=url):
                    result = self.project("classify", data)
                    self.assertIsInstance(result, dict, "equivalent Article wrapper was rejected")
                    self.assertEqual(result["article_id"], "93")
                    del data["article"]
                    self.assertEqual(self.project("classify", data), "incomplete:classify-ordinary",
                                     "Article omission incorrectly settled ordinary scope")

    def test_incidental_article_entity_is_not_a_wrapper_for_either_consumer(self):
        data = {"id": "41", "text": "A reference: https://t.co/a, then more words",
                "article": {"title": "Title"},
                "entities": {"urls": [{"url": "https://t.co/a", "expanded_url": "https://x.com/i/article/93"}]}}
        self.assertEqual(self.project("classify", data), "incomplete:article-identity")
        del data["article"]
        self.assertEqual(self.project("classify", data)["disposition"], "ordinary")
        # Without an Article object, a final Article link still settles nothing.
        data["text"] = "A reference: https://t.co/a"
        self.assertEqual(self.project("classify", data)["disposition"], "ordinary")

    def test_carrier_with_commentary_identifies_its_appended_article(self):
        # The shape of a carrier whose author wrote text before the Article
        # link X appends. The Article object has no ID of its own.
        alias, canonical = "https://t.co/a", "https://x.com/i/article/93"
        for text in ("First paragraph.\n\nSecond paragraph. " + alias,
                     "Words\n" + alias + "  \n", "Words " + canonical):
            data = {"id": "41", "author_id": "12", "text": text,
                    "article": {"title": "Title", "plain_text": "Body"},
                    "entities": {"urls": [{"url": alias, "expanded_url": canonical}]}}
            with self.subTest(text=text):
                for mode in ("classify", "article-refs", "article"):
                    self.assertEqual(self.project(mode, data)["article_id"], "93")
                for mode in ("parent-refs", "parent-media"):
                    result = self.parent_articles(mode, data)
                    self.assertEqual(result["carrier_article_id"], "93")
                    self.assertEqual(result["text"], text)

    def test_appended_article_link_stays_strict(self):
        alias, canonical = "https://t.co/a", "https://x.com/i/article/93"

        def carrier(text, *others, **article):
            return {"id": "41", "author_id": "12", "text": text,
                    "article": {"title": "Title", "plain_text": "Body", **article},
                    "entities": {"urls": [{"url": alias, "expanded_url": canonical},
                                          *({"url": u, "expanded_url": t} for u, t in others)]}}
        other_article = ("https://t.co/b", "https://x.com/i/article/94")
        cases = (
            # Another Article in the author's words makes the carrier's own uncertain.
            (carrier("See https://t.co/b first. " + alias, other_article), "incomplete:article-wrapper"),
            (carrier("Before " + alias, other_article), "incomplete:article-wrapper"),
            # So does another Article in a share, fragment or plain http spelling.
            *((carrier("See https://t.co/b first. " + alias, ("https://t.co/b", url)),
               "incomplete:article-wrapper")
              for url in ("https://x.com/i/article/94?s=20", "https://x.com/i/article/94#top",
                          "http://x.com/i/article/94", "https://Twitter.com/i/article/94/?t=1",
                          "https://mobile.twitter.com/i/article/94", "https://mobile.x.com/I/Article/94")),
            # Or an Article address written in the text with no entity for it.
            (carrier("See https://x.com/i/article/94 and " + alias), "incomplete:article-wrapper"),
            (carrier("See www.twitter.com/i/article/94?s=20 and " + alias), "incomplete:article-wrapper"),
            (carrier("See mobile.twitter.com/i/article/94 and " + alias), "incomplete:article-wrapper"),
            # The final token must be the whole link, not a prefix or a neighbour.
            (carrier("Words " + alias + "."), "incomplete:article-identity"),
            (carrier("Words " + alias + " end"), "incomplete:article-identity"),
            (carrier("Words https://t.co/b " + alias[:-1], other_article), "incomplete:article-identity"),
            # One alias with two targets stays ambiguous. Parent modes refuse
            # the conflicting alias before identity.
            (carrier("Words " + alias, (alias, "https://example.test/ref")), "incomplete:article-wrapper",
             "incomplete:url-alias-conflict"),
            # An explicit Article ID that disagrees with the appended link.
            (carrier("Words " + alias, id="94"), "incomplete:article-identity"),
        )
        for data, outcome, *parent in cases:
            with self.subTest(text=data["text"], entities=data["entities"]):
                for mode in ("classify", "article-refs", "article"):
                    self.assertEqual(self.project(mode, data), outcome)
                self.assertEqual(self.parent_articles("parent-media", data), (parent or [outcome])[0])
        # A non-Article link in the author's words does not compete.
        data = carrier("See https://t.co/c. " + alias, ("https://t.co/c", "https://example.test/ref"))
        self.assertEqual(self.project("article", data)["article_id"], "93")
        self.assertEqual(self.parent_articles("parent-media", data)["carrier_article_id"], "93")
        # A share link or a written address of the carrier's own Article, or a
        # look-alike host, leaves no doubt.
        for data in (carrier("See https://t.co/b. " + alias, ("https://t.co/b", canonical + "?s=20")),
                     carrier("See " + canonical + "?s=20 and " + alias),
                     carrier("See https://notx.com/i/article/94 and " + alias)):
            with self.subTest(text=data["text"], entities=data["entities"]):
                for mode in ("classify", "article-refs", "article"):
                    self.assertEqual(self.project(mode, data)["article_id"], "93")
                self.assertEqual(self.parent_articles("parent-media", data)["carrier_article_id"],
                                 "93")

    def test_wrapper_target_ambiguity_and_expanded_literal(self):
        canonical = "https://x.com/i/article/93"
        alias = "https://t.co/a"
        for body in (alias, canonical):
            for other in ("https://example.test/ref", "https://x.com/i/article/94"):
                with self.subTest(body=body, other=other):
                    data = {"id": "41", "author_id": "12", "text": body,
                            "article": {"title": "Title", "plain_text": "Body"},
                            "entities": {"urls": [{"url": alias, "expanded_url": canonical},
                                                  {"url": alias, "expanded_url": other}]}}
                    for mode in ("classify", "article-refs", "article"):
                        self.assertEqual(self.project(mode, data), "incomplete:article-wrapper")
                    del data["entities"]["urls"][1]
                    self.assertEqual(self.project("classify", data)["article_id"], "93")
                    self.assertEqual(self.project("article-refs", data)["article_id"], "93")
                    self.assertEqual(self.project("article", data)["article_id"], "93")
                    del data["article"]
                    self.assertEqual(self.project("classify", data), "incomplete:classify-ordinary")

    def test_article_wrapper_preserves_exact_destination_restrictions(self):
        for url in ("http://x.com/i/article/93", "https://x.com:80/i/article/93",
                    "https://x.com:8443/i/article/93", "https://x.com:/i/article/93",
                    "https://x.com:bad/i/article/93", "https://user@x.com/i/article/93",
                    "https://x.com.evil.test/i/article/93", "https://x.com./i/article/93",
                    "https://x.com/i/article/%39%33", "https://x.com/I/article/93",
                    "https://x.com/i/article/９３", "https://x.com/i/article/93/extra",
                    "https://x.com/i/article/93?", "https://x.com/i/article/93#",
                    "https://x.com/i/article/93?share=1", "https://x.com/i/article/93#title",
                    " https://x.com/i/article/93", "https://x.com/i/article/93\n",
                    "https://x.com\\@evil.test/i/article/93", "https://[x.com/i/article/93"):
            with self.subTest(url=url):
                result = self.project("classify", {
                    "id": "41", "text": "https://t.co/a", "article": {"title": "Title"},
                    "entities": {"urls": [{"url": "https://t.co/a", "expanded_url": url}]}})
                self.assertEqual(result, "incomplete:article-identity")

    def test_references_accept_reordered_and_duplicate_relations(self):
        refs = [{"type": "quoted", "id": "51"}, {"type": "replied_to", "id": "52"},
                {"type": "retweeted", "id": "53"}]
        for alternate in (refs[::-1], refs[::-1] + [refs[0]]):
            with self.subTest(alternate=alternate):
                result = self.references(referenced_tweets=refs, referenced_posts=alternate)
                self.assertIsInstance(result, dict, "equivalent typed relations were rejected")
                self.assertEqual(result["quoted"], ["51"])

    def test_references_validate_each_alias_before_comparison(self):
        valid = [{"type": "quoted", "id": "51"}]
        for bad in (None, {}, [None], [{}], [{"type": "unknown", "id": "51"}],
                    [{"type": "quoted", "id": 51}], [{"type": "quoted", "id": ""}]):
            for alias in ("referenced_tweets", "referenced_posts"):
                with self.subTest(bad=bad, alias=alias):
                    fields = dict(referenced_tweets=valid, referenced_posts=valid)
                    fields[alias] = bad
                    self.assertIsInstance(self.references(**fields), str)

    def test_references_reject_nonquote_membership_conflicts(self):
        quote = {"type": "quoted", "id": "51"}
        reply = {"type": "replied_to", "id": "52"}
        for alternate in ([quote], [quote, {"type": "replied_to", "id": "53"}],
                          [quote, {"type": "retweeted", "id": "52"}]):
            with self.subTest(alternate=alternate):
                self.assertIsInstance(self.references(referenced_tweets=[quote, reply],
                                                      referenced_posts=alternate), str)

    def test_references_accept_single_alias_and_empty_sets(self):
        for alias in ("referenced_tweets", "referenced_posts"):
            self.assertEqual(self.references(**{alias: []})["quoted"], [])
            self.assertEqual(self.references(**{alias: [{"type": "quoted", "id": "51"}]})
                             ["quoted"], ["51"])
        self.assertEqual(self.references(referenced_tweets=[], referenced_posts=[])["quoted"], [])


if __name__ == "__main__":
    unittest.main()
