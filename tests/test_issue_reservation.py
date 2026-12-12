"""Offline checkpoint ownership and competing web issue saves."""

import json
import multiprocessing
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch

from skills.email import issue_reservation as reservation


ISSUE = "https://journal.example/edition/seven/"
ALIAS = "https://old.example/seven/"
HELPER = Path(reservation.__file__).resolve()


def competing_save(request, destination, ready, create):
    """Keep both final searches ahead of any write if exclusion is broken."""
    try:
        reservation.reserve(request)
    except reservation.Hold:
        ready.put("held")
        return
    destination = Path(destination)
    existing = list(destination.parent.glob("*.md"))
    ready.put("reuse" if existing else "create")
    if not create.wait(10):
        raise RuntimeError("save test did not release writer")
    if not existing:
        with destination.open("x", encoding="utf-8") as note:
            note.write("source: " + ISSUE + "\n")
    reservation.release(request)


@unittest.skipIf(reservation.fcntl is None, "requires shared advisory locking")
class IssueReservationTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name)
        self.runs = self.root / "runs"
        self.runs.mkdir()
        self.checkpoint = self.runs / "run.md"
        self.checkpoint.write_text("Pending web issue save\n", encoding="utf-8")
        self.request = dict(runs=str(self.runs), checkpoint=str(self.checkpoint),
                            token="a" * 32, identities=[ISSUE, ALIAS])

    def files(self):
        return sorted((self.runs / ".web-issue-reservations").glob("*.json"))

    def test_reserve_release_and_reuse_by_new_attempt(self):
        reservation.reserve(self.request)
        self.assertEqual(len(self.files()), 2)
        for path in self.files():
            self.assertEqual(json.loads(path.read_text())["checkpoint"], str(self.checkpoint))
        # Replacing checkpoint bytes must not lose ownership of its attempt.
        replacement = self.runs / "replacement.md"
        replacement.write_text("Verified save\n", encoding="utf-8")
        replacement.replace(self.checkpoint)
        reservation.release(self.request)
        self.assertEqual(self.files(), [])
        reservation.reserve(dict(self.request, token="b" * 32))
        self.assertEqual(len(self.files()), 2)

    def test_registered_alias_and_trailing_slash_exclude_other_attempt(self):
        reservation.reserve(self.request)
        for identity in (ISSUE.rstrip("/"), ALIAS, ALIAS.rstrip("/")):
            with self.subTest(identity=identity), self.assertRaises(reservation.Hold):
                reservation.reserve(dict(self.request, token="b" * 32, identities=[identity]))
        self.assertEqual(len(self.files()), 2)

    def test_different_issue_can_be_reserved(self):
        reservation.reserve(self.request)
        other = dict(self.request, token="b" * 32,
                     identities=["https://journal.example/edition/eight/"])
        reservation.reserve(other)
        reservation.release(other)
        self.assertEqual(len(self.files()), 2)

    def test_wrong_owner_cannot_release_any_alias(self):
        reservation.reserve(self.request)
        before = {path: path.read_bytes() for path in self.files()}
        with self.assertRaises(reservation.Hold):
            reservation.release(dict(self.request, token="b" * 32))
        self.assertEqual({path: path.read_bytes() for path in self.files()}, before)

    def test_malformed_ownership_is_retained(self):
        reservation.reserve(self.request)
        self.files()[0].write_text("{", encoding="utf-8")
        with self.assertRaises(ValueError):
            reservation.release(self.request)
        self.assertEqual(len(self.files()), 2)

    def test_partial_acquisition_requires_explicit_release(self):
        original = Path.open
        writes = 0

        def fail_second(path, *args, **kwargs):
            nonlocal writes
            if args and args[0] == "x":
                writes += 1
                if writes == 2:
                    raise OSError("interrupted second alias write")
            return original(path, *args, **kwargs)

        with patch.object(Path, "open", fail_second), self.assertRaises(OSError):
            reservation.reserve(self.request)
        self.assertEqual(len(self.files()), 1)
        with self.assertRaises(reservation.Hold):
            reservation.reserve(self.request)
        with self.assertRaises(reservation.Hold):
            reservation.release(self.request)
        self.assertEqual(len(self.files()), 1)
        reservation.release(self.request, recovery=True)
        self.assertEqual(self.files(), [])

    def test_missing_ownership_never_confirms_release(self):
        reservation.reserve(self.request)
        for path in self.files():
            path.unlink()
        for recovery in (False, True):
            with self.subTest(recovery=recovery), self.assertRaises(reservation.Hold):
                reservation.release(self.request, recovery=recovery)

    def test_missing_last_alias_preserves_earlier_ownership(self):
        reservation.reserve(self.request)
        root, owner = reservation.prepare(self.request)
        first, last = reservation.paths(root, owner)
        last.unlink()
        with self.assertRaises(reservation.Hold):
            reservation.release(self.request)
        self.assertTrue(first.exists())
        with self.assertRaises(reservation.Hold):
            reservation.release(dict(self.request, token="c" * 32), recovery=True)
        self.assertTrue(first.exists())

    def test_redirected_reservation_paths_hold(self):
        elsewhere = self.root / "elsewhere"
        elsewhere.mkdir()
        root, _ = reservation.prepare(self.request)
        root.symlink_to(elsewhere, target_is_directory=True)
        with self.assertRaises(reservation.Hold):
            reservation.reserve(self.request)
        self.assertEqual(list(elsewhere.iterdir()), [])
        root.unlink()
        root.mkdir()
        target = elsewhere / 'guard'
        (root / '.guard').symlink_to(target)
        with self.assertRaises(reservation.Hold):
            reservation.reserve(self.request)
        self.assertFalse(target.exists())

    def test_interrupted_process_does_not_lose_reservation(self):
        request_path = self.root / "reservation.json"
        request_path.write_text(json.dumps(self.request), encoding="utf-8")
        command = [sys.executable, "-I", "-B", str(HELPER)]
        first = subprocess.run(command + ["reserve"], cwd=self.root,
                               capture_output=True, text=True)
        self.assertEqual(first.returncode, 0, first.stderr)
        self.assertEqual(first.stdout.strip(), "reservation: reserve confirmed")
        # The owner process exited without release. Even the same token cannot acquire.
        second = subprocess.run(command + ["reserve"], cwd=self.root,
                                capture_output=True, text=True)
        self.assertNotEqual(second.returncode, 0)
        self.assertIn("issue reservation exists", second.stderr)
        released = subprocess.run(command + ["release"], cwd=self.root,
                                  capture_output=True, text=True)
        self.assertEqual(released.returncode, 0, released.stderr)
        self.assertEqual(self.files(), [])

    def test_two_saves_with_different_paths_create_one_note(self):
        notes = self.root / "notes"
        notes.mkdir()
        other_checkpoint = self.runs / "other-run.md"
        other_checkpoint.write_text("Other pending save\n", encoding="utf-8")
        other = dict(self.request, checkpoint=str(other_checkpoint), token="b" * 32,
                     identities=[ALIAS.rstrip("/")])
        context = multiprocessing.get_context("spawn")
        ready, create = context.Queue(), context.Event()
        processes = [context.Process(target=competing_save, args=(request,
                     str(notes / name), ready, create)) for request, name in
                     ((self.request, "2026-12-12-issue.md"), (other, "2026-12-13-issue.md"))]
        try:
            outcomes = []
            for process in processes:
                process.start()
                outcomes.append(ready.get(timeout=10))
            create.set()
            for process in processes:
                process.join(10)
                self.assertEqual(process.exitcode, 0)
            self.assertEqual(len(list(notes.glob("*.md"))), 1,
                             "canonical aliases must exclude different-path duplicate creation")
            self.assertCountEqual(outcomes, ["create", "held"])
            self.assertEqual(self.files(), [])
        finally:
            create.set()
            for process in processes:
                if process.is_alive():
                    process.terminate()
                    process.join()
            ready.close()
            ready.join_thread()

    def test_missing_checkpoint_empty_identity_and_bad_token_hold(self):
        for changes in ({"checkpoint": str(self.runs / "missing.md")},
                        {"identities": []}, {"identities": [7]},
                        {"token": "unknown"}, {"identities": ["not a URL"]}):
            with self.subTest(changes=changes), self.assertRaises((ValueError, OSError)):
                reservation.reserve(dict(self.request, **changes))
        self.assertEqual(self.files(), [])

    def test_unavailable_locking_holds_before_ownership(self):
        with patch.object(reservation, "fcntl", None), self.assertRaises(reservation.Hold):
            reservation.reserve(self.request)
        self.assertEqual(self.files(), [])


if __name__ == "__main__":
    unittest.main()
