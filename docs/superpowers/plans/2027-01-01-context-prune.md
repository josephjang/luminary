# Context Note Pruning and Synthesis Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Add a user-approved `context-prune` skill (with optional visual synthesis, topic splitting, reference routing, and external archiving) alongside symmetric recall and minimal `record` updates so context notes stay human-useful and lean without breaking append-only recording.

**Architecture:** Everyday task runs continue appending facts under `## Timeline` via `skills/record/SKILL.md` (with an optional `reference` folder route for one-off user-world research records). A new dedicated skill (`skills/context-prune/SKILL.md` + `.claude/skills/context-prune/SKILL.md` + optional `templates/context-prune-policy.md`) drafts `## Current`, `## Open`, and `## References` above `## Timeline`, proposes topic splits, reference moves, optional visuals, and external archive moves under `<archive>/<rel>-archive.md`, and applies only user-approved edits in crash-safe, concurrent-safe order. `AGENTS.md` updates configuration, recall, and skill registration so read and write sides stay symmetric.

**Tech Stack:** Markdown skill procedures and templates, TOML configuration (`luminary.example.toml`), Python 3 stdlib (`unittest`, `tomllib`) for repository contract tests.

**Spec:** `docs/superpowers/specs/2027-01-01-context-prune-design.md` (with architecture figure `docs/superpowers/specs/figures/2027-01-01-context-prune-flow.svg`).

## Global Constraints

- Repository files stay in English and contain zero user-specific names, vault paths, personal rules, or records of need (records of need belong in `<area>/decisions.md`, never in repository proposals or plans).
- Structural headings matched by procedures stay fixed in English (`## Current`, `## Open`, `## References`, `## Timeline`, `## Archived Timeline`); note body content uses the user's configured `language`.
- Standard markdown and vault conventions only: write no Luminary-specific frontmatter keys, never write or edit `aliases`, and maintain no central `index.md`.
- Every skill procedure (`skills/<name>/SKILL.md`) and its Claude Code adapter (`.claude/skills/<name>/SKILL.md`) must carry the exact same `Use when ...` trigger sentence in their YAML `description`.
- Commit messages follow Conventional Commits (`type(scope): Subject`, imperative mood, <= 72 chars), explain why in the body, and carry no tool signature or co-author line.
- All existing repository tests (`python3 -m unittest discover -s tests`) must remain green after every task.

## Review Focus

1. **Concurrent `## Timeline` append during Approve wait:** Another session appends a new dated line to `## Timeline` between Stage 2 (`Analyze and draft`) snapshot and Stage 4 (`Apply`); Stage 4 must re-read immediately before editing and keep the newly arrived line verbatim at the end of `## Timeline` (pinned in Task 2 procedure + Task 4 contract test).
2. **Pre-existing user headings named `## Current`, `## Open`, or `## References` and manual edits between prune runs:** User-authored headings keep their original position and manual bullets inside synthesis sections carry forward unless explicitly superseded and highlighted in Stage 3 (`Approve`) (pinned in Task 2 procedure + Task 4 contract test).
3. **Basename collisions across folders in `<archive>`:** Two notes sharing a basename in different folders (e.g., `Projects/alpha/README.md` and `Projects/beta/README.md`) must archive to mirrored relative paths `<archive>/Projects/alpha/README-archive.md` and `<archive>/Projects/beta/README-archive.md` (pinned in Task 2 procedure + Task 4 contract test).
4. **Partial failure between archiving/splitting and shrinking source:** Source note `## Timeline` must never be shrunk until split targets, reference targets, approved visuals, and the archive file have been durably written (archive-before-shrink order, pinned in Task 2 procedure + Task 4 contract test).
5. **Existing `luminary.local.toml` missing optional `reference` or `archive` keys:** `record` must stay backwards-compatible (treat unset `reference` as disabled, never edit `luminary.local.toml` unasked) and `context-prune` must stop cleanly at preconditions (`outcome: blocked`) when `archive` is missing or empty (pinned in Task 2 & Task 3 + Task 4 contract test).

---

### Task 1: Write Change Proposal for `context-prune`

**Files:**
- Create: `docs/changes/2027-01-01-context-prune-skill.md`

**Interfaces:**
- Consumes: `docs/superpowers/specs/2027-01-01-context-prune-design.md`, `AGENTS.md` ("Changing this repository", "Adopting mechanisms and deriving principles").
- Produces: Formal change proposal referenced by `skills/context-prune/SKILL.md` and `AGENTS.md` (`docs/changes/2027-01-01-context-prune-skill.md`).

- [ ] **Step 1: Author `docs/changes/2027-01-01-context-prune-skill.md`**

Follow `https://github.com/josephjang/change-proposal` and the structure of recent proposals (`docs/changes/2026-12-03-para-context-notes.md`, `docs/changes/2026-12-31-work-intake-skill.md`). Include:
- `## Summary`: one concise paragraph introducing `context-prune`, optional `reference` and `archive` config keys, external archiving, optional policy-configured visuals, and symmetric recall.
- `## Problem`: append-only `## Timeline` degradation for human reading, mixed ongoing topics vs one-off reference research, recall noise, and the principles served (without naming any user-specific run or feedback record paths).
- `## Goals` and `## Non-Goals`: matching the spec verbatim in intent.
- `## Requirements`: numbered `R1` through `R10` covering configuration (`reference`, `archive`, auto-exclusion), pruned note structure (`## Current`, `## Open`, `## References`, user-prose protection, re-prune carry-forward), separate mirrored archive file convention, `context-prune` six-stage procedure and 100% line conservation, single-pass split synthesis/archiving and lightweight reference notes, optional policy-configured visuals, optional policy template, minimal `record` update (preserving "not general knowledge" and backwards compatibility when `reference` is unset), `AGENTS.md` recall/skills/context-notes updates and `templates/run.md` archive recall-miss tracking, and `README.md` updates.
- Metrics & Observation: observation window (2 weeks after merge or 5 `context-prune` runs, whichever comes first), line-conservation/user-prose zero-violation check, recall misses (`in a context note` vs `in an archive note` over-pruning signal), and approval/direct-use signal.
- `## Decisions`: `D1` through `D7` (dedicated skill vs extending `record`, external mirrored archive vs in-note archive or deletion, fixed English synthesis headings with configured-language body, carry-forward re-pruning and user-edit preservation, single-pass split+archive vs two-pass, backwards-compatible optional `reference` routing, policy-configured optional visuals) with explicit *Revisit when* conditions.
- `## Risks`, `## Verification`, `## References` (citing `docs/changes/2026-12-03-para-context-notes.md` and `docs/changes/2026-11-23-record-skill.md`).

- [ ] **Step 2: Verify proposal completeness and generality**

Run:
```bash
python3 - <<'EOF'
import re
from pathlib import Path
text = Path("docs/changes/2027-01-01-context-prune-skill.md").read_text(encoding="utf-8")
for heading in ["## Summary", "## Problem", "## Goals", "## Non-Goals", "## Requirements", "## Decisions", "## Risks", "## Verification", "## References"]:
    assert heading in text, f"Missing {heading}"
assert not re.search(r"[\uac00-\ud7a3]", text), "Non-English Hangul text in repo file"
assert not re.search(r"(/home/|C:\\\\Users\\\\|\b[0-9]{2}_[A-Z][a-z]+)", text), "Personal path leak in repo file"
print("Proposal OK")
EOF
```
Expected: `Proposal OK`

- [ ] **Step 3: Commit**

```bash
git add -- docs/changes/2027-01-01-context-prune-skill.md
git commit -m "docs(context-prune): Add change proposal for context-prune skill" -m "Document problem, requirements, metrics, decisions, and risks before adding the skill and updating record and AGENTS.md." -- docs/changes/2027-01-01-context-prune-skill.md
```

---

### Task 2: Create `context-prune` Skill Procedure, Claude Code Adapter, and Policy Template

**Files:**
- Create: `skills/context-prune/SKILL.md`
- Create: `.claude/skills/context-prune/SKILL.md`
- Create: `templates/context-prune-policy.md`

**Interfaces:**
- Consumes: `docs/changes/2027-01-01-context-prune-skill.md`, `skills/record/SKILL.md` (run record and `Record check:` contract), `luminary.example.toml` (`context`, `context_exclude`, `archive`, `reference`).
- Produces:
  - Procedure `skills/context-prune/SKILL.md` (automatically exposed at `.agents/skills/context-prune/SKILL.md` via `.agents/skills` symlink).
  - Claude Code adapter `.claude/skills/context-prune/SKILL.md` with matching `Use when ...` trigger sentence in `description`.
  - Optional policy template `templates/context-prune-policy.md` read from `<area>/policies/context-prune.md`.
  - Ledger contract in run record `Result`: `skill: context-prune` and 7-column markdown table `| Note | Actions | Kept | Archived | Split/Moved | Archive path | Outcome |`.

- [ ] **Step 1: Create `skills/context-prune/SKILL.md`**

Write the full, runtime-agnostic English procedure matching the exact conventions of `skills/record/SKILL.md` and `skills/work-intake/SKILL.md`:
- Frontmatter: `name: context-prune`, `description:` ending with a clear trigger sentence (`Use when the user asks to prune, clean up, split, summarize, or organize context notes, or asks which context notes need pruning.`), and `requires:`.
- Intro referencing `<area>/policies/context-prune.md` (optional, started from `templates/context-prune-policy.md`; built-in defaults when absent) and `docs/changes/2027-01-01-context-prune-skill.md`.
- `## Vocabulary`: define `context note`, `designated synthesis sections` (`## Current`, `## Open`, `## References`), `user-authored prose`, `archive file` (`<archive>/<rel-without-ext>-archive.md` with `## Archived Timeline`), `reference note`, `snapshot`, `disposition` (`keep`, `archive`, `split-context`, `move-reference`), and `visual proposal`.
- `## Preconditions`:
  1. Configuration, `self.md`, and `principles.md` read.
  2. `context` non-empty and `archive` non-empty in configuration; otherwise stop (`outcome: blocked`), name missing key, and never edit `luminary.local.toml`.
  3. Read optional `<area>/policies/context-prune.md` if present.
  4. Never target notes under `<area>`, `read_only`, `context_exclude`, `<archive>`, or `<reference>`.
- `## 1. Select`: accept user-named note(s), or scan `context` (excluding excluded paths and `## Protected notes`) for defaults (`timeline lines >= 20`, `file size >= 15 KB`, mixed distinct topics, or missing `## Current` on a long timeline), show compact candidate table, and ask the user to pick a bounded batch (1 to 3 notes).
- `## 2. Analyze and draft`:
  - Read each target note whole and record its exact `## Timeline` snapshot (including the last line).
  - Classify 100% of snapshot `## Timeline` lines into `keep` (recent keep window, default 7 days, unless superseded or split), `archive`, `split-context`, or `move-reference` (when `reference` is configured; note if unset).
  - Carry forward existing `## Current`, `## Open`, and `## References` bullets on re-prune (consulting `<archive>` only if a contradiction needs verification), preserve direct user edits unless explicitly superseded by a newer timeline entry (highlighting any modified/removed existing bullet in Stage 3), and preserve existing heading position if an unpruned note already has a user-authored heading with one of those names.
  - Support single-pass synthesis + archiving into `<archive>/<target-rel>-archive.md` for large `split-context` targets (with their own draft block and ledger row); keep `move-reference` targets lightweight (`# <Title>` + `## Timeline`, no archive file).
  - When policy `## Visuals` is configured and a diagram, graphic, or chart materially improves `## Current` comprehension over prose or a table, include a visual proposal (type, purpose, asset path under attachment folder, embed location), and propose updating or removing stale embedded visuals.
  - Explicitly label every unconfirmed agent recommendation as unconfirmed (in the configured `language`); trace every synthesized statement back to carried-forward synthesis or actual entries.
- `## 3. Approve`: Hard Gate — show complete draft per note (untouched user-prose confirmation, exact `## Current` / `## Open` / `## References`, visual proposals, splits, reference moves, archive path and line counts), ask for approval (supporting selective per-note/per-action approval), and write nothing without approval (including `Without a question tool` guidance: present draft in chat and stop without writing until the user replies).
- `## 4. Apply`: strict crash-safe & P11-safe order:
  1. Write approved `split-context` targets (create-only for new files; re-read before append for existing; if single-pass pruned, write target's archive before shrinking target), `move-reference` targets, and approved visuals (generate and verify using policy's configured visual skill/tool before embedding).
  2. Write `<archive>/<rel>-archive.md` (create-only for new; re-read before append under `## Archived Timeline` for existing, deduplicating exact matches) and verify write succeeded **before** editing the source note.
  3. Re-read source note immediately before editing; preserve any `## Timeline` lines appended after Stage 2 snapshot verbatim at the end of `## Timeline`; verify user-authored sections did not diverge irreconcilably (stop and ask if they did); insert/update only `## Current`, `## Open` (omit when empty), and `## References` (omit only when neither links nor archive exist) immediately above `## Timeline` (or in place if pre-existing), and remove only the approved archived/split/moved lines from `## Timeline`.
- `## 5. Record`: write run record with `skill: context-prune`, the 7-column ledger table (`Note | Actions | Kept | Archived | Split/Moved | Archive path | Outcome`), `Record check:`, and report every created/modified file marking new notes/folders as new.
- `## Invariants`: all 7 invariants (no write before approval, 100% line conservation, archive-before-shrink, concurrent-append preservation, user-prose protection, standard markdown/no bespoke keys or `aliases`, proposal/decision distinction).

- [ ] **Step 2: Create `.claude/skills/context-prune/SKILL.md`**

Create the thin Claude Code adapter matching `.claude/skills/record/SKILL.md` and `.claude/skills/work-intake/SKILL.md`:
- Identical `Use when ...` trigger sentence in `description`.
- Maps: scanning `context` (Glob/`find` excluding `<area>`, `read_only`, `context_exclude`, `<archive>`, `<reference>`, hidden folders), create-only `(set -C; : > "<path>")`, re-reading immediately before Edit/Write, `AskUserQuestion` (with chat-reply fallback when unavailable), invoking any visual skill named in `## Visuals`, and delegating run-record writing to `skills/record/SKILL.md`.

- [ ] **Step 3: Create `templates/context-prune-policy.md`**

Create the optional policy template following `templates/record-policy.md` style (English headings, comments explaining defaults):
- Frontmatter: `type: policy`, `skill: context-prune`, `updated: YYYY-MM-DD`.
- `## Thresholds`: `timeline lines: 20`, `file size KB: 15`, `recent keep days: 7`.
- `## Protected notes`: `- none`.
- `## Link style`: `wikilink` (or `markdown`).
- `## Visuals`: optional section (`attachment folder: none`, `format: svg`, `skill: none`) explaining that visuals are proposed only when configured and when a diagram, graphic, or chart improves comprehension over prose or a table.

- [ ] **Step 4: Verify skill files, symlink, and trigger parity**

Run:
```bash
python3 - <<'EOF'
import re
from pathlib import Path

proc = Path("skills/context-prune/SKILL.md").read_text(encoding="utf-8")
adap = Path(".claude/skills/context-prune/SKILL.md").read_text(encoding="utf-8")
link = Path(".agents/skills/context-prune/SKILL.md")
pol = Path("templates/context-prune-policy.md").read_text(encoding="utf-8")

assert link.exists() and link.read_text(encoding="utf-8") == proc, "Symlink mismatch"

def trigger_sentence(txt):
    m = re.search(r"Use when [^\n]+", txt)
    assert m, "Missing trigger sentence"
    return m.group(0).strip()

assert trigger_sentence(proc) == trigger_sentence(adap), "Trigger sentence mismatch"
for h in ["## Thresholds", "## Protected notes", "## Link style", "## Visuals"]:
    assert h in pol, f"Missing policy heading {h}"
for name, content in [("proc", proc), ("adap", adap), ("pol", pol)]:
    assert not re.search(r"[\uac00-\ud7a3]", content), f"Non-English text in {name}"
    assert not re.search(r"(/home/|C:\\\\Users\\\\|\b[0-9]{2}_[A-Z][a-z]+)", content), f"Personal path leak in {name}"
print("Skill + adapter + policy OK")
EOF
```
Expected: `Skill + adapter + policy OK`

- [ ] **Step 5: Commit**

```bash
git add -- skills/context-prune/SKILL.md .claude/skills/context-prune/SKILL.md templates/context-prune-policy.md
git commit -m "feat(context-prune): Add context-prune skill, adapter, and policy template" -m "Provide user-approved synthesis, topic splitting, reference routing, external archiving, and optional policy-configured visuals for context notes." -- skills/context-prune/SKILL.md .claude/skills/context-prune/SKILL.md templates/context-prune-policy.md
```

---

### Task 3: Update Configuration, `AGENTS.md`, `record`, `templates/run.md`, and `README.md`

**Files:**
- Modify: `luminary.example.toml`
- Modify: `AGENTS.md`
- Modify: `skills/record/SKILL.md`
- Modify: `.claude/skills/record/SKILL.md`
- Modify: `templates/run.md`
- Modify: `README.md`

**Interfaces:**
- Consumes: `skills/context-prune/SKILL.md`, `docs/changes/2027-01-01-context-prune-skill.md`.
- Produces: Synchronized configuration schema (`reference`, `archive`), symmetric recall rules in `AGENTS.md`, minimal hot-path `reference` filing rule in `record`, archive recall-miss phrasing in `templates/run.md`, and updated `README.md` Layout.

- [ ] **Step 1: Update `luminary.example.toml`**

Add optional `reference = ""` and `archive = ""` fields beside `context` and `context_exclude` with inline comments explaining that `reference` holds one-off research topic notes outside `context`, `archive` holds per-note archived timeline files for `context-prune`, and both are automatically excluded from `context` listing when set.

- [ ] **Step 2: Update `AGENTS.md`**

Make targeted edits to four sections:
1. **Configuration**: document optional `reference` and `archive`, add `<archive>` and `<reference>` (when set) to the list of folders always excluded from `context`, and state that missing `reference` or `archive` in an existing `luminary.local.toml` is treated as unset without rewriting the file unasked (noting `context-prune` requires `archive`).
2. **Every session (step 4 Recall)**: exclude `<archive>` and `<reference>` when listing `context`; when reading a matched context note, read user-authored top sections, `## Current`, `## Open`, `## References`, and active `## Timeline`, skipping files under `<archive>` by default; keep step 4's fallback search across `notes` (which still reaches `<reference>` and `<archive>` when needed).
3. **Context notes**: keep the rule that normal tasks only append to `## Timeline` and leave everything above it untouched, and state that `context-prune` (`skills/context-prune/SKILL.md`) is the dedicated user-approved procedure that updates `## Current`, `## Open`, and `## References`, splits topics, moves one-off research to `reference`, and moves older timeline lines to `archive`.
4. **Skills**: add `context-prune` (`docs/changes/2027-01-01-context-prune-skill.md`) to the list of existing skills.

- [ ] **Step 3: Update `skills/record/SKILL.md` and `.claude/skills/record/SKILL.md`**

Keep hot-path additions concise (no bloat):
1. Exclude `<archive>` and `<reference>` (when set) alongside `<area>`, `read_only`, `context_exclude`, and hidden folders whenever listing `context` (in both `skills/record/SKILL.md` and `.claude/skills/record/SKILL.md`).
2. In `skills/record/SKILL.md` Step 2 ("Search before absence"), note explicitly that searching `notes` includes `<archive>` and `<reference>`.
3. In `skills/record/SKILL.md` Step 4 ("File the facts"), keep Vocabulary ("not general knowledge") unchanged and add the one-off research rule: when a fact is a one-off user-world research record (what the user investigated, report links, or unconfirmed recommendations) belonging to no active project and with no ongoing area standard to maintain, file it into a fitting topic note under `reference` when `reference` is configured (append-only under `## Timeline`, create-only for new files, `filed` outcome, reported in the answer); when `reference` is unset or empty, keep existing `context` filing behavior unchanged.
4. In `skills/record/SKILL.md` Invariant 6, clarify that normal tasks never modify anything above `## Timeline`, while `skills/context-prune/SKILL.md` governs user-approved updates to `## Current`, `## Open`, and `## References`.
5. Keep the `Use when ...` trigger sentence identical between `skills/record/SKILL.md` and `.claude/skills/record/SKILL.md`.

- [ ] **Step 4: Update `templates/run.md` and `README.md`**

1. In `templates/run.md` (`## Corrections` comment): update recall-miss location phrasing to `in a context note, in an archive note, or elsewhere in the notes` so over-pruning recall misses are visibly distinguished.
2. In `README.md`: add `skills/context-prune/SKILL.md` and `templates/context-prune-policy.md` to the Layout table and add one sentence in "The practice in five lines" (item 2) noting periodic user-approved consolidation and archiving via `context-prune`.

- [ ] **Step 5: Verify TOML validity, trigger parity, and existing tests**

Run:
```bash
python3 -c 'import tomllib, pathlib; d = tomllib.loads(pathlib.Path("luminary.example.toml").read_text()); assert "reference" in d and "archive" in d; print("TOML OK:", sorted(d.keys()))' && python3 -m unittest discover -s tests
```
Expected: `TOML OK: [...]` and all existing unit tests PASS.

- [ ] **Step 6: Commit**

```bash
git add -- luminary.example.toml AGENTS.md skills/record/SKILL.md .claude/skills/record/SKILL.md templates/run.md README.md
git commit -m "feat(context-prune): Wire reference/archive config, recall, and record updates" -m "Add optional reference and archive keys, symmetric recall over synthesized sections, minimal reference routing in record, and archive recall-miss tracking." -- luminary.example.toml AGENTS.md skills/record/SKILL.md .claude/skills/record/SKILL.md templates/run.md README.md
```

---

### Task 4: Add Repository Contract Tests for `context-prune` and `Review Focus` Invariants

**Files:**
- Create: `tests/test_context_prune_contracts.py`

**Interfaces:**
- Consumes: `luminary.example.toml`, `AGENTS.md`, `README.md`, `templates/run.md`, `templates/context-prune-policy.md`, `skills/context-prune/SKILL.md`, `.claude/skills/context-prune/SKILL.md`, `skills/record/SKILL.md`, `.claude/skills/record/SKILL.md`, `docs/changes/2027-01-01-context-prune-skill.md`.
- Produces: Offline stdlib `unittest` suite run automatically by `python3 -m unittest discover -s tests`.

- [ ] **Step 1: Write `tests/test_context_prune_contracts.py`**

Implement focused `unittest.TestCase` tests covering every global constraint and all five Review Focus invariants:
- `test_example_toml_has_optional_reference_and_archive`: parses `luminary.example.toml` with `tomllib` and asserts `reference == ""` and `archive == ""`.
- `test_skill_and_adapter_trigger_parity_and_symlink`: asserts exact `Use when ...` trigger parity for both `context-prune` and `record`, and confirms `.agents/skills/context-prune/SKILL.md` resolves cleanly to `skills/context-prune/SKILL.md`.
- `test_context_prune_pins_all_five_review_focus_invariants`: asserts `skills/context-prune/SKILL.md` explicitly specifies:
  1. Concurrent-append preservation after Stage 2 (`Analyze and draft`) snapshot (`re-read` immediately before editing source in Stage 4 and preserve newly appended `## Timeline` lines);
  2. Carry-forward re-pruning and pre-existing user heading/edit preservation inside `## Current` / `## Open` / `## References`;
  3. Mirrored relative path archive naming (`-archive.md`) preventing basename collisions;
  4. Archive-before-shrink write order;
  5. Blocked precondition when `archive` is unset (and backwards compatibility in `skills/record/SKILL.md` when `reference` is unset).
- `test_policy_template_and_ledger_contract`: asserts `templates/context-prune-policy.md` has `## Thresholds`, `## Protected notes`, `## Link style`, and `## Visuals`, and `skills/context-prune/SKILL.md` specifies `skill: context-prune` and the 7-column ledger table.
- `test_recall_and_exclusion_symmetry`: asserts `AGENTS.md` and `skills/record/SKILL.md` exclude `<archive>` and `<reference>` from `context` listing, `AGENTS.md` reads `## Current`/`## Open`/`## References` + active `## Timeline`, and `templates/run.md` names `in an archive note` for over-pruning recall misses.
- `test_repository_files_have_no_user_specific_leaks`: scans all created/modified repo docs and skills for user-specific vault paths or personal markers.

- [ ] **Step 2: Run full test suite**

Run: `python3 -m unittest discover -s tests -v`
Expected: All existing tests + all new `test_context_prune_contracts` tests PASS with exit code 0.

- [ ] **Step 3: Commit**

```bash
git add -- tests/test_context_prune_contracts.py
git commit -m "test(context-prune): Add contract tests for context-prune and record docs" -m "Verify configuration keys, adapter trigger parity, five review-focus safety invariants, recall symmetry, and repository generality." -- tests/test_context_prune_contracts.py
```

---

### Task 5: Live Vault Rollout, Representative 3-Note Validation, and `<area>/self.md` Finalization (Outside Repository Git)

**Files (User's Vault and Local Config — Never Committed to Repository):**
- Configure: `<main-checkout>/luminary.local.toml` (only with user's explicit confirmation of `reference` and `archive` paths)
- Create (optional, on user approval): `<area>/policies/context-prune.md`
- Prune (via full `context-prune` draft -> user approval -> apply flow): three representative context notes in the user's vault (one mixed area/research note, one long-lived system/device note, and one large project note with existing user-authored prose above `## Timeline`)
- Finalize (on user approval): `<area>/self.md` (filling empty domain lines from existing vault context notes, removing provisional draft notice, staying <= 2 KB)
- Record: `<area>/decisions.md` adoption entry (with records of need, expected effects, and observation date) and run records under `<area>/runs/`

**Interfaces:**
- Consumes: Completed `skills/context-prune/SKILL.md`, `skills/record/SKILL.md`, and `templates/context-prune-policy.md` from Tasks 1–4.
- Produces: Live-verified pruned context notes, external archive files, configured policy, finalized `<area>/self.md`, `skill: context-prune` run ledger(s), and `<area>/decisions.md` entry.

- [ ] **Step 1: Confirm user's local `reference`, `archive`, and optional `policies/context-prune.md` settings**

Ask the user to confirm the exact folder paths for `reference` and `archive` in their `luminary.local.toml` and whether to create `<area>/policies/context-prune.md` (including `## Visuals` attachment folder and visual skill if desired). Apply only what the user approves.

- [ ] **Step 2: Run `context-prune` on the three representative context notes**

Execute `skills/context-prune/SKILL.md` end-to-end (Select -> Analyze and draft -> User Approval -> Crash-safe Apply -> Record with ledger) on:
1. Mixed area/research note (testing `split-context` with single-pass synthesis+archive + `move-reference` separation);
2. Long-lived system/device note (testing superseded-fact synthesis, optional visual proposal if warranted, and external archiving);
3. Large project note with pre-existing user-authored prose above `## Timeline` (testing strict user-prose protection + mirrored relative archive path).

Verify after apply: 100% line conservation across active/split/reference/archive files, zero edits to user-authored prose, valid wikilinks to archive and split notes, and complete `skill: context-prune` ledger + `Record check:`.

- [ ] **Step 3: Draft and finalize `<area>/self.md` and record adoption in `<area>/decisions.md`**

Propose concrete single-line entries for each empty domain in `<area>/self.md` grounded in the user's vault notes, remove provisional draft wording upon approval, verify `<area>/self.md` remains under 2 KB, and add the dated adoption entry (naming the records of need, expected effects, and observation date) to `<area>/decisions.md` after re-reading it immediately before writing (P11).
