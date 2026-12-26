"""Run the inline commands of the summary skill's Claude Code adapter offline."""

import json
import os
from pathlib import Path
import re
import shlex
import subprocess
import sys
import tempfile
import unittest


ROOT = Path(__file__).resolve().parents[1]
ADAPTER = ROOT / ".claude" / "skills" / "summary" / "SKILL.md"
PINNED_TEXT = "고정 댓글: café, naïve 🎬 2026-12-26"


def pinned_comment_command():
    """Return the adapter's pinned-comment command as an argument list.

    The adapter writes it as one shell command in backticks, ending with a
    redirect to `pinned.txt`. The redirect is left out here; the test takes
    the standard output itself.
    """
    text = ADAPTER.read_text(encoding="utf-8")
    spans = [span for span in re.findall(r"`([^`]*)`", text)
             if span.startswith("python3 ") and "v.info.json" in span]
    if len(spans) != 1:
        raise AssertionError(f"expected one pinned-comment command, found {len(spans)}")
    command, redirect, target = spans[0].rpartition(" > ")
    if not redirect or target != "'<directory>/pinned.txt'":
        raise AssertionError("pinned-comment command no longer writes pinned.txt")
    argv = shlex.split(command)
    if argv[0] != "python3" or argv[-1] != "<directory>/v.info.json":
        raise AssertionError(f"unexpected command shape: {argv!r}")
    return argv


def locale_encoding(env):
    """Return the locale encoding an isolated interpreter gets under env."""
    probe = subprocess.run(
        [sys.executable, "-I", "-c",
         "import locale; print(locale.getpreferredencoding(False))"],
        env=env, capture_output=True, text=True, check=True)
    return probe.stdout.strip()


def non_utf8_environment():
    """Return an environment whose locale encoding is not UTF-8, or None.

    On Windows the default environment usually has an ANSI code page such as
    cp949 or cp1252. On other systems an installed non-UTF-8 locale is tried.
    """
    # The inherited environment is an explicit copy, so that None can only
    # mean that no candidate qualified.
    candidates = [dict(os.environ)]
    if os.name == "posix":
        try:
            listed = subprocess.run(["locale", "-a"], capture_output=True,
                                    text=True, check=False).stdout.split()
        except OSError:
            listed = []
        for name in listed:
            if re.search(r"utf-?8", name, re.IGNORECASE) or name in {"C", "POSIX"}:
                continue
            candidates.append({**os.environ, "LC_ALL": name})
    for env in candidates:
        if locale_encoding(env).replace("-", "").lower() != "utf8":
            return env
    return None


class PinnedCommentCommandTests(unittest.TestCase):
    def setUp(self):
        self.directory = Path(tempfile.mkdtemp())
        self.addCleanup(self._cleanup)
        comments = [
            {"text": "pinned by someone else 🎬", "is_pinned": True,
             "author_is_uploader": False},
            {"text": PINNED_TEXT, "is_pinned": True, "author_is_uploader": True},
            {"text": "uploader reply, not pinned 🎬", "is_pinned": False,
             "author_is_uploader": True},
        ]
        info = {"id": "fixture", "title": "제목", "comments": comments}
        (self.directory / "v.info.json").write_text(
            json.dumps(info, ensure_ascii=False), encoding="utf-8")

    def _cleanup(self):
        for path in self.directory.iterdir():
            path.unlink()
        self.directory.rmdir()

    def run_command(self, env=None, info_name="v.info.json"):
        argv = pinned_comment_command()
        argv[0] = sys.executable
        argv[-1] = str(self.directory / info_name)
        pinned = self.directory / "pinned.txt"
        with pinned.open("wb") as output:
            result = subprocess.run(argv, stdout=output, stderr=subprocess.PIPE,
                                    env=env, cwd=tempfile.gettempdir())
        return result, pinned.read_bytes()

    def test_writes_the_uploaders_pinned_comment_as_utf8(self):
        result, output = self.run_command()
        self.assertEqual(result.returncode, 0, result.stderr.decode(errors="replace"))
        self.assertEqual(output.decode("utf-8").splitlines(), [PINNED_TEXT])

    def test_reads_and_writes_utf8_under_a_non_utf8_locale(self):
        env = non_utf8_environment()
        if env is None:
            self.skipTest("no non-UTF-8 locale available on this machine")
        result, output = self.run_command(env)
        self.assertEqual(result.returncode, 0, result.stderr.decode(errors="replace"))
        self.assertEqual(output.decode("utf-8").splitlines(), [PINNED_TEXT])

    def test_no_pinned_uploader_comment_gives_an_empty_file(self):
        info = {"comments": [{"text": "not pinned", "is_pinned": False,
                              "author_is_uploader": True}]}
        (self.directory / "empty.info.json").write_text(json.dumps(info),
                                                        encoding="utf-8")
        result, output = self.run_command(info_name="empty.info.json")
        self.assertEqual(result.returncode, 0, result.stderr.decode(errors="replace"))
        self.assertEqual(output, b"")

    def test_info_without_comments_gives_an_empty_file(self):
        (self.directory / "bare.info.json").write_text('{"id": "x"}', encoding="utf-8")
        result, output = self.run_command(info_name="bare.info.json")
        self.assertEqual(result.returncode, 0, result.stderr.decode(errors="replace"))
        self.assertEqual(output, b"")


if __name__ == "__main__":
    unittest.main()
