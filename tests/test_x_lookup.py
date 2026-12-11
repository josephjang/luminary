"""Offline tests for the fixed transport and the per-mode output boundary."""
import ast
import collections
import contextlib
import hashlib
import importlib.util
import io
import json
import os
import re
import runpy
from pathlib import Path
import socket
import stat
import subprocess
import sys
import tempfile
import unittest
from types import SimpleNamespace
from unittest.mock import MagicMock, patch
from urllib.parse import parse_qs, urlsplit

SCRIPT = Path(__file__).resolve().parents[1] / "skills/summary/x_lookup.py"
spec = importlib.util.spec_from_file_location("x_lookup", SCRIPT)
x = importlib.util.module_from_spec(spec)
spec.loader.exec_module(x)

SECRET = "SyntheticBearerOnly"
ARTICLE = {"title": "PRIVATE_TITLE", "preview_text": "PRIVATE_PREVIEW",
           "plain_text": "PRIVATE_BODY", "cover_media": "3_1",
           "media_entities": [{"media_key": "3_2"}]}


def carrier():
    return {"id": "41", "author_id": "12", "text": "https://t.co/test",
            "entities": {"urls": [{"url": "https://t.co/test",
                                   "expanded_url": "https://x.com/i/article/93"}]},
            "article": ARTICLE.copy()}


@contextlib.contextmanager
def mock_https():
    with patch.object(x.ssl, "SSLContext") as contexts, \
         patch.object(x.http.client, "HTTPSConnection") as connections:
        connection = connections.return_value
        response = connection.getresponse.return_value.__enter__.return_value
        yield contexts, connection, response


class Reader(unittest.TestCase):
    def setUp(self):
        scratch = tempfile.TemporaryDirectory()
        self.addCleanup(scratch.cleanup)
        cwd = os.getcwd()
        os.chdir(scratch.name)
        self.addCleanup(os.chdir, cwd)
        self.result = Path("result.json")
        self.calls = []
        self.no_network = self.enterContext(patch.object(socket, "socket",
                                           side_effect=AssertionError("live socket")))
        self.enterContext(patch.object(socket, "getaddrinfo", side_effect=AssertionError("live DNS")))
        self.enterContext(patch.object(subprocess, "run", side_effect=AssertionError("real keyring")))

    def run_case(self, args, payload, status=200):
        def transport(path, token):
            self.assertEqual(token, SECRET)
            self.calls.append(path)
            return status, payload if isinstance(payload, bytes) else json.dumps(payload).encode()
        output = io.StringIO()
        with contextlib.redirect_stdout(output), contextlib.redirect_stderr(output):
            outcome = x.run(args, lambda: SECRET, transport)
        self.assertEqual(output.getvalue(), "")
        if outcome != "ok":
            self.assertFalse(self.result.exists())
            return outcome
        self.assertEqual(self.result.stat().st_mode & 0o777, 0o600)
        raw = self.result.read_text()
        self.assertNotIn(SECRET, raw)
        self.result.unlink()
        Path("reading.jsonl").unlink()
        return json.loads(raw)

    def test_credits(self):
        self.assertEqual(self.run_case(["credits"], {"data": {"total_balance": "1.23"}}),
                         {"total_balance_usd": "1.23"})
        self.assertEqual(self.calls, ["/2/usage/credits"])
        for bad in (None, -1, "Infinity", "NaN"):
            self.assertIsInstance(self.run_case(["credits"], {"data": {"total_balance": bad}}), str)

    def test_invalid_route_never_opens_keyring(self):
        for args in (["https://other.test"], ["parent", "1/other"], ["parent", "１"],
                     ["article", "23"], ["credits", "other"], ["classify", "1", "articles"]):
            self.assertEqual(x.run(args, self.fail, self.fail), "invalid-invocation-or-scratch")

    def test_scratch_before_keyring(self):
        os.chmod(".", 0o755)
        self.assertEqual(x.run(["credits"], self.fail, self.fail), "invalid-invocation-or-scratch")
        os.chmod(".", 0o700)
        self.result.symlink_to("elsewhere")
        self.assertEqual(x.run(["credits"], self.fail, self.fail), "invalid-invocation-or-scratch")
        self.assertFalse(Path("elsewhere").exists())

    def test_classifier_projection_and_fields(self):
        data = carrier()
        data["default_extra"] = "PRIVATE_OTHER"
        data["article"]["entities"] = {"links": ["PRIVATE_LINK"]}
        result = self.run_case(["classify", "41"], {"data": data})
        self.assertEqual(result, {"id": "41", "article_id": "93", "disposition": "article",
                                  "resources": {"posts": 1, "users": 0, "media": 0}})
        route = urlsplit(self.calls[0])
        self.assertEqual(route.path, "/2/tweets/41")
        fields = parse_qs(route.query)
        self.assertEqual(set(fields), {"tweet.fields"})
        self.assertNotIn("note_tweet", fields["tweet.fields"][0])
        self.assertNotIn("PRIVATE", json.dumps(result))
        del data["article"]
        self.assertEqual(self.run_case(["classify", "41"], {"data": data}), "incomplete:classify-ordinary")
        data["text"] = "PRIVATE_ORDINARY_POST"
        self.assertEqual(self.run_case(["classify", "41"], {"data": data})["disposition"], "ordinary")

    def test_article_identity_requires_carrier_evidence(self):
        for url in ("https://x.com.evil.test/i/article/93", "https://x.com@evil.test/i/article/93",
                    "https://x.com:8443/i/article/93", "https://x.com/i/article/%39%33"):
            data = carrier()
            data["entities"]["urls"][0]["expanded_url"] = url
            self.assertEqual(self.run_case(["classify", "41"], {"data": data}), "incomplete:article-identity")
        data = carrier()
        data["text"] = "An unrelated link https://t.co/test inside the author's words"
        self.assertEqual(self.run_case(["classify", "41"], {"data": data}), "incomplete:article-identity")
        data["article"]["id"] = "94"
        self.assertEqual(self.run_case(["classify", "41"], {"data": data})["article_id"], "94")
        data["text"] = "https://t.co/test"
        self.assertEqual(self.run_case(["classify", "41"], {"data": data}), "incomplete:article-identity")
        self.assertEqual(self.run_case(["article", "41", "94"], {"data": carrier()}), "incomplete:article-identity")

    def test_article_content_refs_and_missing_media(self):
        includes = {"users": [{"id": "12", "username": "renamed"}],
                    "media": [{"media_key": "3_1", "type": "photo", "url": "https://pbs.twimg.com/media/a"}]}
        payload = {"data": carrier(), "includes": includes}
        refs = self.run_case(["article-refs", "41", "93"], payload)
        self.assertEqual((refs["cover"], refs["inline"]), ("3_1", ["3_2"]))
        self.assertNotIn("PRIVATE", json.dumps(refs))
        result = self.run_case(["article", "41", "93"], payload)
        self.assertEqual(result["plain_text"], "PRIVATE_BODY")
        self.assertEqual(result["missing_media"], ["3_2"])
        self.assertEqual(result["resources"]["media"], 1)
        del payload["data"]["article"]["plain_text"]
        self.assertIsInstance(self.run_case(["article", "41", "93"], payload), str)

    def test_article_internal_urls_stay_in_content_mode(self):
        data = carrier()
        urls = ["https://docs.example.test/first", "https://example.test/second"]
        data["article"]["entities"] = {
            "urls": [{"text": url, "other": "PRIVATE_METADATA"} for url in urls],
            "code": ["PRIVATE_CODE_ENTITY"]}
        data["article"]["entities"]["urls"].append(
            {"text": "https://example.test/download?grant=PRIVATE_ACCESS_GRANT"})
        payload = {"data": data, "includes": {"users": [{"id": "12", "username": "writer"}]}}
        for args in (["classify", "41"], ["article-refs", "41", "93"],
                     ["parent-refs", "41", "articles"]):
            projection = self.run_case(args, payload)
            self.assertNotIn("internal_urls", projection)
            for url in urls:
                self.assertNotIn(url, json.dumps(projection))
            self.assertNotIn("PRIVATE", json.dumps(projection))
        content = self.run_case(["article", "41", "93"], payload)
        self.assertEqual(content["internal_urls"], urls)
        self.assertEqual(content["withheld_internal_urls"], 1)
        for canary in ("PRIVATE_METADATA", "PRIVATE_CODE_ENTITY", "PRIVATE_ACCESS_GRANT"):
            self.assertNotIn(canary, json.dumps(content))
        self.assertEqual(len(self.calls), 4)
        self.assertTrue(all(path.startswith("/2/tweets/41?") for path in self.calls))

    def test_malformed_article_internal_urls_do_not_reach_output(self):
        data = carrier()
        payload = {"data": data, "includes": {"users": [{"id": "12", "username": "writer"}]}}
        # A malformed entity structure still invalidates the whole projection.
        for entities in (None, {"urls": {}}, {"urls": [None]}, {"urls": [{}]},
                         {"urls": [{"text": ""}]}, {"urls": [{"text": 7}]}):
            with self.subTest(entities=entities):
                data["article"]["entities"] = entities
                self.assertIsInstance(self.run_case(["article", "41", "93"], payload), str)
        self.assertEqual(self.run_case(["article", "41", "93"], payload),
                         "incomplete:article-url-entities")
        del data["article"]["entities"]
        empty = self.run_case(["article", "41", "93"], payload)
        self.assertEqual((empty["internal_urls"], empty["unverified_internal_urls"],
                          empty["unverified_internal_url_checks"]), ([], 0, {}))

    def test_unverified_article_references_are_counted_never_exposed(self):
        # Well-formed entities whose text is not a checkable absolute http(s)
        # URL, such as tagged display text without a scheme, keep the Article
        # readable and appear only as fixed reason counts.
        spans = {"PRIVATE-SPAN.md": "scheme", "github.com/PRIVATE/repo": "scheme",
                 "relative/PRIVATE": "scheme", "file:///tmp/PRIVATE": "scheme",
                 "localhost:8080/PRIVATE": "scheme",
                 "https://user:PRIVATE@example.test/": "userinfo",
                 "https://example.test/\nPRIVATE": "characters",
                 "https://example.test/PRIVATE%zz": "characters",
                 "https://PRIVATE_.test/ref": "host", "https://[PRIVATE/ref": "host",
                 "https://example.test:8443/PRIVATE": "port",
                 "https://example.test:PRIVATE/ref": "port"}
        data = carrier()
        data["article"]["entities"] = {"urls": [{"text": "https://example.test/kept"}]
                                       + [{"text": span} for span in spans]}
        payload = {"data": data, "includes": {"users": [{"id": "12", "username": "writer"}]}}
        output = io.StringIO()
        with contextlib.redirect_stdout(output), contextlib.redirect_stderr(output):
            outcome = x.run(["article", "41", "93"], lambda: SECRET,
                            lambda *_: (200, json.dumps(payload).encode()))
        self.assertEqual((outcome, output.getvalue()), ("ok", ""))
        machine = json.loads(self.result.read_text())
        view = Path("reading.jsonl").read_text()
        self.assertEqual(machine["internal_urls"], ["https://example.test/kept"])
        self.assertEqual(machine["withheld_internal_urls"], 0)
        self.assertEqual(machine["unverified_internal_urls"], len(spans))
        expected = collections.Counter(spans.values())
        self.assertEqual(machine["unverified_internal_url_checks"], expected)
        self.assertLessEqual(set(expected), set(x.REFERENCE_CHECKS))
        # Every reason reference_problem returns is a literal from
        # REFERENCE_CHECKS, and every listed reason is returned, so a new
        # reason cannot turn a readable Article into an uncounted failure.
        tree = ast.parse(SCRIPT.read_text())
        function, = (node for node in ast.walk(tree)
                     if isinstance(node, ast.FunctionDef) and node.name == "reference_problem")
        returned = set()
        for node in ast.walk(function):
            if isinstance(node, ast.Return):
                self.assertIsInstance(node.value, ast.Constant, ast.unparse(node))
                returned.add(node.value.value)
        self.assertEqual(returned, set(x.REFERENCE_CHECKS) | {None})
        self.assertEqual(machine["plain_text"], "PRIVATE_BODY")
        for written in (json.dumps(machine), view):
            for span in spans:
                self.assertNotIn(span, written)
            self.assertNotIn("PRIVATE/", written)
            self.assertNotIn("PRIVATE-SPAN", written)
            self.assertNotIn("PRIVATE_.test", written)
        self.result.unlink()
        Path("reading.jsonl").unlink()
        # Other modes still expose no reference evidence at all.
        for args in (["classify", "41"], ["article-refs", "41", "93"]):
            self.assertNotIn("unverified_internal_urls", self.run_case(args, payload))

    def test_parent_projection_and_partial_enrichment(self):
        data = carrier()
        data.update(attachments={"media_keys": ["3_1", "13_2"]}, referenced_tweets=[
            {"type": "quoted", "id": "51"}, {"type": "quoted", "id": "51"},
            {"type": "replied_to", "id": "52"}, {"type": "retweeted", "id": "53"}])
        payload = {"data": data, "includes": {"users": [{"id": "12", "username": "another"}],
                   "media": [{"type": "video", "media_key": "13_2",
                              "media_source_tweet_id": "54", "variants": ["PRIVATE_VIDEO"]}]}}
        for field in ("note_tweet", "note_post"):
            data[field] = {"text": "Whole long-form text"}
            result = self.run_case(["parent-media", "41", "articles"], payload)
            self.assertEqual((result["text"], result["field"]), ("Whole long-form text", field))
            self.assertEqual(result["quoted"], ["51"])
            self.assertEqual(result["missing_media"], ["3_1"])
            self.assertEqual(result["carrier_article_id"], "93")
            self.assertNotIn("PRIVATE", json.dumps(result))
            del data[field]
        payload["includes"]["users"][0]["id"] = "13"
        self.assertEqual(self.run_case(["parent-media", "41"], payload), "incomplete:author-user")

    def test_text_only_parent_retains_unread_dependencies_without_expansions(self):
        data = {"id": "41", "author_id": "12", "text": "See the diagram.",
                "note_tweet": {"text": "See the diagram. It defines the routing method.",
                               "entities": {"urls": []}},
                "entities": {"urls": [{"url": "https://t.co/diagram",
                                         "expanded_url": "https://x.com/writer/status/41/photo/1"}]},
                "attachments": {"media_keys": ["3_1"]}}
        result = self.run_case(["parent", "41"], {"data": data})
        self.assertEqual(result.get("attachments"), ["3_1"])
        self.assertEqual(result["base_text"], data["text"])
        self.assertEqual(result["base_urls"], data["entities"]["urls"])
        self.assertEqual(result["dependency_coverage"], {
            "base_urls": "known", "urls": "known", "attachments": "known"})
        query = parse_qs(urlsplit(self.calls[0]).query)
        self.assertEqual(set(query), {"tweet.fields"})
        self.assertTrue({"entities", "attachments"} <= set(query["tweet.fields"][0].split(",")))
        self.assertNotIn("referenced_tweets", query["tweet.fields"][0])
        self.assertNotIn("media", result)
        self.assertEqual(len(self.calls), 1)

    def test_text_only_parent_distinguishes_empty_unknown_and_other_attachments(self):
        data = {"id": "41", "author_id": "12", "text": "Body"}
        unknown = self.run_case(["parent", "41"], {"data": data})
        self.assertEqual(unknown.get("dependency_coverage"), {
            "base_urls": "unknown", "urls": "unknown", "attachments": "unknown"})
        data.update(entities={"urls": []}, attachments={"media_keys": []})
        empty = self.run_case(["parent", "41"], {"data": data})
        self.assertEqual(empty["attachments"], [])
        self.assertFalse(empty["other_attachment"])
        self.assertEqual(set(empty["dependency_coverage"].values()), {"known"})
        data["attachments"] = {"poll_ids": ["71"]}
        self.assertTrue(self.run_case(["parent", "41"], {"data": data})["other_attachment"])

    def test_text_only_parent_rejects_malformed_attachment_evidence(self):
        for attachments in (None, [], {"media_keys": None}, {"media_keys": ["invalid"]}):
            with self.subTest(attachments=attachments):
                result = self.run_case(["parent", "41"], {"data": {
                    "id": "41", "author_id": "12", "text": "Body", "attachments": attachments}})
                self.assertIsInstance(result, str, "malformed attachment evidence was discarded")

    def test_malformed_references_and_aliases(self):
        data = carrier()
        for value in (None, [{}], [{"type": "unknown", "id": "1"}], [{"type": "quoted", "id": 3}]):
            data["referenced_tweets"] = value
            self.assertIsInstance(self.run_case(["parent-refs", "41"], {"data": data}), str)
        del data["referenced_tweets"]
        self.assertEqual(self.run_case(["parent-refs", "41"], {"data": data})["quoted"], [])
        data["note_tweet"], data["note_post"] = {"text": "one"}, {"text": "two"}
        self.assertEqual(self.run_case(["parent", "41"], {"data": data}), "long-body-conflict")

    def test_long_body_conflict_preserves_only_sanitized_evidence(self):
        for first, second, relation in (
                ("PRIVATE_SHORT", "PRIVATE_SHORT and extra", "note_tweet-prefix-of-note_post"),
                ("PRIVATE_SHORT and extra", "PRIVATE_SHORT", "note_post-prefix-of-note_tweet"),
                ("PRIVATE_α", "PRIVATE_β", "neither")):
            with self.subTest(relation=relation):
                data = {"id": "41", "author_id": "12", "text": "PRIVATE_BASE",
                        "note_tweet": {"text": first}, "note_post": {"text": second},
                        "extra": SECRET}
                outcome = self.run_case(["parent", "41"], {"data": data})
                self.assertEqual(outcome, "long-body-conflict")
                diagnostic = Path("diagnostic.json")
                self.assertEqual(diagnostic.stat().st_mode & 0o777, 0o600)
                raw = diagnostic.read_text()
                self.assertNotIn("PRIVATE", raw)
                self.assertNotIn(SECRET, raw)
                self.assertEqual(json.loads(raw), {
                    "reason": "long-body-conflict", "id": "41", "author_id": "12",
                    "bodies": [{"field": field, "sha256": hashlib.sha256(body.encode()).hexdigest(),
                                "characters": len(body), "utf8_bytes": len(body.encode())}
                               for field, body in (("note_tweet", first), ("note_post", second))],
                    "prefix_relationship": relation})
                diagnostic.unlink()
        self.assertEqual(len(self.calls), 3)

    def test_long_body_conflict_requires_validated_identity_and_bodies(self):
        for change in ({"id": "42"}, {"author_id": "invalid"}, {"withheld": {}},
                       {"note_post": {"text": ""}}, {"note_post": {"text": 42}}):
            with self.subTest(change=change):
                data = {"id": "41", "author_id": "12", "text": "Base",
                        "note_tweet": {"text": "one"}, "note_post": {"text": "two"}, **change}
                outcome = self.run_case(["parent", "41"], {"data": data})
                self.assertIsInstance(outcome, str)
                self.assertNotEqual(outcome, "long-body-conflict")
                self.assertFalse(Path("diagnostic.json").exists())

    def test_long_body_conflict_precedes_malformed_url_metadata(self):
        for field in ("entities", "note_tweet", "note_post"):
            with self.subTest(field=field):
                data = {"id": "41", "author_id": "12", "text": "Base",
                        "note_tweet": {"text": "one"}, "note_post": {"text": "one and extra"}}
                if field == "entities":
                    data[field] = {"urls": [{}]}
                else:
                    data[field]["entities"] = {"urls": [
                        {"url": "https://t.co/a", "expanded_url": "https://example.test/a"},
                        {"url": "https://t.co/a", "expanded_url": "https://example.test/b"}]}
                self.assertEqual(self.run_case(["parent", "41"], {"data": data}),
                                 "long-body-conflict")
                diagnostic = Path("diagnostic.json")
                d = json.loads(diagnostic.read_text())
                self.assertEqual(d["prefix_relationship"], "note_tweet-prefix-of-note_post")
                diagnostic.unlink()

    def test_long_body_conflict_diagnostic_cannot_overwrite_existing_file(self):
        diagnostic = Path("diagnostic.json")
        diagnostic.write_text("existing")
        data = {"id": "41", "author_id": "12", "text": "Base",
                "note_tweet": {"text": "one"}, "note_post": {"text": "two"}}
        self.assertEqual(self.run_case(["parent", "41"], {"data": data}),
                         "long-body-conflict-no-diagnostic")
        self.assertEqual(diagnostic.read_text(), "existing")

    def test_long_body_conflict_removes_partial_diagnostic_on_write_failure(self):
        original_fdopen = os.fdopen

        @contextlib.contextmanager
        def failed_output(fd, mode):
            with original_fdopen(fd, mode) as output:
                def write(data):
                    output.write(data[:10])
                    raise OSError("disk full")
                yield SimpleNamespace(write=write)

        data = {"id": "41", "author_id": "12", "text": "Base",
                "note_tweet": {"text": "one"}, "note_post": {"text": "two"}}
        with patch.object(os, "fdopen", side_effect=failed_output):
            self.assertEqual(self.run_case(["parent", "41"], {"data": data}),
                             "long-body-conflict-no-diagnostic")
        self.assertFalse(Path("diagnostic.json").exists())

    def test_long_body_conflict_diagnostic_filters_credential_collisions(self):
        # Even validated numeric source IDs must not echo a numeric credential.
        data = {"id": "41", "author_id": "12", "text": "Base",
                "note_tweet": {"text": "one"}, "note_post": {"text": "two"}}
        outcome = x.run(["parent", "41"], lambda: "41",
                        lambda *args: (200, json.dumps({"data": data}).encode()))
        self.assertEqual(outcome, "long-body-conflict-no-diagnostic")
        self.assertFalse(self.result.exists())
        self.assertFalse(Path("diagnostic.json").exists())

    def test_orphan_media_and_unsupported_reference(self):
        payload = {"data": carrier(), "includes": {
            "users": [{"id": "12", "username": "writer"}],
            "media": [{"media_key": "3_99", "type": "photo", "url": "unused"}]}}
        self.assertEqual(self.run_case(["article", "41", "93"], payload), "incomplete:media-unrequested")
        self.assertEqual(self.run_case(["parent-media", "41"], payload), "incomplete:media-unrequested")
        payload["data"]["article"]["media_entities"] = [{}]
        self.assertIsInstance(self.run_case(["article-refs", "41", "93"], payload), str)
        payload["errors"] = None
        self.assertEqual(self.run_case(["classify", "41"], payload), "restricted-or-unresolved")

    def test_complete_article_body_and_changes_between_parent_reads(self):
        data = carrier()
        data["article"]["plain_text"] = "one long section\n" * 4096 + "last paragraph"
        includes = {"users": [{"id": "12", "username": "writer"}], "media": [
            {"media_key": k, "type": "photo", "url": "https://pbs.twimg.com/media/" + k}
            for k in ("3_1", "3_2")]}
        result = self.run_case(["article", "41", "93"], {"data": data, "includes": includes})
        self.assertEqual(result["plain_text"], data["article"]["plain_text"])
        self.assertFalse(result["missing_media"])
        judge = self.run_case(["parent-refs", "41", "articles"], {"data": data})
        data["referenced_tweets"] = [{"type": "quoted", "id": "99"}]
        independently_read = self.run_case(["parent-refs", "41", "articles"], {"data": data})
        self.assertEqual(judge["text"], independently_read["text"])
        self.assertNotEqual(judge["quoted"], independently_read["quoted"])
        self.assertEqual(len(self.calls), 3)

    def test_actual_reading_view_round_trips_all_fields_and_article_tail(self):
        body = ("첫 줄\r\nQuote \"\\\t🙂 e\u0301\x00\x85\u2028\u2029" * 1200
                + "x" * 6000 + "\n마지막 문단🪶\n")
        data = carrier()
        data["article"]["plain_text"] = body
        payload = {"data": data, "extra": "PRIVATE_RAW_PAYLOAD", "includes": {
            "users": [{"id": "12", "username": "writer"}]}}
        requests = []
        def transport(path, token):
            requests.append(path)
            return 200, json.dumps(payload).encode()
        self.assertEqual(x.run(["article", "41", "93"], lambda: SECRET, transport), "ok")
        self.assertEqual(len(requests), 1)
        machine = json.loads(self.result.read_bytes())
        path = Path("reading.jsonl")
        self.assertEqual(path.stat().st_mode & 0o777, 0o600)
        raw = path.read_bytes()
        for hidden in (SECRET, "PRIVATE_RAW_PAYLOAD"):
            self.assertNotIn(hidden.encode(), raw)
        lines = raw.decode("utf-8").splitlines(keepends=True)
        fields = {}
        pending = ""
        for line in lines[:-1]:
            self.assertLessEqual(len(line.encode()), 2048)
            chunk = json.loads(line)
            self.assertEqual(chunk["start"], len(pending))
            self.assertLessEqual(len(chunk["chunk"]), x.READING_CHARS)
            pending += chunk["chunk"]
            self.assertEqual(chunk["end"], len(pending))
            self.assertEqual(chunk["field_end"], chunk["end"] == chunk["total"])
            if chunk["field_end"]:
                self.assertNotIn(chunk["field"], fields)
                fields[chunk["field"]] = pending if chunk["format"] == "text" else json.loads(pending)
                pending = ""
        self.assertEqual(pending, "")
        self.assertEqual(fields, machine)
        self.assertEqual(fields["plain_text"], body)
        self.assertEqual(json.loads(lines[-1]), {"projection_end": True, "fields": len(fields)})

    def test_reading_view_uses_validated_mode_projection_only(self):
        data = carrier()
        self.assertEqual(x.run(["classify", "41"], lambda: SECRET,
                               lambda *_: (200, json.dumps({"data": data}).encode())), "ok")
        view = Path("reading.jsonl").read_text()
        self.assertIn('"field":"article_id"', view)
        for hidden in ("PRIVATE", SECRET, "https://t.co/test"):
            self.assertNotIn(hidden, view)

    def test_refused_reads_and_standalone_render_never_render(self):
        with patch.object(x, "write_reading_view", side_effect=AssertionError("rendered failed input")):
            for status, data in ((403, {}), (200, {"data": {"id": "42"}}),
                                 (200, {"data": {"id": "41", "author_id": "12", "text": SECRET}})):
                self.assertNotEqual(self.run_case(["parent", "41"], data, status), "ok")
                self.assertFalse(Path("reading.jsonl").exists())
            self.assertEqual(x.run(["render", "/tmp/untrusted"], self.fail, self.fail),
                             "invalid-invocation-or-scratch")

    def test_failed_render_cleans_partial_files_and_preserves_other_files(self):
        data = carrier()
        view = Path("reading.jsonl")
        view.symlink_to("untouched")
        transport = lambda *_: (200, json.dumps({"data": data}).encode())
        self.assertNotEqual(x.run(["classify", "41"], lambda: SECRET, transport), "ok")
        self.assertFalse(self.result.exists())
        self.assertTrue(view.is_symlink())
        self.assertFalse(Path("untouched").exists())
        view.unlink()
        # The projected body cannot be rendered as valid UTF-8. This occurs
        # after earlier fields have already been written to the reading view.
        data["text"] = "invalid scalar \ud800"
        self.assertNotEqual(x.run(["parent", "41"], lambda: SECRET, transport), "ok")
        self.assertFalse(view.exists())
        self.assertFalse(self.result.exists())

    def test_errors_and_identity(self):
        for status in (301, 400, 401, 402, 403, 404, 410, 429, 500):
            result = self.run_case(["parent", "41"], SECRET.encode(), status)
            self.assertIn(result, {"unavailable", "restricted-or-unresolved",
                                   "incomplete:http-status"})
            if status in (403, 404, 410):
                self.assertEqual(result, "restricted-or-unresolved")
            if status in (301, 400):
                self.assertEqual(result, "incomplete:http-status")
        for payload in (b"{", b'{"data":{},"data":{}}', {"data": {"id": "42"}},
                        {"data": {"id": "41", "withheld": {}}}, {"errors": [{"detail": SECRET}]}):
            self.assertIsInstance(self.run_case(["parent", "41"], payload), str)
        data = carrier()
        data["text"] = SECRET
        self.assertEqual(self.run_case(["parent", "41"], {"data": data}), "incomplete:credential-echo")

    def test_allowlisted_403_problems_and_no_raw_error_output(self):
        base = "https://api.x.com/2/problems/"
        for kind in ("client-forbidden", "unsupported-authentication"):
            problem = {"type": base + kind, "status": 403, "detail": SECRET}
            for payload in (problem, {"errors": [problem]}):
                self.assertEqual(self.run_case(["parent", "41"], payload, 403), "unavailable")
        entitlement = {"type": base + "client-forbidden", "client_id": "12",
                       "reason": "client-not-enrolled", "required_enrollment": "endpoint access"}
        self.assertEqual(self.run_case(["parent", "41"], entitlement, 403), "unavailable")
        unsupported = {"type": base + "unsupported-authentication",
                       "provided_auth_type": "OAuth 2.0 App-Only",
                       "supported_auth_types": ["OAuth 2.0 User Context", "OAuth 1.0a User Context"]}
        self.assertEqual(self.run_case(["parent", "41"], unsupported, 403), "unavailable")

    def test_ambiguous_403_problems_stay_restricted(self):
        base = "https://api.x.com/2/problems/"
        app = {"type": base + "client-forbidden"}
        resource = {"type": base + "not-authorized-for-resource"}
        unsupported = {"type": base + "unsupported-authentication"}
        for problem in (resource, {"type": base + "missing-scopes"}, {"type": "client-forbidden"},
                        {"detail": "not enrolled"}, {**app, "reason": "unknown"},
                        {**app, "resource_id": "41"}, {**app, "status": 403.0},
                        {**app, "errors": [resource]}, {"errors": [app, resource]},
                        {"errors": [app], "data": {}}, {**app, "detail": {}},
                        {"type": base + "client-forbidden?other"}, b"invalid", b"{}", b'[]',
                        b'{"type":"resource","type":"https://api.x.com/2/problems/client-forbidden"}',
                        {**app, "detail": "x" * x.MAX_PROBLEM},
                        {**app, "supported_auth_types": ["app"]},
                        {**unsupported, "provided_auth_type": {}},
                        {**unsupported, "supported_auth_types": "user"},
                        {**unsupported, "supported_auth_types": []},
                        {**unsupported, "supported_auth_types": [13]},
                        {**unsupported, "provided_auth_type": "app", "supported_auth_types": ["app"]}):
            with self.subTest(payload_kind=type(problem)):
                self.assertEqual(self.run_case(["parent", "41"], problem, 403), "restricted-or-unresolved")
        self.assertFalse(Path("diagnostic.json").exists())

    def test_get_bounds_403_content_before_translation(self):
        raw = b'{"type":"https://api.x.com/2/problems/client-forbidden"}'
        for mime, length, body, expected in (("application/problem+json", None, raw, raw),
                    ("application/json", str(len(raw)), raw, raw),
                    ("application/json", str(len(raw) + 1), raw, b""),
                    ("text/html", None, raw, b""),
                    ("application/json", str(x.MAX_PROBLEM + 1), raw, b""),
                    ("application/json", None, b"x" * (x.MAX_PROBLEM + 1), b"")):
            with self.subTest(mime=mime, length=length), patch.object(x, "pinned_socket"), \
                 mock_https() as (_, conn, response):
                response.status = 403
                response.getheader.side_effect = [mime, length]
                response.read.return_value = body
                self.assertEqual(x.get("/2/tweets/41", SECRET), (403, expected))
                conn.request.assert_called_once()
                if response.read.called:
                    response.read.assert_called_once_with(x.MAX_PROBLEM + 1)

    def mock_bus(self, uid=1001):
        runtime = f"/run/user/{uid}"
        self.enterContext(patch.object(os, "getuid", return_value=uid))
        self.enterContext(patch.object(os, "geteuid", return_value=uid))
        entries = {
            "/run": SimpleNamespace(st_uid=0, st_mode=stat.S_IFDIR | 0o755),
            "/run/user": SimpleNamespace(st_uid=0, st_mode=stat.S_IFDIR | 0o755),
            runtime: SimpleNamespace(st_uid=uid, st_mode=stat.S_IFDIR | 0o700),
            runtime + "/bus": SimpleNamespace(st_uid=uid, st_mode=stat.S_IFSOCK | 0o666),
        }
        real_lstat = os.lstat

        def lookup(path):
            return entries[path] if path in entries else real_lstat(path)

        self.enterContext(patch.object(os, "lstat", side_effect=lookup))
        return entries

    def test_missing_or_unsafe_session_bus_refuses_keyring(self):
        entries = self.mock_bus()
        for path, mode, owner in (
                ("/run/user/1001/bus", stat.S_IFREG, 1001),
                ("/run/user/1001/bus", stat.S_IFLNK, 1001),
                ("/run/user/1001/bus", stat.S_IFSOCK, 1002),
                ("/run/user/1001", stat.S_IFDIR | 0o777, 1001),
                ("/run/user/1001", stat.S_IFLNK, 1001),
                ("/run/user/1001", stat.S_IFDIR | 0o700, 1002),
                ("/run/user", stat.S_IFDIR | 0o777, 0)):
            with self.subTest(path=path, mode=mode, owner=owner), patch.dict(entries, {
                    path: SimpleNamespace(st_uid=owner, st_mode=mode)}):
                with self.assertRaisesRegex(x.Refused, "^unavailable$"):
                    x.bearer()
        with patch.object(os, "lstat", side_effect=FileNotFoundError):
            with self.assertRaisesRegex(x.Refused, "^unavailable$"):
                x.bearer()
        with patch.object(os, "geteuid", return_value=0):
            with self.assertRaisesRegex(x.Refused, "^unavailable$"):
                x.bearer()

    def test_no_secret_in_lookup_arguments_or_error(self):
        self.mock_bus()
        with patch.dict(os.environ, {"DBUS_SESSION_BUS_ADDRESS": "tcp:host=wrong.test",
                                     "TEST_TOKEN": SECRET}), patch.object(subprocess, "run") as lookup:
            lookup.return_value = subprocess.CompletedProcess([], 0, SECRET.encode() + b"\n")
            self.assertEqual(x.bearer(), SECRET)
            self.assertEqual(lookup.call_args.kwargs["env"],
                             {"DBUS_SESSION_BUS_ADDRESS": "unix:path=/run/user/1001/bus"})
            self.assertNotIn(SECRET, str(lookup.call_args))
            lookup.return_value = subprocess.CompletedProcess([], 1, SECRET.encode())
            with self.assertRaisesRegex(x.Refused, "^unavailable$"):
                x.bearer()

    def run_cli(self, entry, args, payload):
        """Run entry as the CLI with injected keyring, DNS, socket and HTTPS.

        Returns the exit code, stdout, stderr and the keyring call arguments.
        """
        argv = [str(entry), *args]
        with patch.object(sys, "argv", argv), \
             patch.object(subprocess, "run") as keyring, \
             patch.object(socket, "getaddrinfo", return_value=[(
                 socket.AF_INET, socket.SOCK_STREAM, socket.IPPROTO_TCP, "", ("1.1.1.1", 443))]), \
             patch.object(socket, "socket"), mock_https() as (_, _, response), \
             contextlib.redirect_stdout(io.StringIO()) as out, \
             contextlib.redirect_stderr(io.StringIO()) as err:
            keyring.return_value = subprocess.CompletedProcess([], 0, SECRET.encode())
            response.status = 200
            response.getheader.side_effect = lambda key, default=None: (
                "application/json" if key == "Content-Type" else default)
            response.read.return_value = json.dumps(payload).encode()
            with self.assertRaises(SystemExit) as exit_status:
                runpy.run_path(str(entry), run_name="__main__")
        return exit_status.exception.code, out.getvalue(), err.getvalue(), keyring.call_args

    def test_shared_cli_and_symlink_entry_with_injected_io(self):
        checkout = SCRIPT.parents[2]
        entries = [SCRIPT, checkout / ".agents/skills/summary/x_lookup.py"]
        self.assertTrue(entries[0].samefile(entries[1]))
        self.mock_bus(os.getuid())
        for entry in entries:
            args = ["classify", "41"]
            code, out, err, keyring = self.run_cli(entry, args, {"data": carrier()})
            self.assertEqual(code, 0)
            self.assertEqual((out, err), ("ok\n", ""))
            self.assertNotIn(SECRET, str([str(entry), *args]) + str(keyring))
            result = json.loads(self.result.read_text())
            self.assertEqual(result["article_id"], "93")
            self.assertNotIn("PRIVATE", json.dumps(result))
            self.result.unlink()
            Path("reading.jsonl").unlink()

    def test_public_dns_checked_and_pinned_once(self):
        def answer(ip):
            return (socket.AF_INET, socket.SOCK_STREAM, socket.IPPROTO_TCP, "", (ip, 443))
        with patch.object(socket, "getaddrinfo", return_value=[answer("1.1.1.1"), answer("127.0.0.1")]):
            with self.assertRaises(x.Refused):
                x.pinned_socket()
        self.no_network.assert_not_called()
        fake_socket = MagicMock()
        with patch.object(socket, "getaddrinfo", side_effect=[[answer("1.1.1.1")], self.fail]) as dns, \
             patch.object(socket, "socket", return_value=fake_socket):
            self.assertIs(x.pinned_socket(), fake_socket)
            dns.assert_called_once()
            fake_socket.connect.assert_called_once_with(("1.1.1.1", 443))

    def test_transport_rejects_truncated_response(self):
        with patch.object(x, "pinned_socket"), mock_https() as (_, _, response):
            response.status = 200
            response.getheader.side_effect = ["application/json", "100"]
            response.read.return_value = b"{}"
            with self.assertRaisesRegex(x.Refused, "^incomplete$") as refused:
                x.get("/2/usage/credits", SECRET)
            self.assertEqual(refused.exception.check, "body-length")

    def test_article_failures_name_only_the_failed_check(self):
        users = [{"id": "12", "username": "writer"}]
        photo = {"media_key": "3_1", "type": "photo", "url": "https://pbs.twimg.com/media/PRIVATE"}
        cases = {
            "media-duplicate": lambda d, i: i.update(media=[photo, dict(photo)]),
            "media-unrequested": lambda d, i: i.update(media=[dict(photo, media_key="3_99")]),
            "media-url": lambda d, i: i.update(media=[dict(photo, url=" ")]),
            "media-type": lambda d, i: i.update(media=[dict(photo, type="")]),
            "article-cover": lambda d, i: d["article"].update(cover_media=None),
            "article-media-entities": lambda d, i: d["article"].update(media_entities=[{}]),
            "article-title": lambda d, i: d["article"].update(title=""),
            "article-plain-text": lambda d, i: d["article"].update(plain_text=" \n"),
            "article-preview-text": lambda d, i: d["article"].update(preview_text=""),
            "article-url-entities": lambda d, i: d["article"].update(entities={"urls": [None]}),
            "author-user": lambda d, i: i.update(users=users * 2),
            "author-username": lambda d, i: i.update(users=[{"id": "12", "username": "PRIVATE!"}]),
            "created-at": lambda d, i: d.update(created_at=""),
            "article-identity": lambda d, i: d["article"].update(id="94"),
        }
        for check, damage in cases.items():
            with self.subTest(check=check):
                data, includes = carrier(), {"users": list(users)}
                data["article"]["plain_text"] = "PRIVATE_BODY"
                damage(data, includes)
                outcome = self.run_case(["article", "41", "93"], {"data": data, "includes": includes})
                self.assertEqual(outcome, "incomplete:" + check)
                self.assertIn(check, x.CHECKS)
                self.assertEqual(os.listdir("."), [])

    def test_failure_check_names_come_only_from_the_closed_list(self):
        def project(*_):
            raise x.Refused("incomplete", "PRIVATE_BODY")
        with patch.object(x, "project", project):
            self.assertEqual(self.run_case(["parent", "41"], {"data": carrier()}),
                             "incomplete:unlisted")
        def unnamed(*_):
            raise x.Refused("incomplete")
        with patch.object(x, "project", unnamed):
            self.assertEqual(self.run_case(["parent", "41"], {"data": carrier()}),
                             "incomplete:unlisted")
        # Every check name in the helper is a literal from CHECKS, and every
        # listed name is used, so the list stays the complete vocabulary.
        tree = ast.parse(SCRIPT.read_text())
        positions = {"require": 1, "post_id": 1, "media_key": 1, "objects": 2, "text_field": 2,
                     "Refused": 1}
        used = set()
        for node in ast.walk(tree):
            if not (isinstance(node, ast.Call) and isinstance(node.func, ast.Name)
                    and node.func.id in positions):
                continue
            position = positions[node.func.id]
            if node.func.id == "Refused" and len(node.args) <= position:
                continue  # An outcome without a check name.
            self.assertEqual(len(node.args), position + 1, ast.unparse(node))
            argument = node.args[position]
            if isinstance(argument, ast.Name) and argument.id == "check":
                continue  # A helper passing its own caller's name through.
            self.assertIsInstance(argument, ast.Constant, ast.unparse(node))
            used.add(argument.value)
        self.assertEqual(used, set(x.CHECKS))
        self.assertTrue(all(re.fullmatch(r"[a-z]+(?:-[a-z]+)*", c) for c in x.CHECKS))

    def test_cli_prints_the_failed_check_and_keeps_no_content(self):
        self.mock_bus(os.getuid())
        data = carrier()
        includes = {"users": [{"id": "12", "username": "writer"}], "media": [
            {"media_key": "3_1", "type": "photo", "url": "https://pbs.twimg.com/media/PRIVATE"}] * 2}
        code, out, err, _ = self.run_cli(SCRIPT, ["article", "41", "93"],
                                         {"data": data, "includes": includes})
        self.assertEqual(code, 1)
        self.assertEqual((out, err), ("incomplete:media-duplicate\n", ""))
        self.assertEqual(os.listdir("."), [])

    def test_tls_and_no_redirect_follow(self):
        with patch.object(x, "pinned_socket") as raw, \
             mock_https() as (contexts, connection, response):
            response.status = 302
            self.assertEqual(x.get("/2/usage/credits", SECRET), (302, b""))
            contexts.assert_called_once_with(x.ssl.PROTOCOL_TLS_CLIENT)
            contexts.return_value.wrap_socket.assert_called_once_with(raw.return_value.__enter__.return_value,
                                                                     server_hostname="api.x.com")
            connection.request.assert_called_once_with("GET", "/2/usage/credits", headers={
                "Authorization": "Bearer " + SECRET, "Accept": "application/json"})
            self.assertFalse(connection.auto_open)


if __name__ == "__main__":
    unittest.main()
