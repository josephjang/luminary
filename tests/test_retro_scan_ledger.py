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


if __name__ == "__main__":
    unittest.main()
