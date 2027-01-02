"""The retro scanner run as a script: the encoding of what it prints. No network."""

import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

SCAN = Path(__file__).resolve().parent.parent / "skills" / "retro" / "scan.py"


class TestOutputEncoding(unittest.TestCase):
    def setUp(self) -> None:
        td = tempfile.TemporaryDirectory()
        self.addCleanup(td.cleanup)
        self.area = Path(td.name)

    def run_scan(self, *options: str, area: Path | None = None) -> subprocess.CompletedProcess:
        """Run the scanner with the streams a Western Windows code page would give it."""
        return subprocess.run(
            [sys.executable, "-B", str(SCAN), "--area", str(area or self.area), "--as-of", "2027-01-02", *options],
            capture_output=True,
            env={**os.environ, "PYTHONIOENCODING": "cp1252"},
        )

    def test_json_with_text_outside_the_code_page_is_utf8(self) -> None:
        title = "2026-12-01 \u6c7a\u5b9a \ufffd"
        (self.area / "decisions.md").write_text(
            f"### {title}\n- Observation date: 2026-12-15\n- Observed: (empty)\n", encoding="utf-8"
        )
        done = self.run_scan("--json")
        self.assertEqual((done.returncode, done.stderr), (0, b""))
        result = json.loads(done.stdout.decode("utf-8"))
        self.assertEqual([d["title"] for d in result["decisions"]["overdue_date"]], [title])

    def test_plain_text_with_a_run_key_outside_the_code_page_is_utf8(self) -> None:
        (self.area / "runs").mkdir()
        (self.area / "runs" / "2026-12-28-\u6c7a\u5b9a.md").write_text("---\ndate: 2026-12-28\n---\n", encoding="utf-8")
        done = self.run_scan()
        self.assertEqual((done.returncode, done.stderr), (0, b""))
        self.assertIn("2026-12-28-\u6c7a\u5b9a.md", done.stdout.decode("utf-8"))

    def test_an_error_message_is_utf8(self) -> None:
        done = self.run_scan(area=self.area / "\u6c7a\u5b9a")
        self.assertEqual((done.returncode, done.stdout), (2, b""))
        self.assertIn("\u6c7a\u5b9a", done.stderr.decode("utf-8"))


if __name__ == "__main__":
    unittest.main()
