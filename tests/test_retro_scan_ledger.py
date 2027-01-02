"""The retro scanner: what earlier retro ledgers and run records put in the next scan. No network."""

import datetime
from pathlib import Path
import tempfile
import unittest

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

    def feedback(self, day: str, slug: str, *, violations: int = 0) -> None:
        paths = ", ".join(f"runs/2026/v{n}.md" for n in range(violations))
        self.write(
            f"feedback/{day}-{slug}.md",
            f"---\nid: {day}-{slug}\ndate: {day}\nstatus: prose\ncheck: none\nviolations: [{paths}]\n---\n",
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

    def test_a_prefixed_candidate_is_kept_whatever_its_text_says(self) -> None:
        found = self.candidates("- candidate mechanism: flag every note that is not a candidate\n")
        self.assertEqual(ids(found), ["cand:2027-01-01-mail#1"])
        self.assertTrue(found[0]["structured"])

    def test_policy_terms_do_not_renumber_candidates(self) -> None:
        learned = "- A rule idea for senders.\n- candidate mechanism: cache the listing\n"
        self.assertEqual(ids(self.candidates(learned)), ["cand:2027-01-01-mail#2"])
        # The user adopts it, then adds a term that also matches the bullet before it.
        self.retro("2027-01-01", "cand:2027-01-01-mail#2 | candidate-mechanism | Cache | adopted | done")
        policy = "## Legacy candidate terms\n- candidate terms: rule idea\n"
        self.assertEqual(ids(self.candidates(learned, policy=policy)), ["cand:2027-01-01-mail#1"])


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
        ledger = scan.load_retro_history(self.area / "runs", AS_OF, scan.PolicyConfig(), [])["latest_ledger"]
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


if __name__ == "__main__":
    unittest.main()
