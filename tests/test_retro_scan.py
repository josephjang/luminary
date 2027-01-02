import datetime
import hashlib
import io
import json
from pathlib import Path
import re
import tempfile
import unittest
from contextlib import redirect_stderr, redirect_stdout

from skills.retro import scan

REPO_ROOT = Path(__file__).resolve().parent.parent

# A home folder on Linux, macOS or Windows (either slash).
HOME_PATH = re.compile(
    r"/home/[A-Za-z0-9._-]+|/Users/[A-Za-z0-9._-]+|(?i:[a-z]:[\\/]+users[\\/]+[a-z0-9._-]+)"
)


def _write(path: Path, content: str) -> Path:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(content, encoding="utf-8")
    return path


def _write_run(
    area: Path,
    day: str,
    slug: str,
    *,
    learned: str,
    result: str = "- Record check: ok",
    corrections: str = "- none",
) -> Path:
    """Write an ordinary run record dated day; each section body is one or more markdown lines."""
    return _write(
        area / "runs" / day[:4] / f"{day}-{slug}.md",
        f"---\ndate: {day}\noutcome: done\n---\n## Result\n{result}\n## Corrections\n{corrections}\n## Learned\n{learned}\n",
    )


def _write_retro(
    path: Path,
    as_of: str,
    rows: list[tuple[str, str, str, str, str]],
    *,
    made: str | None = None,
    cutoff: str | None = None,
    recent_up_to: str = "none",
    older_down_to: str = "none",
    remaining: str = "0/0/0",
    scanner: str = "script",
) -> Path:
    """Write a completed retro record; rows are (item_id, kind, title, outcome, note).

    Without made and cutoff, the record is made at 10:00 on as_of and is a first retro with a 7-day window.
    """
    made = made or f"{as_of} 10:00"
    cutoff = cutoff or (datetime.date.fromisoformat(as_of) - datetime.timedelta(days=7)).isoformat()
    ledger = "".join(f"| {' | '.join(row)} |\n" for row in rows)
    return _write(
        path,
        f"""---
type: run
date: {as_of}
skill: retro
outcome: done
---
## Result
- retro: as-of {as_of} | made {made} | cutoff {cutoff} | recent_up_to {recent_up_to} | older_down_to {older_down_to} | remaining {remaining} | scanner {scanner}

| item_id | kind | title | outcome | note |
| --- | --- | --- | --- | --- |
{ledger}""",
    )


class TestRetroScanner(unittest.TestCase):
    def _make_area(self) -> Path:
        td = tempfile.TemporaryDirectory()
        self.addCleanup(td.cleanup)
        area = Path(td.name) / "Area"
        (area / "runs" / "2027").mkdir(parents=True)
        (area / "feedback").mkdir(parents=True)
        (area / "policies").mkdir(parents=True)
        return area

    def test_policy_defaults_and_localized_parsing(self) -> None:
        area = self._make_area()
        policy = _write(
            area / "policies" / "retro.md",
            """---
type: policy
skill: retro
---
# retro policy

<!-- comments are ignored:
- initial_recent_days: 999
-->

## Decision fields
- entry heading: ##
- due label: Due date:
- observed label: Result:
- empty markers: (blank), n/a

## Legacy candidate terms
- candidate terms: promo candidate, rule idea
- negation terms: skip candidate, ignore idea

## Batch limits
- initial_recent_days: 10
- overdue_decisions: 3
- older_feedback: 2
- older_runs: 4
- agenda_soft_cap: 8
- queued_revisit_days: 21
- older_runs: not-an-int

## Project candidates
- omit

## Health digest
- off
""",
        )
        warnings: list[str] = []
        cfg = scan.parse_policy(policy, warnings)
        self.assertEqual(cfg.entry_heading, "## ")
        self.assertEqual(cfg.due_label, "Due date:")
        self.assertEqual(cfg.observed_label, "Result:")
        self.assertIn("(blank)", cfg.empty_markers)
        self.assertIn("n/a", cfg.empty_markers)
        self.assertIn("(empty)", cfg.empty_markers)
        self.assertIn("promo candidate", cfg.candidate_terms)
        self.assertIn("skip candidate", cfg.negation_terms)
        self.assertEqual(cfg.initial_recent_days, 10)
        self.assertEqual(cfg.overdue_decisions, 3)
        self.assertEqual(cfg.older_feedback, 2)
        self.assertEqual(cfg.older_runs, 4)
        self.assertEqual(cfg.agenda_soft_cap, 8)
        self.assertEqual(cfg.queued_revisit_days, 21)
        self.assertEqual(cfg.project_candidates, "omit")
        self.assertFalse(cfg.health_digest)
        self.assertEqual(len(warnings), 1)

    def test_decisions_classification_extended_dates_unicode_and_fences(self) -> None:
        area = self._make_area()
        _write(
            area / "policies" / "retro.md",
            """## Decision fields
- entry heading: ###
- due label: Observation date:
- observed label: Observed:
- empty markers: (empty), none, tbd
""",
        )
        _write(
            area / "decisions.md",
            """# Decisions

```markdown
### 2026-10-01 Inside fence must be ignored
- Observation date: 2026-10-02
- Observed: (empty)
```

### 2026-11-01 Closed multiline decision
- Observation date: 2026-11-15
- Observed:
  - Confirmed working across 10 runs.

### 2026-11-05 Overdue plain date
- Observation date: 2026-12-01
- Observed: (empty)

### 2026-11-06 Missing observed line counts as empty
- Observation date: 2026-12-05

### 2026-11-07 Extended future deadline does not self-poison
- Observation date: 2027-02-01 (extended from 2026-12-10; waiting for traffic)
- Observed: (empty)

### 2026-11-08 Mixed event and past date is overdue
- Observation date: 5 runs or 2026-12-20
- Observed:

### 2026-11-09 Mixed event and future date is event_due
- Observation date: 5 runs or 2027-02-15
- Observed: (empty)

### 2026-11-10 Pure event due
- Observation date: After first live release
- Observed: (empty)

### 2026-11-11 No due with parenthetical reason
- Observation date: none (naming decision)
- Observed: (empty)

### 2026-11-12 \u30c6\u30b9\u30c8\u6c7a\u5b9a A
- Observation date: 2026-12-10
- Observed: tbd

### 2026-11-12 \u30c6\u30b9\u30c8\u6c7a\u5b9a A
- Observation date: 2026-12-11
- Observed: tbd

### Undated plain title
- Observation date: 2026-12-12
- Observed: (empty)
""",
        )
        res = scan.scan_area(area, datetime.date(2027, 1, 2))
        dec = res["decisions"]
        self.assertEqual(dec["total_entries"], 11)
        self.assertEqual(dec["no_due_count"], 1)
        self.assertEqual(dec["upcoming_count"], 1)
        self.assertEqual(len(dec["event_due"]), 2)
        # Default overdue_decisions cap is 5; total overdue is 6 (1 remaining)
        self.assertEqual(len(dec["overdue_date"]), 5)
        self.assertEqual(dec["remaining_overdue"], 1)
        # Oldest effective due date first
        dates = [d["effective_due_date"] for d in dec["overdue_date"]]
        self.assertEqual(dates, ["2026-12-01", "2026-12-05", "2026-12-10", "2026-12-11", "2026-12-12"])
        # Unicode-preserving slug + disambiguation + undated entry
        ids = [d["item_id"] for d in dec["overdue_date"]]
        self.assertIn("dec:2026-11-12-\u30c6\u30b9\u30c8\u6c7a\u5b9a-a", ids)
        self.assertIn("dec:2026-11-12-\u30c6\u30b9\u30c8\u6c7a\u5b9a-a#2", ids)
        self.assertIn("dec:undated-undated-plain-title", ids)

    def test_symbol_only_heading_falls_back_to_hash_slug(self) -> None:
        digest = hashlib.sha256("!!!".encode("utf-8")).hexdigest()[:8]
        self.assertEqual(scan._unicode_slug("!!!"), digest)
        # The hash is taken of the normalized text, so full-width marks give the same slug
        self.assertEqual(scan._unicode_slug("\uff01\uff01\uff01"), digest)

        area = self._make_area()
        _write(area / "decisions.md", "### !!!\n- Observation date: 2026-12-12\n- Observed: (empty)\n")
        res = scan.scan_area(area, datetime.date(2027, 1, 2))
        self.assertEqual([d["item_id"] for d in res["decisions"]["overdue_date"]], [f"dec:undated-{digest}"])

    def test_feedback_state_resolution_kept_resurface_queued_and_malformed(self) -> None:
        area = self._make_area()
        # Closed statuses
        _write(area / "feedback" / "2026-12-01-applied.md", "---\nid: 2026-12-01-applied\ndate: 2026-12-01\nstatus: applied\nviolations: []\n---\n")
        _write(area / "feedback" / "2026-12-02-retired.md", "---\nid: 2026-12-02-retired\ndate: 2026-12-02\nstatus: retired\nviolations: []\n---\n")
        _write(area / "feedback" / "2026-12-03-checked.md", "---\nid: 2026-12-03-checked\ndate: 2026-12-03\nstatus: check\ncheck: C01\nviolations: []\n---\n")
        # Repeated prose (block list violations)
        _write(
            area / "feedback" / "2026-12-04-repeated.md",
            """---
id: 2026-12-04-repeated
date: 2026-12-04
status: prose
check: none
rule: "Always check first"
violations:
  - runs/2026/a.md
  - runs/2026/b.md
---
""",
        )
        # Kept with unchanged violations (stays suppressed)
        _write(
            area / "feedback" / "2026-12-05-kept-quiet.md",
            "---\nid: 2026-12-05-kept-quiet\ndate: 2026-12-05\nstatus: prose\ncheck: none\nviolations: [runs/2026/a.md]\n---\n",
        )
        # Kept with incremented violations (0 -> 1, resurfaces into recent_prose!)
        _write(
            area / "feedback" / "2026-12-06-kept-resurfaced.md",
            "---\nid: 2026-12-06-kept-resurfaced\ndate: 2026-12-06\nstatus: prose\ncheck: none\nviolations: [runs/2027/new.md]\n---\n",
        )
        # Queued-check elapsed (>= 14 days)
        _write(
            area / "feedback" / "2026-12-07-queued-elapsed.md",
            "---\nid: 2026-12-07-queued-elapsed\ndate: 2026-12-07\nstatus: prose\ncheck: none\nviolations: []\n---\n",
        )
        # Status/ledger reconciliation mismatch (file still prose, ledger says applied)
        _write(
            area / "feedback" / "2026-12-08-drift.md",
            "---\nid: 2026-12-08-drift\ndate: 2026-12-08\nstatus: prose\ncheck: none\nviolations: []\n---\n",
        )
        # Older prose with 1 violation vs 0 violations
        _write(
            area / "feedback" / "2026-12-09-older-v0.md",
            "---\nid: 2026-12-09-older-v0\ndate: 2026-12-09\nstatus: prose\ncheck: none\nviolations: []\n---\n",
        )
        _write(
            area / "feedback" / "2026-12-10-older-v1.md",
            "---\nid: 2026-12-10-older-v1\ndate: 2026-12-10\nstatus: prose\ncheck: none\nviolations: [runs/2026/x.md]\n---\n",
        )
        # Malformed frontmatter resilience
        _write(
            area / "feedback" / "2026-12-11-malformed.md",
            "---\nid: 2026-12-11-malformed\nnot a valid yaml line\nstatus: prose\n---\n",
        )

        # Prior retro run on 2026-12-15
        _write_retro(
            area / "runs" / "2026" / "2026-12-15-retro.md",
            "2026-12-15",
            [
                ("fb:2026-12-05-kept-quiet", "feedback", "Quiet", "kept", "violations=1"),
                ("fb:2026-12-06-kept-resurfaced", "feedback", "Resurfaced", "kept", "violations=0"),
                ("fb:2026-12-07-queued-elapsed", "feedback", "Queued", "queued-check", "build lint check"),
                ("fb:2026-12-08-drift", "feedback", "Drift", "applied", "policies/email.md"),
            ],
        )

        res = scan.scan_area(area, datetime.date(2027, 1, 2))
        fb = res["feedback"]
        self.assertEqual([x["item_id"] for x in fb["repeated_prose"]], ["fb:2026-12-04-repeated"])
        recent_ids = {x["item_id"] for x in fb["recent_prose"]}
        self.assertIn("fb:2026-12-06-kept-resurfaced", recent_ids)
        self.assertIn("fb:2026-12-08-drift", recent_ids)
        self.assertNotIn("fb:2026-12-05-kept-quiet", recent_ids)
        # Older batch prioritizes violations == 1 before 0
        older_ids = [x["item_id"] for x in fb["older_prose_batch"]]
        self.assertEqual(older_ids[0], "fb:2026-12-10-older-v1")
        # Queued-check elapsed surfaces in continuity_items
        cont_ids = [x["item_id"] for x in res["continuity_items"]]
        self.assertIn("fb:2026-12-07-queued-elapsed", cont_ids)
        # Warnings captured both drift and malformed line
        self.assertTrue(any("Reconciliation mismatch" in w for w in res["warnings"]))
        self.assertTrue(any("Unparsed frontmatter line" in w for w in res["warnings"]))

    def test_project_candidates_are_separated_from_luminary_candidates(self) -> None:
        area = self._make_area()
        _write_run(
            area,
            "2027-01-02",
            "zebra",
            learned="- candidate mechanism: [project: alpha] Project item\n- candidate mechanism: Same day zebra",
        )
        runs = scan.scan_area(area, datetime.date(2027, 1, 2))["runs"]
        self.assertEqual(len(runs["project_candidates"]), 1)
        self.assertEqual(runs["project_candidates"][0]["project"], "alpha")
        # The project candidate keeps its number, so the Luminary one is #2
        luminary_ids = [c["item_id"] for run in runs["recent_runs_with_candidates"] for c in run["candidates"]]
        self.assertEqual(luminary_ids, ["cand:2027-01-02-zebra#2"])

    def test_legacy_prose_skips_negated_candidates(self) -> None:
        area = self._make_area()
        _write_run(
            area,
            "2027-01-02",
            "alpha",
            learned="- Legacy prose mentions candidate mechanism for alpha.\n- This is not a candidate at all.",
        )
        recent = scan.scan_area(area, datetime.date(2027, 1, 2))["runs"]["recent_runs_with_candidates"]
        self.assertEqual(len(recent), 1)
        self.assertEqual(len(recent[0]["candidates"]), 1)
        self.assertFalse(recent[0]["candidates"][0]["structured"])
        self.assertEqual(recent[0]["candidates"][0]["text"], "Legacy prose mentions candidate mechanism for alpha.")

    def test_health_digest_ignores_negated_recall_miss(self) -> None:
        area = self._make_area()
        _write_run(area, "2027-01-02", "zebra", corrections="- recall miss: none", learned="- none")
        digest = scan.scan_area(area, datetime.date(2027, 1, 2))["health_digest"]
        self.assertEqual(digest["recent_runs"], 1)
        self.assertEqual(digest["recall_miss_runs"], 0)
        self.assertEqual(digest["missing_record_check"], 0)

    def test_health_digest_counts_recall_miss_and_missing_record_check(self) -> None:
        area = self._make_area()
        _write_run(area, "2027-01-01", "past", learned="- none")
        _write_run(
            area,
            "2027-01-02",
            "alpha",
            result="- done without check line",
            corrections="- recall miss: rule was in notes",
            learned="- none",
        )
        digest = scan.scan_area(area, datetime.date(2027, 1, 2))["health_digest"]
        self.assertEqual(digest["recent_runs"], 2)
        self.assertEqual(digest["missing_record_check"], 1)
        self.assertEqual(digest["recall_miss_runs"], 1)

    def test_continuity_over_several_retros(self) -> None:
        area = self._make_area()
        _write(
            area / "policies" / "retro.md",
            """## Batch limits
- initial_recent_days: 7
- older_runs: 1
- queued_revisit_days: 14
""",
        )
        # Older runs (before cutoff 2026-12-26)
        _write_run(area, "2026-12-20", "old-a", learned="- candidate mechanism: Old A")
        _write_run(area, "2026-12-24", "old-b", learned="- candidate mechanism: Old B")
        # Recent runs: past day (2027-01-01) and same day (2027-01-02)
        _write_run(area, "2027-01-01", "past", learned="- candidate principle: Past principle")
        _write_run(
            area,
            "2027-01-02",
            "zebra",
            learned="- candidate mechanism: [project: alpha] Project item\n- candidate mechanism: Same day zebra",
        )

        # First retro run on 2027-01-02
        r1 = scan.scan_area(area, datetime.date(2027, 1, 2))
        self.assertEqual(r1["watermarks"]["cutoff"], "2026-12-26")
        # Neither the run of the day nor that of the day before is sealed behind suggested_recent_up_to
        self.assertEqual(r1["watermarks"]["suggested_recent_up_to"], "none")
        # Older runs drain newest-first (old-b first, 1 remaining)
        self.assertEqual(r1["runs"]["older_runs_scanned"], 1)
        self.assertEqual(r1["runs"]["older_runs_with_candidates"][0]["run_key"], "2026/2026-12-24-old-b.md")
        self.assertEqual(r1["runs"]["remaining_older_runs"], 1)
        self.assertEqual(r1["watermarks"]["suggested_older_down_to"], "2026/2026-12-24-old-b.md")

        # Save Retro #1 ledger (adopting zebra #2, queueing past #1 as queued-mechanism)
        _write_retro(
            area / "runs" / "2027" / "2027-01-02-retro-1.md",
            "2027-01-02",
            [
                ("cand:2027-01-02-zebra#2", "candidate-mechanism", "Same day zebra", "adopted", "done"),
                ("cand:2027-01-01-past#1", "candidate-mechanism", "Past principle", "queued-mechanism", "implement later"),
            ],
            older_down_to="2026/2026-12-24-old-b.md",
            remaining="0/0/1",
        )
        # Also write an interrupted partial retro record with NO valid retro: metadata line (must be ignored for watermarks!)
        _write(
            area / "runs" / "2027" / "2027-01-02-retro-2-interrupted.md",
            "---\ntype: run\ndate: 2027-01-02\nskill: retro\noutcome: partial\n---\n## Result\n- interrupted before writing ledger\n",
        )
        # Now a new same-day run with an EARLIER alphabetical slug arrives on 2027-01-02!
        _write_run(area, "2027-01-02", "alpha", learned="- candidate mechanism: Late alpha")

        # Second scan on 2027-01-20 (18 days later -> queued-mechanism resurfaces, alpha is NOT skipped, zebra #2 is deduplicated, older reaches exhausted!)
        r2 = scan.scan_area(area, datetime.date(2027, 1, 20))
        self.assertEqual(r2["watermarks"]["cutoff"], "2026-12-26")
        recent_cand_ids = [
            c["item_id"]
            for run in r2["runs"]["recent_runs_with_candidates"]
            for c in run["candidates"]
        ]
        self.assertIn("cand:2027-01-02-alpha#1", recent_cand_ids)
        self.assertNotIn("cand:2027-01-02-zebra#2", recent_cand_ids)
        # By now these days are sealed
        self.assertEqual(r2["watermarks"]["suggested_recent_up_to"], "2027/2027-01-02-zebra.md")
        # Older drain exhausted
        self.assertEqual(r2["runs"]["older_runs_with_candidates"][0]["run_key"], "2026/2026-12-20-old-a.md")
        self.assertEqual(r2["runs"]["remaining_older_runs"], 0)
        self.assertEqual(r2["watermarks"]["suggested_older_down_to"], "exhausted")
        # Queued-mechanism surfaced after >= 14 days
        self.assertEqual([x["item_id"] for x in r2["continuity_items"]], ["cand:2027-01-01-past#1"])

        # Carry-forward later-answer retro closes queued-mechanism as adopted -> stops resurfacing
        _write_retro(
            area / "runs" / "2027" / "2027-01-20-retro-later.md",
            "2027-01-20",
            [
                ("cand:2027-01-01-past#1", "candidate-mechanism", "Past principle", "adopted", "shipped in decisions.md"),
            ],
            made="2027-01-20 12:00",
            cutoff="2026-12-26",
            recent_up_to="2027/2027-01-01-past.md",
            older_down_to="2026/2026-12-24-old-b.md",
            remaining="0/0/1",
            scanner="carry-forward",
        )
        r3 = scan.scan_area(area, datetime.date(2027, 1, 21))
        self.assertEqual(r3["continuity_items"], [])

    def test_defer_suppressed_when_underlying_decision_closed_manually(self) -> None:
        area = self._make_area()
        _write(
            area / "decisions.md",
            """### 2026-12-01 Sample decision
- Observation date: 2026-12-10
- Observed: Filled manually outside retro.
""",
        )
        _write_retro(
            area / "runs" / "2026" / "2026-12-15-retro.md",
            "2026-12-15",
            [
                ("dec:2026-12-01-sample-decision", "decision", "Sample", "defer", "revisit 2026-12-20"),
            ],
            made="2026-12-15 09:00",
        )
        res = scan.scan_area(area, datetime.date(2027, 1, 2))
        self.assertEqual(res["continuity_items"], [])

    def test_cli_readonly_and_error_handling(self) -> None:
        area = self._make_area()
        _write(area / "decisions.md", "### 2026-12-01 D1\n- Observation date: 2026-12-15\n- Observed: (empty)\n")
        before = sorted(p.relative_to(area).as_posix() for p in area.rglob("*"))

        out = io.StringIO()
        with redirect_stdout(out):
            rc = scan.main(["--area", str(area), "--as-of", "2027-01-02", "--json"])
        self.assertEqual(rc, 0)
        parsed = json.loads(out.getvalue())
        self.assertEqual(len(parsed["decisions"]["overdue_date"]), 1)

        out_txt = io.StringIO()
        with redirect_stdout(out_txt):
            rc_txt = scan.main(["--area", str(area), "--as-of", "2027-01-02"])
        self.assertEqual(rc_txt, 0)
        self.assertIn("retro scan as-of 2027-01-02", out_txt.getvalue())

        after = sorted(p.relative_to(area).as_posix() for p in area.rglob("*"))
        self.assertEqual(before, after)

        err = io.StringIO()
        with redirect_stderr(err):
            rc_bad = scan.main(["--area", str(area), "--as-of", "not-a-date"])
        self.assertEqual(rc_bad, 2)

    def test_a_missing_policy_path_gives_the_defaults_and_a_warning(self) -> None:
        area = self._make_area()
        # The area's own policy is not used in place of the one that was named
        own = _write(area / "policies" / "retro.md", "## Batch limits\n- older_runs: 3\n")
        missing = area / "policies" / "nope.md"

        def run(*options: str) -> tuple[int, dict]:
            out = io.StringIO()
            with redirect_stdout(out), redirect_stderr(io.StringIO()):
                rc = scan.main(["--area", str(area), "--as-of", "2027-01-02", "--json", *options])
            return rc, json.loads(out.getvalue() or "{}")

        rc, result = run("--policy", str(missing))
        self.assertEqual(rc, 0)
        self.assertEqual(result["limits"]["older_runs"], scan.PolicyConfig().older_runs)
        self.assertIsNone(result["policy_used"])
        (warning,) = result["warnings"]
        self.assertIn(str(missing), warning)
        self.assertIn("built-in defaults", warning)

        rc, result = run("--policy", str(own))
        self.assertEqual((rc, result["limits"]["older_runs"], result["warnings"]), (0, 3, []))
        self.assertEqual(result["policy_used"], own.as_posix())

        own.unlink()
        rc, result = run()
        self.assertEqual((rc, result["policy_used"], result["warnings"]), (0, None, []))


class TestRetroContracts(unittest.TestCase):
    def _extract_when_to_use(self, path: Path) -> str:
        text = path.read_text(encoding="utf-8")
        m = re.search(r"^description:\s*(.+)$", text, re.MULTILINE)
        self.assertIsNotNone(m, f"Missing description in {path}")
        desc = m.group(1)
        idx = desc.find("Use when ")
        self.assertNotEqual(idx, -1, f"Missing 'Use when ' trigger in {path}")
        return desc[idx:].strip()

    def test_procedure_adapter_trigger_parity_and_symlink(self) -> None:
        proc = REPO_ROOT / "skills" / "retro" / "SKILL.md"
        adapter = REPO_ROOT / ".claude" / "skills" / "retro" / "SKILL.md"
        agents_link = REPO_ROOT / ".agents" / "skills" / "retro" / "SKILL.md"
        self.assertTrue(proc.is_file())
        self.assertTrue(adapter.is_file())
        self.assertTrue(agents_link.is_file())
        self.assertEqual(agents_link.resolve(), proc.resolve())
        self.assertEqual(self._extract_when_to_use(proc), self._extract_when_to_use(adapter))

    def test_cross_platform_and_repo_generality(self) -> None:
        scan_src = (REPO_ROOT / "skills" / "retro" / "scan.py").read_text(encoding="utf-8")
        for forbidden in ("os.getuid", "fcntl", "termios", "pwd."):
            self.assertNotIn(forbidden, scan_src)

        repo_files = [
            REPO_ROOT / "skills" / "retro" / "SKILL.md",
            REPO_ROOT / "skills" / "retro" / "scan.py",
            REPO_ROOT / ".claude" / "skills" / "retro" / "SKILL.md",
            REPO_ROOT / "templates" / "retro-policy.md",
            REPO_ROOT / "docs" / "changes" / "2027-01-02-retro-skill.md",
        ]
        for f in repo_files:
            txt = f.read_text(encoding="utf-8")
            # No Hangul and no absolute home path in repository files
            self.assertFalse(
                any("\uac00" <= ch <= "\ud7a3" for ch in txt),
                f"Found non-English Hangul text in repository file {f}",
            )
            self.assertIsNone(HOME_PATH.search(txt), f"Found an absolute home path in repository file {f}")

    def test_home_path_pattern_finds_every_platform(self) -> None:
        for text in ("/home/sam/x", "/Users/sam/x", "C:\\Users\\sam", "C:/Users/sam/x", "d:/users/sam"):
            self.assertIsNotNone(HOME_PATH.search(text), text)
        for text in ("<area>/policies/retro.md", "/home/<name>/notes", "skills/retro/scan.py"):
            self.assertIsNone(HOME_PATH.search(text), text)

    def test_repo_wiring_and_templates(self) -> None:
        agents = (REPO_ROOT / "AGENTS.md").read_text(encoding="utf-8")
        self.assertIn("`retro` (`docs/changes/2027-01-02-retro-skill.md`)", agents)
        readme = (REPO_ROOT / "README.md").read_text(encoding="utf-8")
        self.assertIn("skills/retro/SKILL.md", readme)
        self.assertIn("skills/retro/scan.py", readme)
        self.assertIn("templates/retro-policy.md", readme)
        fb_tpl = (REPO_ROOT / "templates" / "feedback.md").read_text(encoding="utf-8")
        self.assertIn("applied", fb_tpl)
        run_tpl = (REPO_ROOT / "templates" / "run.md").read_text(encoding="utf-8")
        self.assertIn("- candidate mechanism:", run_tpl)
        self.assertIn("- candidate principle:", run_tpl)
        rec_skill = (REPO_ROOT / "skills" / "record" / "SKILL.md").read_text(encoding="utf-8")
        self.assertIn("- candidate principle:", rec_skill)
        self.assertIn("[project: <name>]", rec_skill)


if __name__ == "__main__":
    unittest.main()
