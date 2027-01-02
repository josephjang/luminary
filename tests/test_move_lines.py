"""The script that moves timeline lines between notes, on files in a temporary folder."""

import contextlib
import importlib.util
import io
import json
import os
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

SCRIPT = Path(__file__).resolve().parent.parent / "skills" / "context-prune" / "move_lines.py"
spec = importlib.util.spec_from_file_location("move_lines", SCRIPT)
move_lines = importlib.util.module_from_spec(spec)
spec.loader.exec_module(move_lines)

SOURCE = """---
tags: [home]
---
# Alpha

Text of the user.

## Timeline

- 2026-12-01 one
- 2026-12-02 two
- 2026-12-03 three
- 2026-12-04 four
"""  # the lines are 10 to 13
ARCHIVE = "# Alpha Archive\n\nSource: [[Alpha]]\n\n## Archived Timeline\n"


class MoveLinesCase(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.folder = Path(folder.name)
        waits = patch.object(move_lines, "RETRY_WAITS", (0, 0))
        waits.start()
        self.addCleanup(waits.stop)
        self.source = self.write("알파 노트.md", SOURCE)
        self.snapshot = self.write("snapshot.md", SOURCE)
        self.archive = self.write("archive.md", ARCHIVE)

    def write(self, name, text):
        path = self.folder / name
        path.write_bytes(text.encode("utf-8") if isinstance(text, str) else text)
        return path

    def text(self, path):
        return path.read_bytes().decode("utf-8")

    def plan(self, *moves, **changes):
        plan = {
            "source": str(self.source),
            "snapshot": str(self.snapshot),
            "moves": [{"to": str(to), "lines": lines, "count": count} for to, lines, count in moves],
            **changes,
        }
        return self.write("plan.json", json.dumps(plan, ensure_ascii=False))

    def run_plan(self, *moves, dry_run=False, **changes):
        out, err = io.StringIO(), io.StringIO()
        arguments = [str(self.plan(*moves, **changes)), *(["--dry-run"] if dry_run else [])]
        with contextlib.redirect_stdout(out), contextlib.redirect_stderr(err):
            code = move_lines.main(arguments)
        return code, out.getvalue(), err.getvalue()

    def assert_moved(self, *moves, **changes):
        code, out, err = self.run_plan(*moves, **changes)
        self.assertEqual((code, err), (0, ""))
        self.assertEqual(list(self.folder.glob(".move-lines-*")), [])
        return out

    def assert_stops(self, reason, *moves, **changes):
        """The run stops with this reason, and no file is different."""
        plan = self.plan(*moves, **changes)
        before = {path: path.read_bytes() for path in self.folder.iterdir() if path.is_file()}
        for dry_run in (True, False):
            code, _, err = self.run_plan(*moves, dry_run=dry_run, **changes)
            self.assertEqual(code, 1)
            self.assertIn(reason, err)
            self.assertNotIn("already written", err)
        self.assertEqual({path: path.read_bytes() for path in self.folder.iterdir() if path.is_file()}, before)
        self.assertTrue(plan.exists())


class MoveTests(MoveLinesCase):
    def test_moves_lines_to_several_files(self):
        other = self.write("other.md", "# Other\n\n## Timeline\n\n- 2026-11-30 zero\n")
        out = self.assert_moved((self.archive, "10,12", 2), (other, "11", 1))
        self.assertEqual(self.text(self.archive), ARCHIVE + "- 2026-12-01 one\n- 2026-12-03 three\n")
        self.assertEqual(self.text(other), "# Other\n\n## Timeline\n\n- 2026-11-30 zero\n- 2026-12-02 two\n")
        self.assertEqual(self.text(self.source), SOURCE.split("- ", 1)[0] + "- 2026-12-04 four\n")
        self.assertIn(f"2 lines to {self.archive} (0 already there)", out)
        self.assertIn("1 lines of the snapshot stay, and 0 added since", out)
        self.assertIn("moved 3 lines", out)

    def test_all_lines_can_move(self):
        self.assert_moved((self.archive, "10-13", 4))
        self.assertEqual(self.text(self.source), SOURCE.split("- ", 1)[0])

    def test_lines_added_at_the_end_stay(self):
        self.write(self.source.name, SOURCE + "- 2027-01-01 new\n")
        out = self.assert_moved((self.archive, "10-13", 4))
        self.assertTrue(self.text(self.source).endswith("## Timeline\n\n- 2027-01-01 new\n"))
        self.assertIn("0 lines of the snapshot stay, and 1 added since", out)

    def test_text_outside_the_section_may_change_and_is_kept(self):
        below = "\n## Notes\n\n- 2026-12-01 one\n"
        self.write(self.snapshot.name, SOURCE + below)
        edited = SOURCE.replace("## Timeline", "## Current\n\n- summary\n\n## Timeline")
        self.write(self.source.name, edited + "- 2027-01-01 new\n" + below)
        self.write(self.archive.name, ARCHIVE + "- old\n" + below)
        self.assert_moved((self.archive, "10-11", 2))
        kept = edited.replace("- 2026-12-01 one\n- 2026-12-02 two\n", "")
        self.assertEqual(self.text(self.source), kept + "- 2027-01-01 new\n" + below)
        self.assertEqual(self.text(self.archive), ARCHIVE + "- old\n- 2026-12-01 one\n- 2026-12-02 two\n" + below)

    def test_an_empty_section_before_another_one(self):
        self.write(self.archive.name, "# A\n\n## Timeline\n\n## Notes\n")
        self.assert_moved((self.archive, "10", 1))
        self.assertEqual(self.text(self.archive), "# A\n\n## Timeline\n\n- 2026-12-01 one\n\n## Notes\n")

    def test_a_heading_in_a_code_block_is_not_a_section(self):
        code = "```\n## Timeline\n```\n"
        for path, text in ((self.source, SOURCE), (self.snapshot, SOURCE)):
            self.write(path.name, text.replace("Text of the user.\n", code))
        self.assert_moved((self.archive, "12", 1))
        self.assertIn("- 2026-12-01 one\n", self.text(self.archive))

    def test_line_ends_are_kept(self):
        crlf = SOURCE.replace("\n", "\r\n").encode()
        self.write(self.source.name, crlf)
        self.write(self.snapshot.name, crlf)
        self.assert_moved((self.archive, "10", 1))
        self.assertEqual(self.text(self.archive), ARCHIVE + "- 2026-12-01 one\n")
        self.assertEqual(self.source.read_bytes(), crlf.replace(b"- 2026-12-01 one\r\n", b""))

    def test_moved_lines_get_the_line_end_of_their_file(self):
        self.write(self.archive.name, ARCHIVE.replace("\n", "\r\n"))
        self.assert_moved((self.archive, "10", 1))
        self.assertEqual(self.archive.read_bytes(), (ARCHIVE + "- 2026-12-01 one\n").replace("\n", "\r\n").encode())

    def test_files_without_a_last_line_end(self):
        for path in (self.source, self.snapshot):
            self.write(path.name, SOURCE.rstrip("\n"))
        self.write(self.archive.name, ARCHIVE + "- old")
        self.assert_moved((self.archive, "13", 1))
        self.assertEqual(self.text(self.archive), ARCHIVE + "- old\n- 2026-12-04 four\n")
        self.assertEqual(self.text(self.source), SOURCE.replace("- 2026-12-04 four\n", ""))

    def test_an_entry_moves_with_its_indented_lines(self):
        text = SOURCE.replace("two\n", "two\n  - done\n").replace("three\n", "three\n  - done\n")
        self.write(self.source.name, text)
        self.write(self.snapshot.name, text)
        # The archive has the same indented line below another entry. It does not count as arrived.
        self.write(self.archive.name, ARCHIVE + "- old\n  - done\n")
        self.assert_moved((self.archive, "11-14", 4))
        moved = "- 2026-12-02 two\n  - done\n- 2026-12-03 three\n  - done\n"
        self.assertEqual(self.text(self.archive), ARCHIVE + "- old\n  - done\n" + moved)

    def test_bytes_that_are_not_utf8_are_kept(self):
        data = SOURCE.encode().replace(b"one", b"\xff\xfe")
        self.write(self.source.name, data)
        self.write(self.snapshot.name, data)
        self.assert_moved((self.archive, "10", 1))
        self.assertTrue(self.archive.read_bytes().endswith(b"- 2026-12-01 \xff\xfe\n"))

    def test_dry_run_writes_nothing(self):
        before = self.source.read_bytes(), self.archive.read_bytes()
        code, out, _ = self.run_plan((self.archive, "10-12", 3), dry_run=True)
        self.assertEqual(code, 0)
        self.assertIn("3 lines to", out)
        self.assertIn("1 lines of the snapshot stay", out)
        self.assertEqual((self.source.read_bytes(), self.archive.read_bytes()), before)

    @unittest.skipUnless(os.name == "posix", "links and modes of POSIX")
    def test_a_link_stays_a_link_and_the_mode_is_kept(self):
        real = self.source.rename(self.folder / "real.md")
        real.chmod(0o640)
        self.source.symlink_to(real)
        self.assert_moved((self.archive, "10", 1))
        self.assertTrue(self.source.is_symlink())
        self.assertNotIn("one", self.text(real))
        self.assertEqual(real.stat().st_mode & 0o777, 0o640)

    def test_the_command_writes_utf8_whatever_the_system_encoding_is(self):
        plan = self.plan((self.write("보관.md", ARCHIVE), "10", 1))
        for arguments in ([str(plan), "--dry-run"], ["--help"]):
            result = subprocess.run(
                [sys.executable, str(SCRIPT), *arguments],
                capture_output=True,
                env={**os.environ, "PYTHONIOENCODING": "cp1252", "PYTHONUTF8": "0"},
                check=False,
            )
            self.assertEqual(result.returncode, 0, result.stderr)
            self.assertIn("보관.md" if "--dry-run" in arguments else "snapshot", result.stdout.decode("utf-8"))
        code = subprocess.run([sys.executable, str(SCRIPT)], capture_output=True, check=False).returncode
        self.assertEqual(code, 2)


class StopTests(MoveLinesCase):
    def test_files(self):
        self.assert_stops("does not exist", (self.folder / "none.md", "10", 1))
        self.assert_stops("must be absolute", ("archive.md", "10", 1))
        self.assert_stops("one file twice", (self.source, "10", 1))
        self.assert_stops("one file twice", (self.archive, "10", 1), (self.archive, "11", 1))
        self.assert_stops("one file twice", (self.archive, "10", 1), snapshot=str(self.source))

    def test_a_hard_link_to_the_source(self):
        link = self.folder / "link.md"
        os.link(self.source, link)
        self.assert_stops("one file twice", (link, "10", 1))

    def test_sections(self):
        self.write(self.archive.name, "# A\n")
        self.assert_stops("has 0 timeline sections", (self.archive, "10", 1))
        self.write(self.archive.name, ARCHIVE + "\n## Timeline\n")
        self.assert_stops("has 2 timeline sections", (self.archive, "10", 1))

    def test_line_numbers(self):
        for lines, count, reason in (
            ("10-12", 2, "names 3 lines, and 2 are approved"),
            ("10,10", 2, "in the plan twice"),
            ("6", 1, "not in the timeline section"),
            ("14", 1, "not in the timeline section"),
            ("9", 1, "is empty"),
            ("12-10", 1, "not valid"),
            ("ten", 1, "cannot read the line numbers"),
            ("", 0, "cannot read the line numbers"),
        ):
            with self.subTest(lines):
                self.assert_stops(reason, (self.archive, lines, count))
        other = self.write("other.md", ARCHIVE)
        self.assert_stops("in the plan twice", (self.archive, "10", 1), (other, "10", 1))

    def test_plan(self):
        self.assert_stops("at least one move")
        self.assert_stops("exactly the keys", (self.archive, "10", 1), extra=1)
        self.assert_stops("whole number", (self.archive, "10", True))
        bad = self.write("bad.json", b"\xff")
        with contextlib.redirect_stderr(io.StringIO()) as err:
            self.assertEqual(move_lines.main([str(bad)]), 1)
        self.assertIn("not UTF-8 JSON", err.getvalue())

    def test_changes_of_old_lines(self):
        for changed in (
            SOURCE.replace("two", "TWO"),
            SOURCE.replace("- 2026-12-02 two\n", ""),
            SOURCE.replace("- 2026-12-02 two\n", "- 2026-12-02 two\n- new\n"),
            SOURCE.replace("- 2026-12-04 four\n", ""),
        ):
            with self.subTest(changed):
                self.write(self.source.name, changed)
                self.assert_stops("no longer begins", (self.archive, "10", 1))

    def test_an_entry_that_would_be_split(self):
        text = SOURCE.replace("two\n", "two\n  - done\n")
        for path in (self.source, self.snapshot):
            self.write(path.name, text)
        self.assert_stops("would be split", (self.archive, "11", 1))
        self.assert_stops("would be split", (self.archive, "12", 1))
        other = self.write("other.md", ARCHIVE)
        self.assert_stops("would be split", (self.archive, "11", 1), (other, "12", 1))

    def test_an_indented_line_added_to_a_moved_entry(self):
        self.write(self.source.name, SOURCE + "  - more about four\n")
        self.assert_stops("would be split", (self.archive, "13", 1))

    def test_an_indented_line_without_an_entry(self):
        for path in (self.source, self.snapshot):
            self.write(path.name, SOURCE.replace("- 2026-12-01 one", "  one"))
        self.assert_stops("no entry above it", (self.archive, "10", 1))


class InterruptionTests(MoveLinesCase):
    def setUp(self):
        super().setUp()
        self.other = self.write("other.md", ARCHIVE)
        self.moves = ((self.archive, "10-11", 2), (self.other, "12", 1))

    def assert_finished(self):
        self.assertEqual(self.text(self.archive), ARCHIVE + "- 2026-12-01 one\n- 2026-12-02 two\n")
        self.assertEqual(self.text(self.other), ARCHIVE + "- 2026-12-03 three\n")
        self.assertEqual(self.text(self.source), SOURCE.split("- ", 1)[0] + "- 2026-12-04 four\n")

    def test_a_stop_before_each_write_loses_nothing_and_the_same_plan_finishes(self):
        real = move_lines.replace_file
        originals = {path: path.read_bytes() for path in (self.source, self.archive, self.other)}
        for allowed in range(3):
            with self.subTest(writes=allowed):
                for path, data in originals.items():
                    path.write_bytes(data)
                calls = []

                def stop_after(note, data):
                    if len(calls) == allowed:
                        raise move_lines.Stop("power")
                    calls.append(note.path)
                    real(note, data)

                with patch.object(move_lines, "replace_file", stop_after):
                    code, _, err = self.run_plan(*self.moves)
                self.assertEqual(code, 1)
                self.assertEqual("already written" in err, allowed > 0)
                self.assertEqual(self.source.read_bytes(), originals[self.source])
                self.assert_moved(*self.moves)
                self.assert_finished()

    def test_a_completed_plan_says_so(self):
        self.assert_moved(*self.moves)
        out = self.assert_moved(*self.moves)
        self.assertIn("already complete", out)
        self.assert_finished()
        with open(self.source, "a", encoding="utf-8", newline="") as file:
            file.write("- 2027-01-01 new\n")
        self.assertIn("already complete", self.assert_moved(*self.moves))

    def test_a_changed_source_is_not_taken_for_a_completed_plan(self):
        self.write(self.archive.name, ARCHIVE + "- 2026-12-01 one\n- 2026-12-02 two\n")
        self.write(self.source.name, SOURCE.replace("one", "ONE"))
        for lines, count in (("10-11", 2), ("10-13", 4)):
            self.assert_stops("no longer begins", (self.archive, lines, count))

    def test_a_line_left_in_the_source_is_not_a_completed_plan(self):
        self.write(self.archive.name, ARCHIVE + SOURCE.split("## Timeline\n\n")[1])
        self.write(self.source.name, SOURCE.replace("one", "ONE"))
        self.assert_stops("no longer begins", (self.archive, "10-13", 4))

    def test_lines_missing_from_both_files_are_not_a_completed_plan(self):
        self.write(self.source.name, SOURCE.replace("- 2026-12-01 one\n", ""))
        self.assert_stops("no longer begins", (self.archive, "10", 1))

    def test_identical_lines_are_not_merged(self):
        text = SOURCE.replace("two", "one").replace("12-02", "12-01")
        for path in (self.source, self.snapshot):
            self.write(path.name, text)
        self.write(self.archive.name, ARCHIVE + "- 2026-12-01 one\n")
        self.assert_moved((self.archive, "10-11", 2))
        self.assertEqual(self.text(self.archive), ARCHIVE + "- 2026-12-01 one\n" * 2)

    def test_a_line_added_to_the_source_during_the_run_stays(self):
        real = move_lines.replace_file

        def add_line(note, data):
            real(note, data)
            if note.path == str(self.other):
                with open(self.source, "a", encoding="utf-8", newline="") as file:
                    file.write("- 2027-01-01 new\n")

        with patch.object(move_lines, "replace_file", add_line):
            self.assert_moved(*self.moves)
        self.assertTrue(self.text(self.source).endswith("- 2026-12-04 four\n- 2027-01-01 new\n"))

    def test_a_change_just_before_the_replacement_stops_the_run(self):
        real = os.fsync

        def change(handle):
            real(handle)
            with open(self.archive, "a", encoding="utf-8", newline="") as file:
                file.write("- other session\n")

        with patch.object(move_lines.os, "fsync", change):
            code, _, err = self.run_plan(*self.moves)
        self.assertEqual(code, 1)
        self.assertIn("changed while the script was running", err)
        self.assertEqual(self.text(self.archive), ARCHIVE + "- other session\n")
        self.assertEqual(self.text(self.source), SOURCE)
        self.assertEqual(list(self.folder.glob(".move-lines-*")), [])

    def test_a_line_that_is_lost_again_stops_the_removal(self):
        real = move_lines.replace_file

        def lose(note, data):
            real(note, data)
            if note.path == str(self.other):
                self.write(self.archive.name, ARCHIVE)

        with patch.object(move_lines, "replace_file", lose):
            code, _, err = self.run_plan(*self.moves)
        self.assertEqual(code, 1)
        self.assertIn("2 lines did not arrive", err)
        self.assertEqual(self.text(self.source), SOURCE)

    def test_a_file_in_use_is_tried_again(self):
        real, failures = os.replace, [PermissionError(13, "in use")] * 2

        def busy(old, new):
            if failures:
                raise failures.pop()
            real(old, new)

        with patch.object(move_lines.os, "replace", busy):
            self.assert_moved(*self.moves)
        self.assert_finished()

    def test_a_source_that_stays_in_use_keeps_its_lines(self):
        real = os.replace

        def busy(old, new):
            if os.path.realpath(new) == os.path.realpath(self.source):
                raise PermissionError(13, "in use")
            real(old, new)

        with patch.object(move_lines.os, "replace", busy):
            code, _, err = self.run_plan(*self.moves)
        self.assertEqual(code, 1)
        self.assertIn("nothing was removed from the source", err)
        self.assertEqual(self.text(self.source), SOURCE)
        self.assertEqual(list(self.folder.glob(".move-lines-*")), [])
        self.assert_moved(*self.moves)
        self.assert_finished()

    @unittest.skipUnless(os.name == "nt", "only Windows refuses to replace an open file")
    def test_a_file_that_another_program_has_open(self):
        with open(self.source, "rb"):
            code, _, err = self.run_plan(*self.moves)
        self.assertEqual(code, 1)
        self.assertIn("cannot write", err)
        self.assertEqual(self.text(self.source), SOURCE)
        self.assert_moved(*self.moves)
        self.assert_finished()


if __name__ == "__main__":
    unittest.main()
