"""Offline regressions for validation of external Post Lookup evidence."""
import importlib.util
import json
import os
from pathlib import Path
import socket
import subprocess
import tempfile
import unittest
from unittest.mock import patch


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

    def project(self, mode, data):
        args = [mode, "41"] + (["93"] if mode == "article" else [])
        payload = {"data": data, "includes": {"users": [{"id": "12", "username": "writer"}]}}
        outcome = x.run(args, lambda: "SyntheticBearerOnly",
                        lambda path, token: (200, json.dumps(payload).encode()))
        result = Path("result.json")
        if outcome != "ok":
            self.assertFalse(result.exists())
            return outcome
        projected = json.loads(result.read_text())
        result.unlink()
        return projected

    def article(self, urls):
        return self.project("article", {
            "id": "41", "author_id": "12", "article": {
                "id": "93", "title": "Title", "plain_text": "Body",
                "entities": {"urls": [{"text": url} for url in urls]}}})

    def test_article_rejects_malformed_hosts_and_escapes(self):
        for url in ("https://%/ref", "https://example.test/%zz",
                    "https://example.test/%", "https://example.test/%0",
                    "https://bad..test/ref", "https://-bad.test/ref",
                    "https://bad_.test/ref", "https://999.999.999.999/ref",
                    "https://example.test/ref?grant=%zz", "https://%/ref#grant"):
            with self.subTest(url=url):
                self.assertIsInstance(self.article([url]), str, "malformed reference was accepted")

    def test_article_preserves_valid_literals_and_withholds_grants(self):
        urls = ["https://Example.test/ref%20name", "http://example.test:80/ref",
                "https://example.test.:443/ref", "https://例え.test/資料",
                "https://192.0.2.1/ref", "https://[2001:db8::1]/ref"]
        result = self.article(urls + ["https://example.test/ref?grant=%20",
                                      "https://example.test/ref#fragment"])
        self.assertEqual(result["internal_urls"], urls)
        self.assertEqual(result["withheld_internal_urls"], 2)


if __name__ == "__main__":
    unittest.main()
