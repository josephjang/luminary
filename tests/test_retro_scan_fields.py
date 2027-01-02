"""The retro scanner: how it reads localized labels and comma-separated policy terms. No network."""

import datetime
from pathlib import Path
import tempfile
import unittest

from skills.retro import scan

AS_OF = datetime.date(2027, 1, 2)


class TestDecisionFieldLabels(unittest.TestCase):
    def _scan_decisions(self, due_label: str, observed_label: str, decisions: str) -> dict:
        td = tempfile.TemporaryDirectory()
        self.addCleanup(td.cleanup)
        area = Path(td.name)
        (area / "policies").mkdir()
        (area / "policies" / "retro.md").write_text(
            f"## Decision fields\n- due label: {due_label}\n- observed label: {observed_label}\n",
            encoding="utf-8",
        )
        (area / "decisions.md").write_text(decisions, encoding="utf-8")
        return scan.scan_area(area, AS_OF)["decisions"]

    def test_labels_whose_length_changes_under_casefolding(self) -> None:
        # U+00DF (sharp s) casefolds to two characters.
        dec = self._scan_decisions(
            "Abschlu\u00dfdatum:",
            "Ma\u00dfnahmeneffekt:",
            "### 2026-11-01 Open\n- Abschlu\u00dfdatum: 2026-12-01\n- Ma\u00dfnahmeneffekt: (empty)\n\n"
            "### 2026-11-02 Closed\n- Abschlu\u00dfdatum: 2026-12-02\n- Ma\u00dfnahmeneffekt: works\n\n"
            "### 2026-11-03 Other spelling\n- ABSCHLUSSDATUM: 2026-12-03\n- **Ma\u00dfnahmeneffekt**: (empty)\n",
        )
        self.assertEqual(
            [(d["item_id"], d["effective_due_date"]) for d in dec["overdue_date"]],
            [("dec:2026-11-01-open", "2026-12-01"), ("dec:2026-11-03-other-spelling", "2026-12-03")],
        )
        self.assertEqual(dec["no_due_count"], 0)

    def test_label_matches_only_whole_characters_followed_by_a_colon(self) -> None:
        self.assertEqual(scan._match_field_line("- Stra\u00dfe (note): 5", "STRASSE:"), "5")
        self.assertEqual(scan._match_field_line("- Stra\u00dfe:", "Stra\u00dfe:"), "")
        # The label ends inside the expansion of the sharp s.
        self.assertIsNone(scan._match_field_line("- Stra\u00df: 5", "Stras:"))
        self.assertIsNone(scan._match_field_line("- Stra\u00dfen: 5", "Stra\u00dfe:"))
        self.assertIsNone(scan._match_field_line("- Stra", "Stra\u00dfe:"))

    def test_full_width_colons_in_policy_and_decisions(self) -> None:
        due = "\u89b3\u5bdf\u65e5"
        observed = "\u7d50\u679c"
        decisions = (
            f"### 2026-11-01 Open\n- {due}\uff1a2026-12-01\n- {observed}\uff1a(empty)\n\n"
            f"### 2026-11-02 Closed\n- {due}: 2026-12-02\n- {observed}\uff1aworks\n\n"
            f"### 2026-11-03 Notes\n- {due}\uff08note\uff09\uff1a2026-12-03\n- {observed} (note)\uff1a\n"
        )
        for colon in (":", "\uff1a"):
            with self.subTest(policy_colon=colon):
                dec = self._scan_decisions(due + colon, observed + colon, decisions)
                self.assertEqual(
                    [(d["item_id"], d["effective_due_date"]) for d in dec["overdue_date"]],
                    [("dec:2026-11-01-open", "2026-12-01"), ("dec:2026-11-03-notes", "2026-12-03")],
                )
                self.assertEqual(dec["no_due_count"], 0)

    def test_parenthetical_note_must_close_before_the_colon(self) -> None:
        self.assertEqual(scan._match_field_line("- Due (a: b): 5: x", "Due:"), "5: x")
        for line in ("- Due (note: 5", "- Due\uff08note\uff1a5", "- Due (note) 5", "- Due 5"):
            with self.subTest(line=line):
                self.assertIsNone(scan._match_field_line(line, "Due:"))


class TestCommaSeparatedTerms(unittest.TestCase):
    def test_split_csv(self) -> None:
        cases = {
            "isn't a candidate, no candidate": ["isn't a candidate", "no candidate"],
            "pas d'effet, vide": ["pas d'effet", "vide"],
            "'tis, other": ["'tis", "other"],
            '"a, b", c': ["a, b", "c"],
            "c, 'a, b' ": ["c", "a, b"],
            "'it isn't, yet', c": ["it isn't, yet", "c"],
            '5" wide, 6" wide': ['5" wide', '6" wide'],
            "`a`, '', , b,": ["a", "b"],
            "": [],
            "'": ["'"],
        }
        for value, expected in cases.items():
            with self.subTest(value=value):
                self.assertEqual(scan._split_csv(value), expected)

    def test_apostrophes_in_policy_terms(self) -> None:
        with tempfile.TemporaryDirectory() as td:
            area = Path(td)
            (area / "policies").mkdir()
            (area / "runs").mkdir()
            (area / "policies" / "retro.md").write_text(
                "## Decision fields\n- empty markers: pas d'effet, vide\n\n"
                "## Legacy candidate terms\n- negation terms: isn't a candidate, rejected candidate\n",
                encoding="utf-8",
            )
            (area / "decisions.md").write_text(
                "### 2026-11-01 Sample\n- Observation date: 2026-12-10\n- Observed: vide\n", encoding="utf-8"
            )
            (area / "runs" / "2026-12-30-sample.md").write_text(
                "---\ndate: 2026-12-30\n---\n## Learned\n- This isn't a candidate here\n- Rejected candidate again\n",
                encoding="utf-8",
            )
            result = scan.scan_area(area, AS_OF)
        self.assertEqual([d["item_id"] for d in result["decisions"]["overdue_date"]], ["dec:2026-11-01-sample"])
        self.assertEqual(result["runs"]["recent_runs_scanned"], 1)
        self.assertEqual(result["runs"]["recent_runs_with_candidates"], [])

    def test_quoted_items_in_an_inline_frontmatter_list(self) -> None:
        warnings: list[str] = []
        fm, _ = scan.parse_frontmatter('---\nviolations: ["runs/a, b.md", runs/c.md]\n---\n', "x.md", warnings)
        self.assertEqual(fm["violations"], ["runs/a, b.md", "runs/c.md"])
        self.assertEqual(warnings, [])


if __name__ == "__main__":
    unittest.main()
