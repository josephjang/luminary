"""Contract tests for the retro procedure's text."""

import datetime
from pathlib import Path
import tempfile
import unittest

from skills.retro import scan

REPO_ROOT = Path(__file__).resolve().parent.parent


def _between(text: str, start: str, end: str) -> str:
    """Return the text after the first `start` and before the next `end`."""
    return text.split(start, 1)[1].split(end, 1)[0]


class RetroProcedureContractsTest(unittest.TestCase):
    """Verify the rules of skills/retro/SKILL.md that no script enforces."""

    def setUp(self) -> None:
        self.proc = (REPO_ROOT / "skills" / "retro" / "SKILL.md").read_text(encoding="utf-8")
        self.vocabulary = _between(self.proc, "## Vocabulary", "## Preconditions")
        self.fallback = _between(self.proc, "### Fallback without shell", "## 2. Synthesize and Filter")
        self.synthesize =_between(self.proc, "## 2. Synthesize and Filter", "## 3. Present and Decide")
        self.close = _between(self.proc, "## 4. Close Learning Records", "## 5. Record and Ledger")
        self.later = _between(self.proc, "## Later answers", "## Invariants")
        self.invariants = self.proc.split("## Invariants", 1)[1]

    def test_shipped_mechanism_closes_only_with_its_adoption_entry(self) -> None:
        continuity = _between(self.synthesize, "1. **Continuity items", "2. **Decisions")
        self.assertIn("only together with its adoption entry in `<area>/decisions.md`", continuity)
        self.assertIn("draft the missing entry", continuity)

        adopted = _between(self.close, "  - `adopted`:", "\n- **`<area>/principles.md`**")
        self.assertIn("a mechanism that has shipped without its entry", adopted)
        self.assertIn("only then close its ledger row as `adopted`", adopted)
        self.assertIn("without approval the row stays `queued-mechanism`", adopted)
        # The ban still covers what is not implemented
        self.assertIn("Do **not** append a `decisions.md` adoption entry for approved but unimplemented", adopted)
        self.assertIn("not closed as `adopted` while its entry is missing", self.invariants)

    def test_fallback_applies_the_newest_row_of_every_retro_ledger(self) -> None:
        self.assertIn("search every non-blocked/non-cancelled `skill: retro` run record", self.fallback)
        self.assertIn("keep the newest row per `item_id`, by `made`", self.fallback)

        apply_rows = _between(self.fallback, "2. Apply those rows", "\n3. ")
        self.assertIn("before any batch limit counts it", apply_rows)
        self.assertIn("Skip an item whose row is closed", apply_rows)
        self.assertIn("Skip a `kept` or `applied` feedback note unless", apply_rows)
        self.assertIn("a `kept` note returns with 2 or more, and an `applied` one stays closed", apply_rows)
        self.assertIn("also when no later step collects it", apply_rows)
        self.assertIn("still `status: prose` although its row says", apply_rows)

    def test_fallback_collects_every_input_the_later_stages_use(self) -> None:
        # Stage 2 checks event_due entries
        self.assertIn("whose due text names an event and no date that has passed", self.fallback)
        # Stage 2 reviews the older catch-up batch, and Stage 5 records its watermark
        self.assertIn("read up to `older_runs` runs dated before `cutoff`", self.fallback)
        self.assertIn("Set `older_down_to` to the oldest run read, or to `exhausted`", self.fallback)
        # Stage 5 writes the health line
        self.assertIn("When the policy's `## Health digest` is `on`, count over the recent runs", self.fallback)
        self.assertIn("naming every part of these steps that could not be done", self.fallback)

    def test_policy_rule_is_written_only_where_the_target_skill_reads_it(self) -> None:
        feedback = _between(self.synthesize, "3. **Feedback", "4. **Candidates")
        self.assertIn("read `skills/<skill>/SKILL.md` and that skill's policy template", feedback)
        self.assertIn("When no section it reads can hold the rule, propose another disposition", feedback)

        policies = _between(self.close, "- **`<area>/policies/<skill>.md`**", "\n- **")
        self.assertIn("which the target skill's procedure reads, with a value that procedure accepts", policies)
        self.assertIn("only after that write", policies)

    def test_retro_ledger_state_is_a_named_exception_to_the_one_note_rule(self) -> None:
        agents = (REPO_ROOT / "AGENTS.md").read_text(encoding="utf-8")
        ledger = _between(agents, "- The ledger, in the run records the skill leaves:", "\n")
        self.assertRegex(ledger, "is kept in one note of the user instead.*`retro` is the exception")
        self.assertIn("in its own append-only run records, where the newest row per item counts", ledger)
        # The procedure follows the exception, not the rule
        self.assertIn("continuity lives solely in append-only `skill: retro` run records", self.invariants)

    def test_later_answer_is_edited_in_place_only_when_no_newer_row_overrides_it(self) -> None:
        in_place = _between(self.later, "   - **In place**", "\n   - **")
        self.assertIn("only when this session created that retro run record and no newer one has a row", in_place)
        self.assertIn("Immediately before the edit, search", in_place)
        self.assertIn("with a later `made` for each answered `item_id`", in_place)

        new_record = self.later.split("   - **In a new record**", 1)[1]
        self.assertIn("in a later session or when a newer retro has such a row", new_record)
        self.assertIn("with `scanner carry-forward`", new_record)
        self.assertIn("and no newer retro has a row for an answered item", self.invariants)

    def test_runs_of_the_last_days_stay_open_as_in_the_scanner(self) -> None:
        days = f"{scan.LATE_RUN_DAYS} days"
        watermark = _between(self.vocabulary, "  - `recent_up_to`", "\n")
        self.assertIn(f"dated more than {days} before the as-of date", watermark)
        self.assertIn("A record that arrives later than that, with a key before `recent_up_to`, is not picked up", watermark)
        self.assertIn("The watermark never moves back", watermark)
        self.assertIn(f"Runs of the last {days}", self.invariants)
        # The rule it replaced
        self.assertNotIn("date < as-of", self.proc)

    def test_watermarks_are_copied_from_the_scanner(self) -> None:
        cap = self.synthesize.split("5. **Apply `agenda_soft_cap` atomically**", 1)[1]
        self.assertIn("from the scanner; never compute them", cap)
        self.assertIn("the soft cap ended the list earlier: the `watermark_if_last` of the last run inspected", cap)
        with tempfile.TemporaryDirectory() as td:
            result = scan.scan_area(Path(td), datetime.date(2027, 1, 2))
        for name in ("recent_up_to", "older_down_to"):
            for state in ("suggested", "previous"):
                self.assertIn(f"`watermarks.{state}_{name}`", cap)
                self.assertIn(f"{state}_{name}", result["watermarks"])

    def test_absorbed_rule_can_resurface_when_it_is_broken_again(self) -> None:
        outcomes = _between(self.vocabulary, "  - For `feedback`:", "\n")
        self.assertIn("resurfaces when `violations` grows after that), `queued-check`", outcomes)
        # The scanner compares with the count in the ledger row
        record = _between(self.proc, "## 5. Record and Ledger", "## Later answers")
        self.assertIn("For `kept` and `applied`, include `violations=<n>`", record)

        statuses = _between(self.close, "- **`<area>/feedback/<id>.md`**", "- **Repository boundary**")
        reopened = _between(statuses, "  - For a note that is `applied` and was broken again:", "\n")
        self.assertIn("on `queued-check`, or on `kept` when the user reopens the rule, set `status: prose`", reopened)

    def test_approved_repository_edit_stays_open_until_it_ships(self) -> None:
        outcomes = _between(self.vocabulary, "  - For `feedback`:", "\n")
        self.assertIn("either a deterministic check or an edit to `AGENTS.md` or a skill procedure", outcomes)
        self.assertIn("for `AGENTS.md` or a procedure, only after the edit has shipped", outcomes)

        # An elapsed reminder can close once the work is there
        continuity = _between(self.synthesize, "1. **Continuity items", "2. **Decisions")
        self.assertIn("For an elapsed `queued-check`, check whether the work its `note` names has shipped", continuity)
        self.assertIn("`applied` when the rule stands in `AGENTS.md` or the skill procedure", continuity)

        proposals = _between(self.synthesize, "3. **Feedback", "4. **Candidates")
        self.assertIn("or the edit to `AGENTS.md` or a skill procedure to make", proposals)

        statuses = _between(self.close, "- **`<area>/feedback/<id>.md`**", "- **Repository boundary**")
        self.assertIn("`applied`: only once the rule stands at its destination", statuses)
        queued = _between(statuses, "  - `queued-check`:", "\n")
        self.assertIn("an approved edit to `AGENTS.md` or a skill procedure, that has not shipped", queued)
        self.assertIn("keep `status: prose`", queued)

    def test_scanner_command_single_quotes_vault_paths(self) -> None:
        adapter = (REPO_ROOT / ".claude" / "skills" / "retro" / "SKILL.md").read_text(encoding="utf-8")
        for doc in (self.proc, adapter):
            self.assertIn("--area '<area-abs-path>'", doc)
            self.assertIn("--policy '<area-abs-path>/policies/retro.md'", doc)
            self.assertNotIn('"<area-abs-path>"', doc)
            self.assertNotIn('"<area-abs-path>/policies/retro.md"', doc)
        self.assertIn("Never put a path in double quotes or leave it bare", adapter)
        self.assertIn(r"'\''", adapter)

    def test_stage2_sets_final_kind_for_unstructured_candidates(self) -> None:
        cands = _between(self.synthesize, "4. **Candidates", "5. **Apply `agenda_soft_cap`")
        self.assertIn("structured: false", cands)
        self.assertIn("set `candidate-principle` or `candidate-mechanism` from the bullet's actual text", cands)

    def test_re_review_fixes_parenthesized_recall_miss_and_check_outcome(self) -> None:
        from skills.retro import scan

        markers = scan.PolicyConfig().normalized_empty_markers() | {"none", "no", "false"}
        self.assertFalse(scan._has_positive_recall_miss("- recall miss: (empty)", markers))
        self.assertTrue(scan._has_positive_recall_miss("- recall miss (in context note)", markers))
        outcomes = _between(self.vocabulary, "  - For `feedback`:", "\n")
        self.assertIn("`check`", outcomes)
        continuity = _between(self.synthesize, "1. **Continuity items", "2. **Decisions")
        self.assertIn("`run_key`", continuity)
        self.assertNotIn("`last_run`", continuity)


if __name__ == "__main__":
    unittest.main()
