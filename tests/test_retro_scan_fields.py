"""The retro scanner: how it reads fields, dates, policy terms, code blocks and comments. No network."""

import datetime
from pathlib import Path
import tempfile
import unittest

from skills.retro import scan

AS_OF = datetime.date(2027, 1, 2)
POLICY_TEMPLATE = Path(__file__).resolve().parent.parent / "templates" / "retro-policy.md"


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


class TestNumbersWithAttachedLetters(unittest.TestCase):
    # Korean and Japanese "until", attached to the date without a space.
    UNTIL = ("", "\uae4c\uc9c0", "\u307e\u3067")

    def test_due_date(self) -> None:
        due_texts = [f"2026-12-10{suffix}" for suffix in self.UNTIL] + ["\u671f\u96502026-12-10"]
        for due_text in due_texts:
            with self.subTest(due_text=due_text):
                self.assertEqual(scan._classify_due_text(due_text, AS_OF, set()), ("overdue_date", "2026-12-10"))

    def test_a_longer_number_is_not_a_date(self) -> None:
        for text in ("12026-12-10", "2026-12-101"):
            with self.subTest(text=text):
                self.assertIsNone(scan._parse_iso_date(text))
        self.assertEqual(scan._parse_iso_date("2026-12-10-sample"), datetime.date(2026, 12, 10))

    def _scan_with_ledger(self, row: str, feedback: str = "") -> dict:
        with tempfile.TemporaryDirectory() as td:
            area = Path(td)
            (area / "runs").mkdir()
            (area / "feedback").mkdir()
            (area / "runs" / "2026-12-15-retro.md").write_text(
                "---\ndate: 2026-12-15\nskill: retro\n---\n## Result\n"
                "- retro: as-of 2026-12-15 | made 2026-12-15 10:00 | cutoff 2026-12-08 | scanner script\n\n"
                f"| item_id | kind | title | outcome | note |\n| --- | --- | --- | --- | --- |\n| {row} |\n",
                encoding="utf-8",
            )
            if feedback:
                (area / "feedback" / "note.md").write_text(feedback, encoding="utf-8")
            return scan.scan_area(area, AS_OF)

    def test_revisit_date_in_a_ledger_note(self) -> None:
        for suffix in self.UNTIL:
            for day, ready in (("2027-02-01", 0), ("2027-01-02", 1)):
                with self.subTest(suffix=suffix, day=day):
                    result = self._scan_with_ledger(
                        f"cand:x#1 | candidate-mechanism | X | defer | revisit {day}{suffix}"
                    )
                    self.assertEqual(len(result["continuity_items"]), ready)

    def test_violations_count_in_a_ledger_note(self) -> None:
        for suffix in ("", "\uac74"):
            for paths, recorded, resurfaced in (("a.md", 0, 1), ("a.md, b.md", 2, 0), ("a.md, b.md", 10, 0)):
                with self.subTest(suffix=suffix, paths=paths, recorded=recorded):
                    result = self._scan_with_ledger(
                        f"fb:note | feedback | X | kept | violations={recorded}{suffix}",
                        f"---\nid: note\ndate: 2026-12-01\nstatus: prose\nviolations: [{paths}]\n---\n",
                    )
                    self.assertEqual(len(result["feedback"]["recent_prose"]), resurfaced)


class TestPolicySettings(unittest.TestCase):
    def _parse(self, text: str) -> tuple[scan.PolicyConfig, list[str]]:
        with tempfile.TemporaryDirectory() as td:
            policy = Path(td) / "retro.md"
            policy.write_text(text, encoding="utf-8")
            warnings: list[str] = []
            return scan.parse_policy(policy, warnings), warnings

    def test_every_setting_of_the_template_is_accepted(self) -> None:
        template = scan._strip_comments_and_fences(POLICY_TEMPLATE.read_text(encoding="utf-8"))
        # Every keyed setting with the value it gets for "7".
        settings = {
            ("Decision fields", "entry heading"): "7 ",
            ("Decision fields", "due label"): "7",
            ("Decision fields", "observed label"): "7",
            ("Decision fields", "empty markers"): [*scan.DEFAULT_EMPTY_MARKERS, "7"],
            ("Legacy candidate terms", "candidate terms"): [*scan.DEFAULT_CANDIDATE_TERMS, "7"],
            ("Legacy candidate terms", "negation terms"): [*scan.DEFAULT_NEGATION_TERMS, "7"],
            ("Batch limits", "initial_recent_days"): 7,
            ("Batch limits", "overdue_decisions"): 7,
            ("Batch limits", "older_feedback"): 7,
            ("Batch limits", "older_runs"): 7,
            ("Batch limits", "agenda_soft_cap"): 7,
            ("Batch limits", "queued_revisit_days"): 7,
        }
        listed = [
            (section.splitlines()[0], line[2:].split(":", 1)[0])
            for section in template.split("\n## ")[1:]
            for line in section.splitlines()
            if line.startswith("- ") and ":" in line
        ]
        self.assertEqual(listed, list(settings))
        for (section, name), expected in settings.items():
            with self.subTest(section=section, name=name):
                cfg, warnings = self._parse(f"## {section}\n- {name}: 7\n")
                self.assertEqual(getattr(cfg, name.replace(" ", "_")), expected)
                self.assertEqual(warnings, [])

    def test_the_unchanged_template_gives_the_defaults(self) -> None:
        self.assertEqual(self._parse(POLICY_TEMPLATE.read_text(encoding="utf-8")), (scan.PolicyConfig(), []))

    def test_an_unknown_setting_gives_one_warning(self) -> None:
        for section, line in (
            ("Decision fields", "heading: ##"),
            ("Decision fields", "observed: Result:"),
            ("Decision fields", "older_runs: 3"),  # a setting of another section
            ("Legacy candidate terms", "candidates: rule idea"),
            ("Batch limits", "soft_cap: 3"),
            ("Batch limits", "older_rums: many"),
            ("Batch limits", "older_runs 3"),
        ):
            with self.subTest(section=section, line=line):
                cfg, warnings = self._parse(f"## {section}\n- {line}\n")
                self.assertEqual(cfg, scan.PolicyConfig())
                self.assertEqual(len(warnings), 1)
                self.assertIn(f"Unknown setting '{line.split(':')[0]}'", warnings[0])

    def test_spaces_hyphens_and_case_in_a_name_do_not_matter(self) -> None:
        for name in ("older_runs", "older runs", "Older-Runs"):
            with self.subTest(name=name):
                cfg, warnings = self._parse(f"## Batch limits\n- {name}: 3\n")
                self.assertEqual((cfg.older_runs, warnings), (3, []))

    def test_a_blank_or_invalid_value_leaves_the_default(self) -> None:
        cfg, warnings = self._parse("## Decision fields\n- entry heading:\n- due label:\n- empty markers:\n")
        self.assertEqual((cfg, warnings), (scan.PolicyConfig(), []))
        cfg, warnings = self._parse("## Batch limits\n- older_runs:\n- older_feedback: -1\n- agenda_soft_cap: 0\n")
        self.assertEqual(cfg, scan.PolicyConfig(agenda_soft_cap=0))
        self.assertEqual(
            warnings,
            ["Invalid integer for batch limit 'older_runs': ", "Invalid integer for batch limit 'older_feedback': -1"],
        )

    def test_bullets_of_other_sections_are_not_settings(self) -> None:
        self.assertEqual(self._parse("## Notes\n- older_runs: 3\n- a remark\n"), (scan.PolicyConfig(), []))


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


def scan_decisions(decisions: str) -> dict:
    with tempfile.TemporaryDirectory() as td:
        area = Path(td)
        (area / "decisions.md").write_text(decisions, encoding="utf-8")
        return scan.scan_area(area, AS_OF)


class TestByteOrderMark(unittest.TestCase):
    """Some Windows editors put a byte order mark at the start of a UTF-8 file."""

    FILES = {
        "policies/retro.md": "## Batch limits\n- older_runs: 3\n",
        "decisions.md": "### 2026-11-01 First\n- Observation date: 2026-12-10\n- Observed: (empty)\n",
        "feedback/r.md": "---\nid: r\ndate: 2026-12-01\nstatus: retired\n---\n",
        "runs/2026/2026-12-15-retro.md": "---\ndate: 2026-12-15\nskill: retro\noutcome: done\n---\n## Result\n"
        "- retro: as-of 2026-12-15 | made 2026-12-15 10:00 | cutoff 2026-12-08"
        " | recent_up_to 2026/2026-12-14-z.md | older_down_to exhausted | remaining 0/0/0 | scanner script\n",
        "runs/2026/2026-12-16-work.md": "---\ndate: 2026-12-20\n---\n## Learned\n- candidate mechanism: one\n",
    }

    def _scan(self, encoding: str) -> dict:
        td = tempfile.TemporaryDirectory()
        self.addCleanup(td.cleanup)
        area = Path(td.name)
        for name, text in self.FILES.items():
            path = area / name
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_text(text, encoding=encoding)
        result = scan.scan_area(area, AS_OF)
        del result["policy_used"]  # the path of the temporary folder
        return result

    def test_every_file_is_read_as_without_the_mark(self) -> None:
        result = self._scan("utf-8-sig")
        self.assertEqual(result["limits"]["older_runs"], 3)
        self.assertEqual([d["item_id"] for d in result["decisions"]["overdue_date"]], ["dec:2026-11-01-first"])
        self.assertEqual(result["feedback"]["older_prose_batch"], [])
        self.assertEqual(result["watermarks"]["previous_recent_up_to"], "2026/2026-12-14-z.md")
        self.assertEqual([run["date"] for run in result["runs"]["recent_runs_with_candidates"]], ["2026-12-20"])
        self.assertEqual(result, self._scan("utf-8"))


class TestFeedbackFrontmatter(unittest.TestCase):
    def _scan_note(self, *fields: str) -> dict:
        with tempfile.TemporaryDirectory() as td:
            area = Path(td)
            (area / "feedback").mkdir()
            (area / "feedback" / "2026-12-30-note.md").write_text(
                "---\n" + "".join(f"{field}\n" for field in fields) + "---\n", encoding="utf-8"
            )
            return scan.scan_area(area, AS_OF)

    def test_a_blank_value_reads_as_a_missing_one(self) -> None:
        fields = {
            "id": "2026-12-30-note",
            "date": "2026-12-30",
            "target": "note",
            "rule": "Ask first",
            "status": "prose",
            "check": "none",
        }
        defaults = {"target": "", "rule": ""}
        for blank in fields:
            for value in ("", '""', "[]"):
                with self.subTest(blank=blank, value=value):
                    result = self._scan_note(
                        *(f"{key}: {value if key == blank else text}".rstrip() for key, text in fields.items())
                    )
                    self.assertEqual(result["warnings"], [])
                    (note,) = result["feedback"]["recent_prose"]
                    expected = {**fields, blank: defaults.get(blank, fields[blank])}
                    self.assertEqual({key: note[key] for key in fields}, expected)

    def test_a_filled_check_still_closes_the_note(self) -> None:
        result = self._scan_note("date: 2026-12-30", "status:", "check: C01")
        self.assertEqual(result["feedback"]["recent_prose"], [])
        self.assertEqual(
            result["warnings"],
            ["Feedback fb:2026-12-30-note has check='C01' while status is 'prose'; treating as closed."],
        )

    def test_a_block_list_needs_no_indentation(self) -> None:
        for indent in ("", "  "):
            with self.subTest(indent=indent):
                result = self._scan_note(
                    "date: 2026-12-01", "violations:", f"{indent}- a.md", f'{indent}- "b.md"', "rule: Ask first"
                )
                self.assertEqual(result["warnings"], [])
                (note,) = result["feedback"]["repeated_prose"]
                self.assertEqual((note["violations"], note["rule"]), (["a.md", "b.md"], "Ask first"))

    def test_a_list_item_without_an_open_list_is_reported(self) -> None:
        result = self._scan_note("date: 2026-12-01", "violations: [a.md]", "- b.md")
        self.assertEqual(result["warnings"], ["Unparsed frontmatter line in 2026-12-30-note.md: - b.md"])


class TestRecordDate(unittest.TestCase):
    def test_notes_and_runs_are_dated_by_the_same_rule(self) -> None:
        for field, name, expected in (
            ("date: 2026-12-30", "2026-12-29-x", "2026-12-30"),
            ("date: 2026-12-30 10:00", "x", "2026-12-30"),
            ("date: soon", "2026-12-29-x", "2026-12-29"),
            ("date: 2026-13-01", "2026-12-29-x", "2026-12-29"),
            ("date:", "2026-12-29-x", "2026-12-29"),
            ("type: note", "2026-12-29-x", "2026-12-29"),
            ("date: soon", "x", "0000-00-00"),
            ("type: note", "x", "0000-00-00"),
        ):
            with self.subTest(field=field, name=name), tempfile.TemporaryDirectory() as td:
                area = Path(td)
                for folder in ("feedback", "runs"):
                    (area / folder).mkdir()
                    (area / folder / f"{name}.md").write_text(
                        f"---\n{field}\n---\n## Learned\n- candidate mechanism: one\n", encoding="utf-8"
                    )
                result = scan.scan_area(area, AS_OF)
                (note,) = result["feedback"]["recent_prose"] + result["feedback"]["older_prose_batch"]
                runs = result["runs"]
                (run,) = runs["recent_runs_with_candidates"] + runs["older_runs_with_candidates"]
                self.assertEqual((note["date"], run["date"]), (expected, expected))


class TestRecallMissesInCorrections(unittest.TestCase):
    def _count(self, corrections: str, empty_markers: str = "none") -> int:
        with tempfile.TemporaryDirectory() as td:
            area = Path(td)
            (area / "policies").mkdir()
            (area / "policies" / "retro.md").write_text(
                f"## Decision fields\n- empty markers: {empty_markers}\n", encoding="utf-8"
            )
            (area / "runs").mkdir()
            (area / "runs" / "2027-01-01-work.md").write_text(
                f"---\ndate: 2027-01-01\n---\n## Corrections\n{corrections}\n", encoding="utf-8"
            )
            return scan.scan_area(area, AS_OF)["health_digest"]["recall_miss_runs"]

    def test_a_denied_recall_miss_is_not_counted(self) -> None:
        for text in (
            "recall miss: none",
            "Recall misses: none",
            "Recall misses\uff1anone.",
            "recall misses are none",
            "Not a recall miss",
            "These are not recall misses",
            "No recall miss",
            "There were no recall misses",
        ):
            with self.subTest(text=text):
                self.assertEqual(self._count(f"- {text}"), 0)

    def test_a_named_recall_miss_is_counted(self) -> None:
        for text in (
            "recall miss: in a context note",
            "Recall misses: two, both in an archive note",
            "Two recall misses",
            "Recall misses: none\n- recall miss: in a context note",
        ):
            with self.subTest(text=text):
                self.assertEqual(self._count(f"- {text}"), 1)

    def test_markers_from_the_policy(self) -> None:
        for marker, text, count in (
            ("tbd .", "recall miss: tbd .", 0),
            ("tbd .", "recall miss: false", 0),
            ("tbd .", "recall miss: in a context note", 1),
            # A marker of punctuation only says nothing about the text after the label.
            ("...", "recall miss: (in a context note)", 1),
        ):
            with self.subTest(marker=marker, text=text):
                self.assertEqual(self._count(f"- {text}", marker), count)


class TestHealthDigest(unittest.TestCase):
    def test_it_counts_from_the_record_bodies_alone(self) -> None:
        bodies = (
            "## Result\n- Record check: ok\n## Corrections\n- recall miss: none\n",
            "## Result\n- done\n## Corrections\n- recall miss: in a context note\n",
            # Each line counts only in its own section.
            "## Result\n- recall miss: in a context note\n## Corrections\n- Record check: ok\n",
            "",
        )
        self.assertEqual(
            scan._health_digest([{"body": body} for body in bodies], scan.PolicyConfig()),
            {"enabled": True, "recent_runs": 4, "missing_record_check": 3, "recall_miss_runs": 1},
        )

    def test_without_recent_runs(self) -> None:
        self.assertEqual(
            scan._health_digest([], scan.PolicyConfig(health_digest=False)),
            {"enabled": False, "recent_runs": 0, "missing_record_check": 0, "recall_miss_runs": 0},
        )


class TestCodeBlocksAndComments(unittest.TestCase):
    OPEN = "### 2026-11-01 Open\n- Observation date: 2026-12-01\n- Observed: (empty)\n"

    def _assert_only_open_is_overdue(self, decisions: str) -> None:
        dec = scan_decisions(decisions)["decisions"]
        self.assertEqual(
            [(d["item_id"], d["effective_due_date"]) for d in dec["overdue_date"]],
            [("dec:2026-11-01-open", "2026-12-01")],
        )
        self.assertEqual(dec["total_entries"], 1)

    def test_an_example_does_not_change_the_entry_that_holds_it(self) -> None:
        for field in ("- Observed: example text", "- Observation date: 2027-09-01", "### 2026-11-02 Example"):
            for before, after in (("```markdown", "```"), ("~~~", "~~~"), ("  ```", "  ```"), ("<!--", "-->")):
                with self.subTest(field=field, before=before):
                    self._assert_only_open_is_overdue(f"{self.OPEN}\n{before}\n{field}\n{after}\n")

    def test_a_commented_entry_is_not_a_decision(self) -> None:
        example = "### 2026-01-01 Example\n- Observation date: 2026-01-15\n- Observed: (empty)\n"
        self._assert_only_open_is_overdue(f"# Decisions\n\n<!-- Format:\n{example}-->\n\n{self.OPEN}")

    def test_a_shorter_or_other_run_does_not_close_a_block(self) -> None:
        example = "### 2026-01-01 Example\n- Observation date: 2026-01-15\n"
        for fence, inner in (("````", "```"), ("~~~~", "~~~"), ("```", "~~~"), ("```", "```markdown")):
            with self.subTest(fence=fence, inner=inner):
                self._assert_only_open_is_overdue(f"{fence}\n{inner}\n{example}{inner}\n{fence}\n{self.OPEN}")
        self._assert_only_open_is_overdue(f"```\n{example}`````\n{self.OPEN}")

    def test_quoted_or_unclosed_markers_do_not_hide_an_entry(self) -> None:
        for text in ("```\n<!--\n```", "``` <!--\n```", "The scanner skips `<!--` text.", "```code``` in a line"):
            with self.subTest(text=text):
                self._assert_only_open_is_overdue(f"{text}\n\n{self.OPEN}\n<!-- note -->\n")
        self._assert_only_open_is_overdue(f"{self.OPEN}\nnever closed <!-- note\n")

    def test_a_section_ends_only_at_a_live_heading(self) -> None:
        body = (
            "## Learned\n<!-- note\n## Result\n-->\n- first\n````\n```\n## Result\n```\n````\n"
            "- last <!-- a --> item<!-- b -->\n## Result\nreal\n"
        )
        self.assertEqual(
            scan._extract_section(body, "Learned"), "\n- first\n````\n```\n## Result\n```\n````\n- last  item"
        )
        self.assertEqual(scan._extract_section(body, "Result"), "real")

    def test_a_retro_record_may_hold_its_metadata_in_a_code_block(self) -> None:
        with tempfile.TemporaryDirectory() as td:
            area = Path(td)
            (area / "runs").mkdir()
            (area / "runs" / "2026-12-15-retro.md").write_text(
                "---\ndate: 2026-12-15\nskill: retro\n---\n## Result\n```\n"
                "retro: as-of 2026-12-15 | made 2026-12-15 10:00 | cutoff 2026-12-08 | scanner script\n```\n",
                encoding="utf-8",
            )
            self.assertEqual(scan.scan_area(area, AS_OF)["watermarks"]["last_retro_as_of"], "2026-12-15")


class TestObservedFieldWithAnEmptyMarker(unittest.TestCase):
    def _scan_observed(self, observed: str, due: str = "2026-12-01") -> tuple[int, list[str]]:
        result = scan_decisions(f"### 2026-11-01 Sample\n- Observation date: {due}\n- Observed: {observed}\n")
        return len(result["decisions"]["overdue_date"]), result["warnings"]

    def test_a_note_after_the_marker_leaves_it_empty(self) -> None:
        for observed in (
            "(empty) until 5 runs",
            "(Empty): (3 of 5 runs)",
            "pending (needs traffic)",
            "Pending (needs traffic).",
            "none; too early",
            "- (needs traffic)",
            "pending\uff08needs traffic\uff09",
            "\n  - (empty) until 5 runs",
            "\n  - none",
        ):
            with self.subTest(observed=observed):
                self.assertEqual(self._scan_observed(observed), (1, []))

    def test_an_observation_is_filled(self) -> None:
        for observed in (
            "(10 runs) worked",
            "nonetheless useful (10 runs)",
            "-5% errors",
            "\n  - (10 runs) worked",
            "\n  - Worked.\n  - none failed",
        ):
            with self.subTest(observed=observed):
                self.assertEqual(self._scan_observed(observed), (0, []))

    def test_an_unclear_text_is_filled_with_a_warning(self) -> None:
        for observed, shown in (
            ("none yet", "none yet"),
            ("None of the runs failed", "None of the runs failed"),
            ("None (of 10 runs) failed", "None (of 10 runs) failed"),
            ("(empty)\n  - waiting for traffic", "(empty) waiting for traffic"),
        ):
            with self.subTest(observed=observed):
                overdue, warnings = self._scan_observed(observed)
                self.assertEqual(overdue, 0)
                self.assertEqual(len(warnings), 1)
                self.assertIn("dec:2026-11-01-sample ", warnings[0])
                self.assertIn(f"'{shown}'", warnings[0])

    def test_markers_from_the_policy(self) -> None:
        with tempfile.TemporaryDirectory() as td:
            area = Path(td)
            (area / "policies").mkdir()
            (area / "policies" / "retro.md").write_text(
                "## Decision fields\n- empty markers: tbd, [open], ...\n", encoding="utf-8"
            )
            (area / "decisions.md").write_text(
                "".join(
                    f"### 2026-11-0{n} D{n}\n- Observation date: 2026-12-01\n- Observed: {observed}\n\n"
                    for n, observed in enumerate(("TBD (soon)", "[open]; soon", "...", "(soon) works"), start=1)
                ),
                encoding="utf-8",
            )
            overdue = scan.scan_area(area, AS_OF)["decisions"]["overdue_date"]
        self.assertEqual(
            [d["item_id"] for d in overdue], ["dec:2026-11-01-d1", "dec:2026-11-02-d2", "dec:2026-11-03-d3"]
        )

    def test_a_policy_marker_matches_its_own_text(self) -> None:
        for marker in ("tbd .", "tbd.", "TBD", " tbd : ", "n/a ;", "..."):
            with self.subTest(marker=marker), tempfile.TemporaryDirectory() as td:
                area = Path(td)
                (area / "policies").mkdir()
                (area / "policies" / "retro.md").write_text(
                    f"## Decision fields\n- empty markers: {marker}\n", encoding="utf-8"
                )
                (area / "decisions.md").write_text(
                    f"### 2026-11-01 Sample\n- Observation date: 2026-12-01\n- Observed: {marker}\n\n"
                    f"### 2026-11-02 No date\n- Observation date: {marker}\n- Observed: (empty)\n",
                    encoding="utf-8",
                )
                result = scan.scan_area(area, AS_OF)
                self.assertEqual(
                    [d["item_id"] for d in result["decisions"]["overdue_date"]], ["dec:2026-11-01-sample"]
                )
                self.assertEqual(result["decisions"]["no_due_count"], 1)
                self.assertEqual(result["warnings"], [])

    def test_no_warning_before_the_due_date(self) -> None:
        for due in ("2027-02-01", "after the release", "none"):
            with self.subTest(due=due):
                self.assertEqual(self._scan_observed("none yet", due), (0, []))


class TestObservedTextBelowItsLabel(unittest.TestCase):
    def _is_open(self, below: str) -> bool:
        result = scan_decisions(f"### 2026-11-01 Sample\n- Observation date: 2026-12-01\n- Observed:\n{below}\n")
        self.assertEqual(result["decisions"]["total_entries"], 1)
        self.assertEqual(result["warnings"], [])
        return bool(result["decisions"]["overdue_date"])

    def test_text_of_the_same_list_item_is_the_observation(self) -> None:
        for below in (
            "Worked well.",
            " Worked well.",
            "**Worked** well.",
            "-5% errors",
            "#3 was closed by it.",
            "  Worked well.",
            "\tWorked well.",
            "\n  Worked well.",
            "\n\tWorked well.",
            "\n  - Worked well.",
        ):
            with self.subTest(below=below):
                self.assertFalse(self._is_open(below))

    def test_text_outside_the_list_item_is_not_the_observation(self) -> None:
        for below in (
            "",
            "\nWorked well.",
            "- Worked well.",
            "* Worked well.",
            "+ Worked well.",
            "1. Worked well.",
            "#### Notes",
            "> Quoted from the proposal.",
            "---",
            "* * *",
            "Observed:",
            "```\nexample\n```\nAn unrelated paragraph.",
            "<!-- note -->\nAn unrelated paragraph.",
            "- Related: a\nAn unrelated line.",
        ):
            with self.subTest(below=below):
                self.assertTrue(self._is_open(below))

    def test_every_line_up_to_a_blank_one_is_read(self) -> None:
        # The marker alone would leave the observation empty; the lines after it fill it.
        for below, is_open in (("none\nfailed in 10 runs", False), ("none\n\nfailed in 10 runs", True)):
            with self.subTest(below=below):
                decisions = f"### 2026-11-01 Sample\n- Observation date: 2026-12-01\n- Observed:\n{below}\n"
                self.assertEqual(bool(scan_decisions(decisions)["decisions"]["overdue_date"]), is_open)

    def test_a_field_right_below_ends_the_observation(self) -> None:
        for due in ("Observation date: 2026-12-01", "**Observation date:** 2026-12-01"):
            with self.subTest(due=due):
                (found,) = scan_decisions(f"### 2026-11-01 Sample\nObserved:\n{due}\n")["decisions"]["overdue_date"]
                self.assertEqual(found["effective_due_date"], "2026-12-01")


class TestDateInADueNote(unittest.TestCase):
    def test_only_the_primary_clause_gives_the_date(self) -> None:
        for due, expected in (
            ("After first release (decided 2026-11-01)", ("event_due", None)),
            ("After first release; decided 2026-11-01", ("event_due", None)),
            ("After first release\uff08decided 2026-11-01\uff09", ("event_due", None)),
            ("After first release\uff1b decided 2026-11-01", ("event_due", None)),
            ("none (superseded 2026-11-01)", ("no_due", None)),
            ("none; superseded 2026-11-01", ("no_due", None)),
            ("none\uff08superseded 2026-11-01\uff09", ("no_due", None)),
            ("2027-02-01 (extended from 2026-12-10)", ("upcoming", "2027-02-01")),
            ("2027-02-01\uff08extended from 2026-12-10\uff09", ("upcoming", "2027-02-01")),
            # Without a primary clause, the note is all there is.
            ("(2026-12-01)", ("overdue_date", "2026-12-01")),
            (" \uff082026-12-01\uff09", ("overdue_date", "2026-12-01")),
            ("(2027-02-01)", ("upcoming", "2027-02-01")),
        ):
            with self.subTest(due=due):
                self.assertEqual(scan._classify_due_text(due, AS_OF, {"(empty)", "-", "none", "pending"}), expected)

    def test_such_entries_take_no_place_in_the_overdue_batch(self) -> None:
        result = scan_decisions(
            "### 2026-11-01 Event\n- Observation date: After first release (decided 2026-11-01)\n- Observed: (empty)\n\n"
            "### 2026-11-02 None\n- Observation date: none (superseded 2026-11-01)\n- Observed: (empty)\n"
        )
        decisions = result["decisions"]
        self.assertEqual(decisions["overdue_date"], [])
        self.assertEqual([d["item_id"] for d in decisions["event_due"]], ["dec:2026-11-01-event"])
        self.assertEqual(decisions["no_due_count"], 1)
        self.assertEqual(result["warnings"], [])


class TestEntryParsing(unittest.TestCase):
    def test_split_entries(self) -> None:
        for text, expected in (
            ("", []),
            ("# Decisions\n\nNo entry yet.\n", []),
            ("### A\n### B \n", [("A", []), ("B", [])]),
            ("intro\n### A\none\n\n#### Notes\ntwo\n### B\nthree", [("A", ["one", "", "#### Notes", "two"]), ("B", ["three"])]),
            ("### A\r\none\r\n", [("A", ["one"])]),
            ("### A\n```\n### Example\n```\nlast\n", [("A", ["", "", "", "last"])]),
            ("###A\n ### B\n", []),
        ):
            with self.subTest(text=text):
                self.assertEqual(scan._split_entries(text, "### "), expected)

    def test_split_entries_at_a_configured_prefix(self) -> None:
        self.assertEqual(scan._split_entries("## A\n### Part\n* B\n", "## "), [("A", ["### Part", "* B"])])
        self.assertEqual(scan._split_entries("## A\n### Part\n* B\n", "* "), [("B", [])])

    def test_read_entry_fields(self) -> None:
        for lines, expected in (
            ([], ("", "")),
            (["Some text."], ("", "")),
            (["- Observation date: 2026-12-01"], ("2026-12-01", "")),
            (["- Observed: works", "- Observation date: 2026-12-01"], ("2026-12-01", "works")),
            (["- Observed: works", "  - in 10 runs", "", "  and later", "", "Other text."], ("", "works\nin 10 runs\nand later")),
            (["- Observed:", "", "Other text."], ("", "")),
            (["- Observation date: 2026-12-01", "- Observation date: 2027-02-01"], ("2027-02-01", "")),
        ):
            with self.subTest(lines=lines):
                self.assertEqual(scan._read_entry_fields(lines, scan.PolicyConfig()), expected)

    def test_read_entry_fields_with_configured_labels(self) -> None:
        cfg = scan.PolicyConfig(due_label="Due:", observed_label="Result:")
        lines = ["- Observation date: 2026-12-01", "- **Due**: 5 runs", "- Result: works"]
        self.assertEqual(scan._read_entry_fields(lines, cfg), ("5 runs", "works"))


class TestInvalidDueDate(unittest.TestCase):
    def _scan_due(self, due: str, observed: str = "(empty)") -> dict:
        return scan_decisions(f"### 2026-11-01 Sample\n- Observation date: {due}\n- Observed: {observed}\n")

    def test_it_is_reported_and_the_entry_waits_as_event_due(self) -> None:
        for due, date_text in (
            ("2026-11-31", "2026-11-31"),
            ("5 runs or 2026-13-01", "2026-13-01"),
            ("2026-02-29 (extended from 2026-01-31)", "2026-02-29"),
            ("(by 2026-11-31)", "2026-11-31"),
        ):
            with self.subTest(due=due):
                result = self._scan_due(due)
                self.assertEqual(
                    [(d["item_id"], d["effective_due_date"]) for d in result["decisions"]["event_due"]],
                    [("dec:2026-11-01-sample", None)],
                )
                self.assertEqual(result["decisions"]["overdue_date"], [])
                self.assertEqual(len(result["warnings"]), 1)
                self.assertIn("dec:2026-11-01-sample ", result["warnings"][0])
                self.assertIn(f"'{date_text}' in: '{due}'", result["warnings"][0])

    def test_valid_dates_and_closed_entries_are_not_reported(self) -> None:
        for due, observed in (
            ("2026-11-30", "(empty)"),
            ("2026-11-30 (extended from 2026-10-32)", "(empty)"),
            ("after the release", "(empty)"),
            ("after the release (by 2026-11-31)", "(empty)"),
            ("2026-11-31", "works"),
        ):
            with self.subTest(due=due, observed=observed):
                self.assertEqual(self._scan_due(due, observed)["warnings"], [])


if __name__ == "__main__":
    unittest.main()
