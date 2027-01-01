"""Contract tests for the context-prune skill, configuration, and docs."""

from pathlib import Path
import re
import tomllib
import unittest


REPO_ROOT = Path(__file__).resolve().parent.parent


def _extract_trigger_sentence(markdown_text: str) -> str:
    """Return the 'Use when/at ...' sentence from a skill's YAML frontmatter."""
    frontmatter = re.match(r"^---\n(.*?)\n---\n", markdown_text, flags=re.S)
    if not frontmatter:
        raise AssertionError("Missing YAML frontmatter")
    match = re.search(r"(Use (?:when|at) [^\n]+)", frontmatter.group(1))
    if not match:
        raise AssertionError("Missing 'Use when/at ...' trigger sentence in description")
    return match.group(1).strip().strip('"').strip("'")


class ContextPruneContractsTest(unittest.TestCase):
    """Verify repository-level contracts for context-prune and record updates."""

    def test_example_toml_has_optional_reference_and_archive(self) -> None:
        config = tomllib.loads((REPO_ROOT / "luminary.example.toml").read_text(encoding="utf-8"))
        self.assertIn("reference", config)
        self.assertIn("archive", config)
        self.assertEqual(config["reference"], "")
        self.assertEqual(config["archive"], "")

    def test_skill_and_adapter_trigger_parity_and_symlink(self) -> None:
        for skill in ("context-prune", "record"):
            proc_path = REPO_ROOT / "skills" / skill / "SKILL.md"
            adap_path = REPO_ROOT / ".claude" / "skills" / skill / "SKILL.md"
            link_path = REPO_ROOT / ".agents" / "skills" / skill / "SKILL.md"

            proc_text = proc_path.read_text(encoding="utf-8")
            adap_text = adap_path.read_text(encoding="utf-8")

            self.assertEqual(
                _extract_trigger_sentence(proc_text),
                _extract_trigger_sentence(adap_text),
                f"Trigger sentence mismatch between procedure and adapter for {skill}",
            )
            self.assertTrue(link_path.exists(), f"Missing .agents/skills symlink for {skill}")
            self.assertEqual(link_path.read_text(encoding="utf-8"), proc_text)

    def test_context_prune_pins_safety_and_review_focus_invariants(self) -> None:
        proc = (REPO_ROOT / "skills" / "context-prune" / "SKILL.md").read_text(encoding="utf-8")

        # 1. Pre-flight + pre-edit re-reads and concurrent tail-append preservation
        self.assertIn("Pre-flight re-read", proc)
        self.assertIn("Pre-edit re-read", proc)
        self.assertIn("pure tail appends to `## Timeline`", proc)
        self.assertIn("post-snapshot `## Timeline` line", proc)

        # 2. Carry-forward re-pruning, pre-existing headings, and non-bullet user prose protection
        self.assertIn("carried-forward approved state", proc)
        self.assertIn("keep that heading in its existing position", proc)
        self.assertIn("preserve all non-bullet content inside it", proc)
        self.assertIn("sections below `## Timeline`", proc)

        # 3. Mirrored relative archive paths preventing basename collisions + root-relative wikilinks
        self.assertIn("<archive>/<relative-path-without-ext>-archive.md", proc)
        self.assertIn("[[<archive>/<rel>-archive]]", proc)

        # 4. Archive-before-shrink write order
        self.assertIn("archive-before-shrink", proc)
        self.assertIn("Verify the archive write succeeded before touching the source note", proc)

        # 5. Path-boundary validation and missing-archive blocked precondition
        self.assertIn("## Path-boundary validation", proc)
        self.assertIn("outcome: blocked", proc)
        self.assertIn("not `.`, no `..`", proc)

        # 6. Single-pass split safety (existing target snapshot + new target collision stop)
        self.assertIn("create-only operation fails because another session created that path first", proc)
        self.assertIn("existing* context note", proc)

    def test_policy_template_and_ledger_contract(self) -> None:
        policy = (REPO_ROOT / "templates" / "context-prune-policy.md").read_text(encoding="utf-8")
        proc = (REPO_ROOT / "skills" / "context-prune" / "SKILL.md").read_text(encoding="utf-8")

        for heading in ("## Thresholds", "## Protected notes", "## Link style", "## Visuals"):
            self.assertIn(heading, policy)

        self.assertIn("skill: context-prune", proc)
        self.assertIn(
            "| Note | Actions | Kept | Archived | Split/Moved | Archive path | Outcome |",
            proc,
        )
        for token in ("applied", "partial", "declined", "awaiting-approval", "conflict"):
            self.assertIn(f"`{token}`", proc)

    def test_recall_exclusion_and_record_backwards_compatibility(self) -> None:
        agents = (REPO_ROOT / "AGENTS.md").read_text(encoding="utf-8")
        record_proc = (REPO_ROOT / "skills" / "record" / "SKILL.md").read_text(encoding="utf-8")
        record_adap = (REPO_ROOT / ".claude" / "skills" / "record" / "SKILL.md").read_text(encoding="utf-8")
        run_tmpl = (REPO_ROOT / "templates" / "run.md").read_text(encoding="utf-8")
        readme = (REPO_ROOT / "README.md").read_text(encoding="utf-8")

        for doc_name, text in (
            ("AGENTS.md", agents),
            ("skills/record/SKILL.md", record_proc),
            (".claude/skills/record/SKILL.md", record_adap),
        ):
            self.assertIn("<archive>", text, f"Missing <archive> exclusion in {doc_name}")
            self.assertIn("<reference>", text, f"Missing <reference> exclusion in {doc_name}")

        self.assertIn("## Current", agents)
        self.assertIn("## Open", agents)
        self.assertIn("## References", agents)
        self.assertIn("`context-prune` (`docs/changes/2027-01-01-context-prune-skill.md`)", agents)
        self.assertIn("When `reference` is unset or invalid, keep existing `context` filing behavior unchanged", record_proc)
        self.assertIn("user-world research pointer", record_proc)
        self.assertIn("in an archive note", run_tmpl)
        self.assertIn("skills/context-prune/SKILL.md", readme)
        self.assertIn("templates/context-prune-policy.md", readme)

    def test_repository_files_have_no_user_specific_leaks(self) -> None:
        paths = [
            REPO_ROOT / "docs" / "changes" / "2027-01-01-context-prune-skill.md",
            REPO_ROOT / "docs" / "superpowers" / "specs" / "2027-01-01-context-prune-design.md",
            REPO_ROOT / "docs" / "superpowers" / "specs" / "figures" / "2027-01-01-context-prune-flow.svg",
            REPO_ROOT / "skills" / "context-prune" / "SKILL.md",
            REPO_ROOT / ".claude" / "skills" / "context-prune" / "SKILL.md",
            REPO_ROOT / "templates" / "context-prune-policy.md",
            REPO_ROOT / "luminary.example.toml",
            REPO_ROOT / "AGENTS.md",
            REPO_ROOT / "skills" / "record" / "SKILL.md",
            REPO_ROOT / ".claude" / "skills" / "record" / "SKILL.md",
            REPO_ROOT / "templates" / "run.md",
            REPO_ROOT / "README.md",
        ]
        for path in paths:
            text = path.read_text(encoding="utf-8")
            self.assertIsNone(
                re.search(r"[\uac00-\ud7a3]", text),
                f"Found non-English Hangul text in {path.relative_to(REPO_ROOT)}",
            )
            self.assertIsNone(
                re.search(r"(/home/[A-Za-z0-9._-]+|C:\\Users\\[A-Za-z0-9._-]+|\b[0-9]{2}_[A-Z][a-z]+)", text),
                f"Found user-specific path pattern in {path.relative_to(REPO_ROOT)}",
            )


if __name__ == "__main__":
    unittest.main()
