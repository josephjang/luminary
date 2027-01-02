"""The retro scanner: what earlier retro ledgers and run records put in the next scan. No network."""

import datetime
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

from skills.retro import scan

AS_OF = datetime.date(2027, 1, 2)


class LedgerCase(unittest.TestCase):
    def setUp(self) -> None:
        td = tempfile.TemporaryDirectory()
        self.addCleanup(td.cleanup)
        self.area = Path(td.name)

    def write(self, name: str, text: str) -> None:
        path = self.area / name
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(text, encoding="utf-8")

    def feedback(self, day: str, slug: str, *, violations: int = 0, status: str = "prose") -> None:
        paths = ", ".join(f"runs/2026/v{n}.md" for n in range(violations))
        self.write(
            f"feedback/{day}-{slug}.md",
            f"---\nid: {day}-{slug}\ndate: {day}\nstatus: {status}\ncheck: none\nviolations: [{paths}]\n---\n",
        )

    def retro(self, as_of: str, *rows: str, scanner: str = "script", positions: str = "") -> None:
        """Write a retro record; each row is 'item_id | kind | title | outcome | note'."""
        positions = positions or "cutoff 2026-12-08 | recent_up_to none | older_down_to none"
        ledger = "".join(f"| {row} |\n" for row in rows)
        self.write(
            f"runs/{as_of[:4]}/{as_of}-retro-{scanner}.md",
            f"---\ndate: {as_of}\nskill: retro\noutcome: done\n---\n## Result\n"
            f"- retro: as-of {as_of} | made {as_of} 10:00 | {positions} | remaining 0/0/0 | scanner {scanner}\n\n"
            f"| item_id | kind | title | outcome | note |\n| --- | --- | --- | --- | --- |\n{ledger}",
        )

    def scan(self, as_of: datetime.date = AS_OF, *, include_deferred: bool = False) -> dict:
        return scan.scan_area(self.area, as_of, include_deferred=include_deferred)


def ids(items: list[dict]) -> list[str]:
    return [item["item_id"] for item in items]


class TestCarryForwardRecords(LedgerCase):
    def test_feedback_since_the_last_scan_stays_recent(self) -> None:
        self.feedback("2026-10-01", "old")
        self.feedback("2026-12-20", "new")
        self.retro("2026-12-15", "cand:2026-12-01-x#1 | candidate-mechanism | X | defer | later")
        self.retro(
            "2026-12-28",
            "cand:2026-12-01-x#1 | candidate-mechanism | X | adopted | done",
            scanner="carry-forward",
            positions="cutoff 2026-12-08 | recent_up_to 2026/2026-12-14-z.md | older_down_to exhausted",
        )
        result = self.scan()
        self.assertEqual(ids(result["feedback"]["recent_prose"]), ["fb:2026-12-20-new"])
        self.assertEqual(ids(result["feedback"]["older_prose_batch"]), ["fb:2026-10-01-old"])
        watermarks = result["watermarks"]
        self.assertEqual(watermarks["last_retro_as_of"], "2026-12-15")
        self.assertEqual(watermarks["last_retro_run_key"], "2026/2026-12-15-retro-script.md")
        # Its rows and its positions still count.
        self.assertEqual(result["continuity_items"], [])
        self.assertEqual(watermarks["previous_recent_up_to"], "2026/2026-12-14-z.md")
        self.assertEqual(watermarks["previous_older_down_to"], "exhausted")

    def test_only_carry_forward_records_mean_no_earlier_review(self) -> None:
        self.feedback("2026-12-07", "before-cutoff")
        self.feedback("2026-12-20", "after-cutoff")
        self.retro("2026-12-28", scanner="carry-forward")
        result = self.scan()
        self.assertIsNone(result["watermarks"]["last_retro_as_of"])
        self.assertIsNone(result["watermarks"]["last_retro_run_key"])
        self.assertEqual(result["watermarks"]["cutoff"], "2026-12-08")
        self.assertEqual(ids(result["feedback"]["recent_prose"]), ["fb:2026-12-20-after-cutoff"])
        self.assertEqual(ids(result["feedback"]["older_prose_batch"]), ["fb:2026-12-07-before-cutoff"])

    def test_a_fallback_review_counts_as_the_last_retro(self) -> None:
        self.feedback("2026-12-20", "reviewed")
        self.retro("2026-12-15")
        self.retro("2026-12-28", scanner="fallback")
        result = self.scan()
        self.assertEqual(result["watermarks"]["last_retro_as_of"], "2026-12-28")
        self.assertEqual(ids(result["feedback"]["recent_prose"]), [])

    def test_a_note_of_the_day_of_the_last_retro_is_recent_until_it_has_a_row(self) -> None:
        for slug in ("settled", "misread", "new"):
            self.feedback("2026-12-15", slug)
        self.feedback("2026-12-14", "day-before")
        self.retro(
            "2026-12-15",
            "fb:2026-12-15-settled | feedback | S | kept | violations=0",
            "fb:2026-12-15-misread | feedback | M | postponed | later",
        )
        feedback = self.scan()["feedback"]
        self.assertEqual(ids(feedback["recent_prose"]), ["fb:2026-12-15-new"])
        self.assertEqual(ids(feedback["older_prose_batch"]), ["fb:2026-12-14-day-before", "fb:2026-12-15-misread"])


class TestRetroHistory(LedgerCase):
    def history(self) -> scan.RetroHistory:
        records = scan._load_runs(self.area / "runs", [])
        return scan.load_retro_history(records, AS_OF, scan.PolicyConfig(), [])

    def test_before_the_first_retro(self) -> None:
        self.assertEqual(
            self.history(),
            scan.RetroHistory(
                retro_runs_count=0,
                last_retro_as_of=None,
                last_retro_run_key=None,
                cutoff="2026-12-26",
                recent_up_to=None,
                older_down_to=None,
                latest_ledger={},
            ),
        )

    def test_positions_are_a_run_key_none_or_exhausted(self) -> None:
        for recent, older, expected in (
            ("none", "none", (None, None)),
            ("-", "-", (None, None)),
            ("2026/2026-12-14-z.md", "2026/2026-11-01-a.md", ("2026/2026-12-14-z.md", "2026/2026-11-01-a.md")),
            ("none", "Exhausted", (None, "exhausted")),
        ):
            with self.subTest(recent=recent, older=older):
                self.retro(
                    "2026-12-15", positions=f"cutoff 2026-12-08 | recent_up_to {recent} | older_down_to {older}"
                )
                history = self.history()
                self.assertEqual((history.recent_up_to, history.older_down_to), expected)
                self.assertEqual(history.cutoff, "2026-12-08")


class TestRunRecordLoading(LedgerCase):
    def test_a_malformed_record_is_reported_once_and_still_scanned(self) -> None:
        self.write("runs/2027/2027-01-01-work.md", "---\ndate: 2027-01-01\nnot yaml\n---\n## Learned\n- candidate: x\n")
        self.write("runs/2026/2026-12-15-retro.md", "---\ndate: 2026-12-15\nskill: retro\nnot yaml\n---\n")
        result = self.scan()
        self.assertEqual(
            result["warnings"],
            [
                "Unparsed frontmatter line in 2026/2026-12-15-retro.md: not yaml",
                "Unparsed frontmatter line in 2027/2027-01-01-work.md: not yaml",
            ],
        )
        self.assertEqual(result["watermarks"]["retro_runs_count"], 1)
        self.assertEqual(result["runs"]["recent_runs_scanned"], 1)

    def test_an_unreadable_record_is_reported_once_and_left_out(self) -> None:
        # A folder with the name of a record cannot be read as a file on any platform.
        (self.area / "runs/2027/2027-01-01-folder.md").mkdir(parents=True)
        self.write("runs/2027/2027-01-01-work.md", "---\ndate: 2027-01-01\n---\n")
        result = self.scan()
        (warning,) = result["warnings"]
        self.assertIn("Could not read run record 2027/2027-01-01-folder.md: ", warning)
        self.assertEqual(result["runs"]["recent_runs_scanned"], 1)

    def test_records_come_in_path_order_with_their_keys(self) -> None:
        for name in ("2027/b.md", "2026/c.md", "a.md", "2027/skipped.txt"):
            self.write(f"runs/{name}", "---\nskill: email\n---\nbody\n")
        records = scan._load_runs(self.area / "runs", [])
        self.assertEqual([record.run_key for record in records], ["2026/c.md", "2027/b.md", "a.md"])
        self.assertEqual((records[0].frontmatter, records[0].body), ({"skill": "email"}, "body\n"))
        self.assertEqual(scan._load_runs(self.area / "missing", []), [])


class TestCandidatesInOneRecord(LedgerCase):
    def candidates(self, learned: str, *, policy: str = "") -> list[dict]:
        self.write("policies/retro.md", policy)
        self.write("runs/2027/2027-01-01-mail.md", f"---\ndate: 2027-01-01\n---\n## Learned\n{learned}")
        runs = self.scan()["runs"]
        return [c for run in runs["recent_runs_with_candidates"] for c in run["candidates"]] + runs["project_candidates"]

    def test_prefixed_and_unprefixed_candidates_are_both_returned(self) -> None:
        found = self.candidates(
            "- The sender was archived again: a candidate policy row.\n"
            "- The listing was slow.\n"
            "- candidate mechanism: cache the listing\n"
            "- This is not a candidate.\n"
            "- candidate principle: [project: alpha] ask first\n"
        )
        self.assertEqual(
            [(c["item_id"], c["kind"], c["project"], c["text"], c["structured"]) for c in found],
            [
                (
                    "cand:2027-01-01-mail#1",
                    "candidate-mechanism",
                    None,
                    "The sender was archived again: a candidate policy row.",
                    False,
                ),
                ("cand:2027-01-01-mail#3", "candidate-mechanism", None, "cache the listing", True),
                ("cand:2027-01-01-mail#5", "candidate-principle", "alpha", "ask first", True),
            ],
        )

    def test_a_negation_phrase_does_not_hide_a_prefixed_candidate(self) -> None:
        found = self.candidates("- candidate mechanism: flag every note that is not a candidate\n")
        self.assertEqual(ids(found), ["cand:2027-01-01-mail#1"])
        self.assertTrue(found[0]["structured"])

    def test_a_prefixed_bullet_with_an_empty_marker_is_no_candidate(self) -> None:
        for kind in ("principle", "mechanism"):
            for text in ("none", "None.", "(empty)", "-", "[project: alpha] none"):
                with self.subTest(kind=kind, text=text):
                    found = self.candidates(
                        f"- candidate {kind}: {text}\n- The sender was archived again: a candidate policy row.\n"
                    )
                    # The skipped bullet still counts in the numbering.
                    self.assertEqual(
                        [(c["item_id"], c["structured"]) for c in found], [("cand:2027-01-01-mail#2", False)]
                    )

    def test_a_marker_of_the_policy_makes_a_prefixed_bullet_empty(self) -> None:
        learned = "- candidate principle: n/a\n"
        self.assertEqual(ids(self.candidates(learned)), ["cand:2027-01-01-mail#1"])
        self.assertEqual(self.candidates(learned, policy="## Decision fields\n- empty markers: n/a\n"), [])

    def test_a_candidate_that_only_starts_with_a_marker_is_kept(self) -> None:
        found = self.candidates("- candidate mechanism: none of the senders is checked; check them\n")
        self.assertEqual(ids(found), ["cand:2027-01-01-mail#1"])

    def test_policy_terms_do_not_renumber_candidates(self) -> None:
        learned = "- A rule idea for senders.\n- candidate mechanism: cache the listing\n"
        self.assertEqual(ids(self.candidates(learned)), ["cand:2027-01-01-mail#2"])
        # The user adopts it, then adds a term that also matches the bullet before it.
        self.retro("2027-01-01", "cand:2027-01-01-mail#2 | candidate-mechanism | Cache | adopted | done")
        policy = "## Legacy candidate terms\n- candidate terms: rule idea\n"
        self.assertEqual(ids(self.candidates(learned, policy=policy)), ["cand:2027-01-01-mail#1"])


class TestRecentBatch(LedgerCase):
    def setUp(self) -> None:
        super().setUp()
        limit = patch.object(scan, "RECENT_CANDIDATE_LIMIT", 5)
        limit.start()
        self.addCleanup(limit.stop)

    def run_record(self, day: str, candidates: int, *, tag: str = "", date: str = "") -> str:
        """Write a run record with that many candidates and return its key."""
        learned = f"- candidate mechanism: {tag}idea\n" * candidates
        key = f"{day[:4]}/{day}-work.md"
        self.write(f"runs/{key}", f"---\ndate: {date or day}\n---\n## Result\n- done\n## Learned\n{learned}")
        return key

    def accept(self, result: dict) -> None:
        """Write a retro that inspected all that the scan returned."""
        watermarks = result["watermarks"]
        self.retro(
            "2027-01-01",
            positions=f"cutoff {watermarks['cutoff']} | recent_up_to {watermarks['suggested_recent_up_to']}"
            f" | older_down_to {watermarks['suggested_older_down_to']}",
        )

    def test_batches_of_whole_runs_cover_every_run_once(self) -> None:
        self.write("policies/retro.md", "## Batch limits\n- initial_recent_days: 8\n")
        keys = [self.run_record(f"2026-12-{day}", 2) for day in range(25, 30)]
        batches = []
        for remaining in (3, 1, 0):
            result = self.scan()
            runs = result["runs"]
            self.assertEqual(runs["remaining_recent_runs"], remaining)
            self.assertEqual(runs["recent_runs_scanned"], len(runs["recent_runs_with_candidates"]))
            self.assertEqual({len(run["candidates"]) for run in runs["recent_runs_with_candidates"]}, {2})
            batches.append([run["run_key"] for run in runs["recent_runs_with_candidates"]])
            self.assertEqual(result["watermarks"]["suggested_recent_up_to"], batches[-1][-1])
            self.accept(result)
        self.assertEqual(batches, [keys[:2], keys[2:4], keys[4:]])
        self.assertEqual(self.scan()["runs"]["recent_runs_scanned"], 0)

    def test_the_health_digest_counts_the_runs_left_over(self) -> None:
        for day in range(26, 31):
            self.run_record(f"2026-12-{day}", 2)
        digest = self.scan()["health_digest"]
        self.assertEqual((digest["recent_runs"], digest["missing_record_check"]), (5, 5))

    def test_a_run_above_the_limit_is_returned_whole_and_alone(self) -> None:
        empty = self.run_record("2026-12-26", 0)
        large = self.run_record("2026-12-27", 7)
        self.run_record("2026-12-28", 1)
        result = self.scan()
        runs = result["runs"]
        self.assertEqual([(r["run_key"], len(r["candidates"])) for r in runs["recent_runs_with_candidates"]], [(large, 7)])
        self.assertEqual((runs["recent_runs_scanned"], runs["remaining_recent_runs"]), (2, 1))
        self.assertLess(empty, result["watermarks"]["suggested_recent_up_to"])

    def test_runs_without_candidates_do_not_end_a_batch(self) -> None:
        self.run_record("2026-12-26", 5)
        last = self.run_record("2026-12-27", 0)
        result = self.scan()
        self.assertEqual(result["runs"]["remaining_recent_runs"], 0)
        self.assertEqual(result["watermarks"]["suggested_recent_up_to"], last)

    def test_project_candidates_count_only_when_they_are_listed(self) -> None:
        for day in range(26, 29):
            self.run_record(f"2026-12-{day}", 2, tag="[project: alpha] ")
        runs = self.scan()["runs"]
        self.assertEqual((len(runs["project_candidates"]), runs["remaining_recent_runs"]), (4, 1))
        self.write("policies/retro.md", "## Project candidates\n- omit\n")
        runs = self.scan()["runs"]
        self.assertEqual((len(runs["project_candidates"]), runs["remaining_recent_runs"]), (0, 0))

    def test_settled_candidates_leave_the_batch_free(self) -> None:
        self.run_record("2026-12-26", 5)
        second = self.run_record("2026-12-27", 1)
        self.assertEqual(self.scan()["runs"]["remaining_recent_runs"], 1)
        rows = (f"cand:2026-12-26-work#{n} | candidate-mechanism | I | rejected | no" for n in range(1, 6))
        self.retro("2026-12-28", *rows, positions="cutoff 2026-12-08 | recent_up_to none | older_down_to none")
        runs = self.scan()["runs"]
        self.assertEqual([run["run_key"] for run in runs["recent_runs_with_candidates"]], [second])
        self.assertEqual(runs["remaining_recent_runs"], 0)

    def test_a_date_that_differs_from_the_file_name_leaves_no_gap(self) -> None:
        self.write("policies/retro.md", "## Batch limits\n- older_runs: 1\n")
        recent = [self.run_record("2026-12-27", 3, date="2026-12-29"), self.run_record("2026-12-28", 3)]
        older = [self.run_record("2026-12-02", 1, date="2026-12-04"), self.run_record("2026-12-03", 1)]
        found = []
        for _ in range(2):
            result = self.scan()
            runs = result["runs"]
            for bucket in ("recent_runs_with_candidates", "older_runs_with_candidates"):
                found.extend(run["run_key"] for run in runs[bucket])
            self.accept(result)
        self.assertEqual(sorted(found), sorted(recent + older))

    def test_the_text_output_names_the_remaining_runs(self) -> None:
        for day in range(26, 29):
            self.run_record(f"2026-12-{day}", 2)
        self.assertIn("recent scanned 2 (2 with candidates, remaining 1)", scan._format_text(self.scan()))


class TestWatermarkPerRun(LedgerCase):
    """The watermark to record when the review stops at a run."""

    def test_recent_watermarks(self) -> None:
        a, b, c = (f"2026/2026-12-{day}-x.md" for day in (27, 28, 29))
        d, e = "2026/2026-12-30-x.md", "2027/2027-01-02-x.md"
        days = {a: "2026-12-27", b: "2026-12-28", c: "2026-12-29", d: "2026-12-30", e: "2027-01-02"}
        for keys, previous, expected in (
            ([], None, []),
            ([a, b, c], None, [a, b, c]),
            ([c, d, e], None, [c, c, c]),
            ([d, e], None, ["none", "none"]),
            ([d, e], a, [a, a]),
        ):
            with self.subTest(keys=keys, previous=previous):
                runs = [(key, days[key]) for key in keys]
                self.assertEqual(scan._recent_watermarks(runs, previous, AS_OF), expected)

    def test_a_run_dated_in_the_open_days_moves_nothing(self) -> None:
        runs = [("2026/2026-12-26-x.md", "2026-12-26"), ("2026/2026-12-27-x.md", "2026-12-30")]
        self.assertEqual(scan._recent_watermarks(runs, None, AS_OF), ["2026/2026-12-26-x.md"] * 2)

    def test_older_watermarks(self) -> None:
        for keys, remaining, expected in (
            ([], 0, []),
            ([], 3, []),
            (["c", "b"], 1, ["c", "b"]),
            (["c", "b"], 0, ["c", "exhausted"]),
            (["c"], 0, ["exhausted"]),
        ):
            with self.subTest(keys=keys, remaining=remaining):
                self.assertEqual(scan._older_watermarks(keys, remaining), expected)

    def write_runs(self, *runs: tuple[str, int]) -> None:
        for day, candidates in runs:
            learned = "- candidate mechanism: idea\n" * candidates
            self.write(f"runs/{day[:4]}/{day}-x.md", f"---\ndate: {day}\n---\n## Learned\n{learned}")

    def test_stopping_at_any_run_leaves_the_rest_for_the_next_scan(self) -> None:
        self.write("policies/retro.md", "## Batch limits\n- older_runs: 3\n")
        self.write_runs(
            ("2026-12-20", 1),
            ("2026-12-21", 1),
            ("2026-12-22", 0),
            ("2026-12-23", 1),
            ("2026-12-26", 1),
            ("2026-12-27", 0),
            ("2026-12-28", 1),
            ("2026-12-29", 1),
            ("2026-12-31", 1),
        )
        first = self.scan()
        cutoff = first["watermarks"]["cutoff"]
        for bucket, position, other in (
            ("recent_runs_with_candidates", "recent_up_to", "older_down_to exhausted"),
            ("older_runs_with_candidates", "older_down_to", "recent_up_to none"),
        ):
            listed = first["runs"][bucket]
            self.assertGreater(len(listed), 1)
            for n, last in enumerate(listed):
                with self.subTest(bucket=bucket, last=last["run_key"]):
                    self.retro(
                        "2027-01-01", positions=f"cutoff {cutoff} | {position} {last['watermark_if_last']} | {other}"
                    )
                    left = [run["run_key"] for run in self.scan()["runs"][bucket]]
                    for run in listed[n + 1 :]:
                        self.assertIn(run["run_key"], left)
                    # Inspected runs do not return, except those of the open days
                    for run in listed[: n + 1]:
                        self.assertEqual(run["run_key"] in left, run["date"] >= "2026-12-30")

    def test_the_last_listed_run_may_leave_runs_without_candidates(self) -> None:
        self.write_runs(("2026-12-22", 0), ("2026-12-23", 1), ("2026-12-27", 1), ("2026-12-28", 0))
        result = self.scan()
        runs, watermarks = result["runs"], result["watermarks"]
        self.assertEqual(
            [run["watermark_if_last"] for run in runs["recent_runs_with_candidates"]], ["2026/2026-12-27-x.md"]
        )
        self.assertEqual(watermarks["suggested_recent_up_to"], "2026/2026-12-28-x.md")
        self.assertEqual(
            [run["watermark_if_last"] for run in runs["older_runs_with_candidates"]], ["2026/2026-12-23-x.md"]
        )
        self.assertEqual(watermarks["suggested_older_down_to"], "exhausted")


class TestLateRuns(LedgerCase):
    """Records that arrive after the retro that read the runs of their day."""

    def run_record(self, day: str, slug: str, *, date: str = "") -> str:
        key = f"{day[:4]}/{day}-{slug}.md"
        self.write(f"runs/{key}", f"---\ndate: {date or day}\n---\n## Learned\n- candidate mechanism: {slug}\n")
        return key

    def accept(self, as_of: datetime.date, *rows: str) -> dict:
        """Scan, write the retro that inspected everything, and return the scan's watermarks."""
        watermarks = self.scan(as_of)["watermarks"]
        self.retro(
            as_of.isoformat(),
            *rows,
            positions=f"cutoff {watermarks['cutoff']} | recent_up_to {watermarks['suggested_recent_up_to']}"
            f" | older_down_to {watermarks['suggested_older_down_to']}",
        )
        return watermarks

    def recent(self, as_of: datetime.date) -> list[str]:
        return [run["run_key"] for run in self.scan(as_of)["runs"]["recent_runs_with_candidates"]]

    def test_a_record_for_an_earlier_day_with_an_earlier_slug_is_returned(self) -> None:
        for day in ("2026-12-30", "2027-01-01", "2027-01-02"):
            with self.subTest(day=day):
                self.run_record(day, "past")
                self.accept(AS_OF, f"cand:{day}-past#1 | candidate-mechanism | P | rejected | no")
                late = self.run_record(day, "alpha")
                self.assertIn(late, self.recent(datetime.date(2027, 1, 9)))
                self.assertNotIn(f"{day[:4]}/{day}-past.md", self.recent(datetime.date(2027, 1, 9)))

    def test_a_run_before_the_open_days_is_sealed(self) -> None:
        sealed = self.run_record("2026-12-29", "past")
        self.run_record("2026-12-30", "past")
        self.assertEqual(self.accept(AS_OF)["suggested_recent_up_to"], sealed)
        self.run_record("2026-12-29", "alpha")  # too late: the documented limit
        self.assertEqual(self.recent(datetime.date(2027, 1, 9)), ["2026/2026-12-30-past.md"])

    def test_the_watermark_does_not_move_back(self) -> None:
        # Sealed by an earlier retro, and inside the open days of this scan
        self.retro("2027-01-01", positions="cutoff 2026-12-08 | recent_up_to 2027/2027-01-01-m.md | older_down_to exhausted")
        self.run_record("2027-01-01", "zeta")
        self.assertEqual(self.scan()["watermarks"]["suggested_recent_up_to"], "2027/2027-01-01-m.md")

    def test_an_early_date_in_a_record_named_for_an_open_day_seals_nothing(self) -> None:
        self.run_record("2027-01-01", "past", date="2026-12-28")
        self.assertEqual(self.accept(AS_OF)["suggested_recent_up_to"], "none")
        late = self.run_record("2027-01-01", "alpha")
        self.assertIn(late, self.recent(datetime.date(2027, 1, 9)))


class TestLedgerTableCells(LedgerCase):
    def test_an_escaped_pipe_stays_in_its_cell(self) -> None:
        self.retro(
            "2026-12-15",
            r"cand:p#1 | candidate-mechanism | use a \| b | defer | later",
            r"cand:p#2 | candidate-mechanism | P | defer | see [[note\|alias]], revisit 2027-06-01",
            r"fb:p | feedback | P | kept | a \| b, violations=3 \|",
        )
        result = self.scan()
        self.assertEqual(
            [(i["item_id"], i["title"], i["outcome"], i["note"]) for i in result["continuity_items"]],
            [("cand:p#1", "use a | b", "defer", "later")],
        )
        self.assertEqual(result["warnings"], [])
        everything = self.scan(include_deferred=True)["continuity_items"]
        self.assertEqual(everything[1]["note"], "see [[note|alias]], revisit 2027-06-01")
        records = scan._load_runs(self.area / "runs", [])
        ledger = scan.load_retro_history(records, AS_OF, scan.PolicyConfig(), []).latest_ledger
        self.assertEqual(ledger["fb:p"]["recorded_violations"], 3)
        self.assertEqual(ledger["fb:p"]["note"], "a | b, violations=3 |")

    def test_a_misread_row_is_reported(self) -> None:
        self.retro(
            "2026-12-15",
            "cand:p#1 | candidate-mechanism | use a | b | defer | later",
            "cand:p#2 | candidate-mechanism | P | defer | see [[note|alias]]",
            "cand:p#3 | candidate-mechanism | P | postponed | later",
            "cand:p#4 | candidate-mechanism | P",
        )
        run = "2026/2026-12-15-retro-script.md"
        self.assertEqual(
            self.scan()["warnings"],
            [
                f"Ledger row cand:p#1 in {run} has 6 cells for 5 columns; a pipe inside a cell is written \\|.",
                f"Ledger row cand:p#1 in {run} has an unknown outcome: 'b'.",
                f"Ledger row cand:p#2 in {run} has 6 cells for 5 columns; a pipe inside a cell is written \\|.",
                f"Ledger row cand:p#3 in {run} has an unknown outcome: 'postponed'.",
                f"Ledger row cand:p#4 in {run} has an unknown outcome: ''.",
            ],
        )

    def test_every_documented_outcome_is_known(self) -> None:
        documented = (
            "observed extended reversed adopted applied check queued-check queued-mechanism retired kept rejected defer"
        ).split()
        self.retro("2026-12-15", *(f"cand:p#{n} | k | P | {outcome} |" for n, outcome in enumerate(documented, 1)))
        self.assertEqual(self.scan()["warnings"], [])

    def test_split_table_row(self) -> None:
        cases = {
            "| a | b |": ["a", "b"],
            "| a | b": ["a", "b"],
            "|  | b |  |": ["", "b", ""],
            r"| a \| b | c \|": ["a | b", "c |"],
            r"| \| | b |": ["|", "b"],
            "|": [],
        }
        for row, expected in cases.items():
            with self.subTest(row=row):
                self.assertEqual(scan._split_table_row(row), expected)


class TestLedgerState(LedgerCase):
    def decisions(self, *dues: str) -> None:
        """Write decisions D1, D2, ... with an empty observation, one for each due text."""
        self.write(
            "decisions.md",
            "".join(
                f"### 2026-11-{n:02} D{n}\n- Observation date: {due}\n- Observed: (empty)\n\n"
                for n, due in enumerate(dues, start=1)
            ),
        )

    def test_a_reversed_decision_is_closed(self) -> None:
        self.decisions("2026-12-01", "After the first release", "2026-12-03")
        self.retro(
            "2026-12-15",
            "dec:2026-11-01-d1 | decision | D1 | reversed | reversal appended",
            "dec:2026-11-02-d2 | decision | D2 | reversed | reversal appended",
        )
        for include_deferred in (False, True):
            with self.subTest(include_deferred=include_deferred):
                result = self.scan(include_deferred=include_deferred)
                self.assertEqual(ids(result["decisions"]["overdue_date"]), ["dec:2026-11-03-d3"])
                self.assertEqual(result["decisions"]["event_due"], [])
                self.assertEqual(result["continuity_items"], [])

    def test_each_status_that_closes_a_note_is_also_a_closing_outcome(self) -> None:
        for status in sorted(scan.CLOSED_FEEDBACK_STATUSES):
            with self.subTest(status=status):
                self.retro("2026-12-15", f"fb:2026-12-01-rule | feedback | R | {status} | done")
                self.feedback("2026-12-01", "rule")
                result = self.scan()
                self.assertEqual(ids(result["feedback"]["recent_prose"]), ["fb:2026-12-01-rule"])
                self.assertEqual(result["feedback"]["recent_prose"][0]["reconciliation_mismatch"], status)
                self.assertEqual(len(result["warnings"]), 1)
                self.assertIn("Reconciliation mismatch", result["warnings"][0])

                self.feedback("2026-12-01", "rule", status=status)
                result = self.scan()
                self.assertEqual(result["feedback"]["recent_prose"], [])
                self.assertEqual(result["warnings"], [])

    def test_an_absorbed_rule_returns_only_when_it_was_broken_since(self) -> None:
        for note, violations, returned in (
            ("policies/email.md, violations=1", 1, False),
            ("policies/email.md, violations=1", 2, True),
            ("policies/email.md, violations=0", 1, True),
            ("policies/email.md", 3, False),  # no count to compare with
        ):
            with self.subTest(note=note, violations=violations):
                self.retro("2026-12-15", f"fb:2026-12-01-rule | feedback | R | applied | {note}")
                self.feedback("2026-12-01", "rule", violations=violations, status="applied")
                result = self.scan()
                found = result["feedback"]["recent_prose"]
                self.assertEqual(ids(found), ["fb:2026-12-01-rule"] if returned else [])
                if returned:
                    self.assertEqual(found[0]["resurfaced_reason"], "new_violations")
                    self.assertEqual(found[0]["previous_violations_count"], violations - 1)
                self.assertEqual(result["feedback"]["repeated_prose"], [])
                self.assertEqual(result["continuity_items"], [])
                self.assertEqual(result["warnings"], [])

    def test_new_violations_do_not_reopen_other_closed_notes(self) -> None:
        for status, outcome in (("check", "check"), ("retired", "retired"), ("applied", "kept")):
            with self.subTest(status=status, outcome=outcome):
                self.retro("2026-12-15", f"fb:2026-12-01-rule | feedback | R | {outcome} | violations=1")
                self.feedback("2026-12-01", "rule", violations=3, status=status)
                result = self.scan()
                self.assertEqual(result["feedback"]["recent_prose"], [])
                self.assertEqual(result["warnings"], [])

    def test_a_note_absorbed_outside_a_retro_stays_closed(self) -> None:
        self.feedback("2026-12-01", "never-reviewed", violations=3, status="applied")
        self.feedback("2026-12-02", "deferred-before", violations=3, status="applied")
        self.retro("2026-12-15", "fb:2026-12-02-deferred-before | feedback | R | defer | paused")
        result = self.scan()
        for bucket in ("repeated_prose", "recent_prose", "older_prose_batch"):
            self.assertEqual(result["feedback"][bucket], [])
        self.assertEqual(result["continuity_items"], [])

    def test_an_absorbed_rule_broken_again_and_left_open_is_not_lost(self) -> None:
        self.feedback("2026-12-01", "rule", violations=2, status="applied")
        self.retro("2026-12-15", "fb:2026-12-01-rule | feedback | R | applied | violations=1")
        for outcome, note, listed in (
            ("defer", "unanswered", ["fb:2026-12-01-rule"]),
            ("defer", "revisit 2027-06-01", []),
            ("queued-check", "revisit 2027-01-01", ["fb:2026-12-01-rule"]),
            ("applied", "left as it is, violations=2", []),
        ):
            with self.subTest(outcome=outcome, note=note):
                self.retro("2026-12-20", f"fb:2026-12-01-rule | feedback | R | {outcome} | {note}")
                result = self.scan()
                self.assertEqual(ids(result["continuity_items"]), listed)
                self.assertEqual(result["feedback"]["recent_prose"], [])

    def test_an_unclear_observed_text_is_not_reported_for_a_closed_decision(self) -> None:
        self.write(
            "decisions.md", "### 2026-11-01 D1\n- Observation date: 2026-12-01\n- Observed: none yet\n"
        )
        self.assertEqual(len(self.scan()["warnings"]), 1)
        self.retro("2026-12-15", "dec:2026-11-01-d1 | decision | D1 | reversed | reversal appended")
        self.assertEqual(self.scan()["warnings"], [])

    def test_ready_deferrals_are_listed_once_and_leave_the_overdue_cap_free(self) -> None:
        self.decisions(*(f"2026-12-{n:02}" for n in range(1, 8)))
        deferred = [f"dec:2026-11-{n:02}-d{n}" for n in range(1, 6)]
        self.retro("2026-12-15", *(f"{item} | decision | D | defer | unanswered" for item in deferred))
        result = self.scan()
        self.assertEqual(ids(result["continuity_items"]), deferred)
        self.assertEqual(ids(result["decisions"]["overdue_date"]), ["dec:2026-11-06-d6", "dec:2026-11-07-d7"])
        self.assertEqual(result["decisions"]["remaining_overdue"], 0)
        self.assertEqual(result["decisions"]["deferred_overdue_count"], 0)

    def test_a_deferral_is_hidden_until_its_revisit_date(self) -> None:
        self.decisions("2026-12-01", "After the first release")
        self.retro(
            "2026-12-15",
            "dec:2026-11-01-d1 | decision | D1 | defer | revisit 2027-01-03",
            "dec:2026-11-02-d2 | decision | D2 | defer | revisit 2027-01-03",
        )
        both = ["dec:2026-11-01-d1", "dec:2026-11-02-d2"]
        for as_of, include_deferred, listed, hidden_overdue in (
            (AS_OF, False, [], 1),
            (AS_OF, True, both, 0),
            (datetime.date(2027, 1, 3), False, both, 0),
        ):
            with self.subTest(as_of=as_of, include_deferred=include_deferred):
                result = self.scan(as_of, include_deferred=include_deferred)
                self.assertEqual(ids(result["continuity_items"]), listed)
                self.assertEqual(result["decisions"]["overdue_date"], [])
                self.assertEqual(result["decisions"]["event_due"], [])
                self.assertEqual(result["decisions"]["deferred_overdue_count"], hidden_overdue)

    def test_the_file_decides_observed_and_extended_decisions(self) -> None:
        self.decisions("2026-12-01", "2026-12-02")
        self.retro(
            "2026-12-15",
            "dec:2026-11-01-d1 | decision | D1 | observed | works",
            "dec:2026-11-02-d2 | decision | D2 | extended | new date",
        )
        self.assertEqual(
            ids(self.scan()["decisions"]["overdue_date"]), ["dec:2026-11-01-d1", "dec:2026-11-02-d2"]
        )

    def test_queued_items_wait_for_their_revisit_date_or_the_policy_days(self) -> None:
        self.feedback("2026-12-01", "check")
        self.write(
            "runs/2026/2026-12-20-work.md",
            "---\ndate: 2026-12-20\n---\n## Learned\n"
            "- candidate mechanism: one\n- candidate mechanism: two\n- candidate mechanism: three\n",
        )
        self.retro(
            "2026-12-21",
            "fb:2026-12-01-check | feedback | F | queued-check | build it, revisit 2027-01-02",
            "cand:2026-12-20-work#1 | candidate-mechanism | One | queued-mechanism | build it",
            "cand:2026-12-20-work#2 | candidate-mechanism | Two | queued-mechanism | revisit 2027-02-01",
            "cand:2026-12-20-work#3 | candidate-mechanism | Three | rejected | no need",
        )
        early = ["fb:2026-12-01-check"]  # 12 days old, but its own date has come
        later = ["cand:2026-12-20-work#1", "fb:2026-12-01-check"]
        everything = ["cand:2026-12-20-work#1", "cand:2026-12-20-work#2", "fb:2026-12-01-check"]
        for as_of, include_deferred, listed in (
            (datetime.date(2027, 1, 1), False, []),
            (AS_OF, False, early),
            (datetime.date(2027, 1, 4), False, later),
            (datetime.date(2027, 2, 1), False, everything),
            (datetime.date(2027, 1, 1), True, everything),
        ):
            with self.subTest(as_of=as_of, include_deferred=include_deferred):
                result = self.scan(as_of, include_deferred=include_deferred)
                self.assertEqual(ids(result["continuity_items"]), listed)
                self.assertEqual(result["runs"]["recent_runs_with_candidates"], [])
                for bucket in ("repeated_prose", "recent_prose", "older_prose_batch"):
                    self.assertEqual(result["feedback"][bucket], [])


class TestContinuitySources(LedgerCase):
    """A deferred or queued item follows what has become of its entry or note since."""

    RUN = "2026/2026-12-15-retro-script.md"

    def decision(self, title: str, due: str) -> None:
        self.write("decisions.md", f"### 2026-11-01 {title}\n- Observation date: {due}\n- Observed: (empty)\n")

    def missing(self, item_id: str, outcome: str = "defer") -> str:
        return f"Item {item_id} has outcome '{outcome}' in {self.RUN}, but its entry was deleted or renamed; it is left out."

    def test_a_renamed_decision_is_left_out_with_a_warning(self) -> None:
        self.decision("New title", "2026-12-01")
        self.retro("2026-12-15", "dec:2026-11-01-old-title | decision | Old title | defer | paused")
        result = self.scan()
        self.assertEqual(result["continuity_items"], [])
        self.assertEqual(result["warnings"], [self.missing("dec:2026-11-01-old-title")])
        self.assertEqual(ids(result["decisions"]["overdue_date"]), ["dec:2026-11-01-new-title"])

    def test_a_deleted_note_is_left_out_with_a_warning(self) -> None:
        rows = ("fb:gone | feedback | G | defer | paused", "fb:lost | feedback | L | queued-check | revisit 2027-01-01")
        self.retro("2026-12-15", *rows, "fb:2026-12-01-here | feedback | H | defer | paused")
        self.feedback("2026-12-01", "here")
        result = self.scan()
        self.assertEqual(ids(result["continuity_items"]), ["fb:2026-12-01-here"])
        self.assertEqual(result["warnings"], [self.missing("fb:gone"), self.missing("fb:lost", "queued-check")])

    def test_a_missing_file_or_folder_holds_no_items(self) -> None:
        self.retro("2026-12-15", "dec:undated-x | decision | X | defer | paused", "fb:gone | feedback | G | defer | paused")
        result = self.scan()
        self.assertEqual(result["continuity_items"], [])
        self.assertEqual(result["warnings"], [self.missing("dec:undated-x"), self.missing("fb:gone")])

    def test_no_warning_before_the_item_is_due_or_after_it_is_settled(self) -> None:
        self.retro(
            "2026-12-15",
            "dec:undated-x | decision | X | defer | revisit 2027-06-01",
            "fb:gone | feedback | G | retired | deleted",
        )
        self.assertEqual(self.scan()["warnings"], [])

    def test_candidates_need_no_run_in_sight(self) -> None:
        self.retro("2026-12-15", "cand:2025-01-01-gone#1 | candidate-mechanism | C | defer | paused")
        result = self.scan()
        self.assertEqual(ids(result["continuity_items"]), ["cand:2025-01-01-gone#1"])
        self.assertEqual(result["warnings"], [])

    def test_an_unreadable_source_hides_nothing(self) -> None:
        self.decision("Title", "2026-12-01")
        self.feedback("2026-12-01", "here")
        rows = {
            "dec:2026-11-01-old": "dec:2026-11-01-old | decision | Old | defer | paused",
            "fb:gone": "fb:gone | feedback | G | defer | paused",
        }
        self.retro("2026-12-15", *rows.values())
        read_text, iterdir = Path.read_text, Path.iterdir

        for blocked, listed in (
            ("decisions.md", "dec:2026-11-01-old"),
            ("2026-12-01-here.md", "fb:gone"),
            ("feedback", "fb:gone"),
        ):

            def refuse(path: Path, real, *args, **kwargs):
                if path.name == blocked:
                    raise PermissionError("denied")
                return real(path, *args, **kwargs)

            with (
                self.subTest(blocked=blocked),
                patch.object(Path, "read_text", lambda path, *a, **k: refuse(path, read_text, *a, **k)),
                patch.object(Path, "iterdir", lambda path: refuse(path, iterdir)),
            ):
                result = self.scan()
                self.assertEqual(ids(result["continuity_items"]), [listed])
                (other,) = rows.keys() - {listed}
                self.assertEqual(len(result["warnings"]), 2)
                self.assertIn("denied", result["warnings"][0])
                self.assertEqual(result["warnings"][1], self.missing(other))

    def test_a_deferred_decision_shows_its_current_deadline(self) -> None:
        self.retro("2026-12-15", "dec:2026-11-01-d | decision | D | defer | paused")
        for due, effective in (
            ("2027-06-01 (extended from 2026-12-01)", "2027-06-01"),
            ("2026-12-01", "2026-12-01"),
            ("after the release", None),
            ("none", None),
        ):
            with self.subTest(due=due):
                self.decision("D", due)
                result = self.scan()
                (item,) = result["continuity_items"]
                self.assertEqual(
                    (item["item_id"], item["continuity_reason"], item["due_text"], item["effective_due_date"]),
                    ("dec:2026-11-01-d", "defer_ready", due, effective),
                )
                self.assertEqual(result["warnings"], [])


if __name__ == "__main__":
    unittest.main()
