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


if __name__ == "__main__":
    unittest.main()
