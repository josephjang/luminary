# Change Proposal: Add the `context-prune` skill for user-approved consolidation, splitting, and archiving of context notes

## Summary

Luminary adds a ninth skill, `context-prune`, together with two optional configuration keys (`reference` and `archive`), a minimal reference-routing update to `record`, and symmetric recall updates in `AGENTS.md`. Everyday task runs keep appending dated lines under `## Timeline` via `record` without rewrite collisions, routing one-off user-world research records into topic notes under `reference` when configured. Periodically or on request, `context-prune` scans `context` notes, drafts structured synthesis sections (`## Current`, `## Open`, `## References`) immediately above `## Timeline` without touching user-authored prose, proposes topic splits, one-off reference moves, optional policy-configured visuals, and external archiving of superseded or distilled timeline lines into mirrored per-note files under `archive`, and applies only what the user approves in crash-safe, concurrent-safe order. `AGENTS.md` updates recall to read user-authored prose, the synthesis sections, and the active `## Timeline` while skipping `archive` during routine path-matched recall.

## Problem

`docs/changes/2026-12-03-para-context-notes.md` moved context storage to ordinary project and area markdown notes with append-only `## Timeline` sections and deferred maintained summaries until timelines grew hard to read (D4). Under sustained everyday recording, three problems appear.

- **Chronological logs degrade human usefulness.** Long-lived project and area notes accumulate dozens or hundreds of dated bullets, mixing current conclusions with superseded states and unresolved proposals. Opening a context note directly yields raw chronological log lines instead of a usable overview, open decisions, and links to full reports.
- **Ongoing topics and one-off research mix in broad area notes.** `record` has rules for creating a new note when none fits, but no procedure for splitting a context note once several distinct ongoing topics accumulate inside it, and no configured destination outside `context` for one-off user-world research records that maintain no ongoing standard over time.
- **Recall carries growing noise and token overhead.** Reading long append-only timelines from their end mixes stale entries with active state, while everyday `record` cannot safely rewrite whole notes without risking concurrent-session overwrites or altering user-written text above `## Timeline`.

This serves five principles: needs are recorded before adopting a mechanism; repository procedures stay generic and in English while user-specific paths and rules live in the notes; standard markdown and vault conventions replace bespoke keys and central indexes; write-side storage and read-side recall are designed together with the same structure; and shared notes are re-read immediately before writing while separating proposals from user decisions. The entry of `<area>/decisions.md` that adopts this skill names the records of its need.

## Goals

- Every pruned context note presents a concise, human-useful top view (`## Current`, `## Open`, `## References`) where newer facts supersede outdated ones and unconfirmed agent proposals stay clearly distinguished from confirmed user decisions.
- Mixed context notes can be split cleanly into focused ongoing topic notes under `context`, while one-off user-world research records with no ongoing standard are separated into lightweight topic notes under an optional `reference` folder outside `context`.
- Superseded or distilled `## Timeline` lines are moved non-destructively into mirrored per-note archive files under a configured `archive` folder, keeping active context notes lean without losing history.
- User-authored prose and custom headings above `## Timeline` remain strictly untouched; only designated synthesis headings are drafted and updated, and only after explicit user approval.
- Optionally, when the user's policy configures a visual skill and attachment folder, `context-prune` can propose and embed diagrams, graphics, or charts in `## Current` when a visual improves comprehension over prose or a table.
- Recall reads user-authored prose, the synthesis sections, and the active `## Timeline`, achieving read/write symmetry while keeping everyday `record` fast and append-only.
- Every pruning run leaves a structured ledger (`skill: context-prune`) in the run record for observation.

## Non-Goals

- **External memory databases, vector stores, or a maintained `index.md`.** Plain markdown files, on-demand path listing, and vault search remain the only storage and discovery mechanisms.
- **Unsupervised or automatic background rewrites.** Every edit, split, reference move, archive move, and visual addition requires explicit user approval of a concrete draft.
- **Editing user-authored prose.** Text and headings above `## Timeline` outside `## Current`, `## Open`, and `## References` are never altered, reordered, or summarized.
- **Hardcoding user folder names or visual tools in the repository.** Folder paths (`reference`, `archive`) live in `luminary.local.toml`, and optional visual tooling lives in `<area>/policies/context-prune.md`.
- **A dedicated scanner script in v1.** Candidate selection uses standard file listing and reading; a script waits until prose scanning records friction.
- **Modifying `<area>` system notes or `read_only` paths inside `context-prune`.** `self.md`, `principles.md`, `decisions.md`, `runs/`, `feedback/`, `policies/`, and `read_only` folders are never pruning targets.

## Requirements

- **R1: Optional configuration keys (`luminary.example.toml` and `AGENTS.md`).** Add two optional string keys beside `context` and `context_exclude`:
  - `reference`: folder under `notes` holding topic-based notes for one-off user-world research records that belong to no active project and maintain no ongoing area standard.
  - `archive`: folder under `notes` holding per-note archive files for pruned `## Timeline` entries. Required by `context-prune`.
  When set, both `<archive>` and `<reference>` are automatically excluded from the `context` path listing alongside `<area>`, `read_only`, `context_exclude`, and hidden folders. Each configured destination folder (`archive`, `reference`, and the policy's optional `## Visuals` attachment folder) must be a relative path strictly inside `notes` (not `.`, no `..`, not absolute), outside `read_only` and `<area>`, and `archive` and `reference` must not overlap (neither equals or contains the other). When `archive` is missing or invalid, `context-prune` stops at preconditions (`outcome: blocked`). When optional `reference` or `## Visuals` attachment folder is misconfigured, treat it as disabled and report the misconfiguration rather than writing there. When an existing `luminary.local.toml` omits `reference` or `archive`, the agent treats the missing key as unset and does not rewrite `luminary.local.toml` unasked.
- **R2: Pruned context note structure and user-prose protection.**
  - Designated synthesis headings above `## Timeline` are fixed in English: `## Current`, `## Open`, and `## References`. Body text under them uses the configured `language`.
  - No Luminary-specific frontmatter key is written, and `aliases` is never written or edited.
  - User-authored frontmatter, `# <Title>`, and all user-authored prose or custom headings above `## Timeline` stay strictly untouched. When adding synthesis headings for the first time, insert them immediately above `## Timeline` (below existing user-authored prose). If an unpruned note already contains a user-authored heading named `## Current`, `## Open`, or `## References`, keep it in place and carry its bullets forward rather than relocating or silently overwriting it.
  - Omit `## Open` when there are no unresolved questions or unconfirmed proposals. Omit `## References` only when there are neither related links nor an archive file yet.
  - On re-pruning an already-pruned note, treat existing `## Current`, `## Open`, and `## References` bullets as carried-forward approved state merged with new `## Timeline` entries without reading `<archive>` by default (consult `<archive>` only to resolve a contradiction). Preserve direct user edits inside those sections unless explicitly superseded by a newer `## Timeline` entry, and highlight any changed or removed existing bullet in the approval draft.
- **R3: External mirrored archive file convention.**
  - Archived `## Timeline` lines move to `<archive>/<relative-path-without-ext>-archive.md`, mirroring the active note's path relative to `notes` so identical basenames in different folders never collide.
  - Each archive file is plain markdown with `# <Title> Archive`, a backlink to the active note, and `## Archived Timeline` holding dated entries with their original dates, wording, and run-record references.
  - First creation uses a create-only operation; subsequent runs re-read the archive file immediately before appending newly archived lines (deduplicating exact matches). The active note's `## References` links to its archive file.
- **R4: `context-prune` procedure and adapter (`skills/context-prune/SKILL.md` and `.claude/skills/context-prune/SKILL.md`).**
  - Define preconditions (`context` non-empty, `archive` non-empty and valid per R1, optional policy read, forbidden target paths rejected; failed precondition stops with `outcome: blocked` and leaves no ledger) and five stages: `1. Select`, `2. Analyze and draft`, `3. Approve`, `4. Apply`, and `5. Record`.
  - Stage 1 (`Select`): accept user-named note(s) or scan `context` against policy/default thresholds (20 timeline lines, 15 KB file size, mixed distinct topics, or missing `## Current` on a long timeline), skipping `## Protected notes`, and ask the user to pick a bounded batch (1 to 3 notes). Without a question tool, present the candidate table in chat, write a run record with `outcome: partial` and no ledger rows, and stop until the user names target note(s) in a follow-up turn.
  - Stage 2 (`Analyze and draft`): read each target note whole and capture a snapshot of its exact `## Timeline` lines. Account for 100% of snapshot lines across four dispositions: `keep` (within recent keep window, default 7 days, unless superseded or split), `archive`, `split-context` (distinct ongoing topic routed strictly to a writable active `context` path outside `<area>`, `read_only`, `context_exclude`, `<archive>`, `<reference>`, and hidden folders), and `move-reference` (one-off research under `reference` when configured and valid per R1). Distinguish unconfirmed agent proposals from confirmed user decisions, and trace every statement in `## Current` and `## Open` to carried-forward synthesis or actual entries.
  - Stage 3 (`Approve`): hard gate before any write. Present untouched user-prose confirmation, exact proposed `## Current`/`## Open`/`## References`, visual proposals (if any), splits, reference moves (marking new files/folders as new), and archive path/counts. Support selective per-note/per-action approval. Without a question tool, present the draft in chat, write a run record with `outcome: partial` and ledger rows marked `awaiting-approval`, and stop without writing until the user replies; the follow-up reply runs a new turn that re-reads and verifies against the latest note state before applying.
  - Stage 4 (`Apply`): crash-safe and concurrent-safe write order:
    0. **Pre-flight re-read:** Immediately after Stage 3 approval and before writing any destination file, re-read the source note whole. If anything other than pure tail appends to `## Timeline` changed since the Stage 2 snapshot (including edits to user-authored prose, `## Current`/`## Open`/`## References`, or modifications/deletions of snapshot `## Timeline` lines), stop without writing any destination or archive file and ask the user to re-draft against the updated note.
    1. Write approved `split-context` targets, `move-reference` targets, and approved visuals first (create-only for new files; re-read before append for existing).
    2. Write `<archive>/<rel>-archive.md` second when one or more lines are approved for `archive` and verify success before editing the source note (archive-before-shrink). When 0 lines are approved for `archive`, skip Step 2 (create no empty archive file) and record `Archive path: -`.
    3. **Pre-edit re-read and update:** Re-read the source note immediately before editing. Apply the same full-note divergence check as Step 0: if anything other than pure tail appends to `## Timeline` changed since Stage 2, stop without editing the source note, mark the run `outcome: partial`, and report every already-written destination/archive path (a later retry deduplicates exact matches on append). Otherwise preserve verbatim every `## Timeline` line appended after the Stage 2 snapshot, update only the designated synthesis sections, and remove only the approved archived/split/moved lines from `## Timeline`.
  - Stage 5 (`Record`): write the run record via `skills/record/SKILL.md` with `skill: context-prune`, a 7-column ledger table (`Note | Actions | Kept | Archived | Split/Moved | Archive path | Outcome`) in `Result`, `Record check:`, and report every created or modified path in the answer (marking new files and folders). Canonical `Actions` tokens are comma-separated values from `synthesize`, `split`, `move-ref`, `archive`, `visual` (or `none` when declined); canonical `Outcome` tokens are `applied`, `partial`, `declined`, `awaiting-approval`, and `conflict`. When concurrent post-snapshot lines were preserved in Step 3, record `Kept` as `<snapshot_kept> (+<concurrent> concurrent)` so `snapshot == snapshot_kept + Archived + Split/Moved` remains verifiable.
  - `.claude/skills/context-prune/SKILL.md` maps runtime tools and carries the exact same `Use when ...` trigger sentence in `description`.
- **R5: Single-pass split pruning and lightweight reference notes.**
  - When `split-context` moves a large or superseded block of entries into a target context note, the same `context-prune` run may draft `## Current`/`## Open`/`## References` for that split target and archive its superseded lines into `<archive>/<target-rel>-archive.md` (written archive-before-shrink) so the user does not need an immediate second run. The split target receives its own draft block and its own ledger row so counts stay transparent and non-double-counted.
  - When a `split-context` target receiving single-pass synthesis is an *existing* context note, it must undergo the same Stage 2 full read and `## Timeline` snapshot, Stage 3 diff highlight of any modified/removed existing synthesis bullets (explicitly showing whether prior lines in that target are kept or archived), and Stage 4 pre-flight and pre-edit full-note re-reads as a source note.
  - When a `split-context` target receiving single-pass synthesis is a *new* file and create-only fails in Stage 4 step 1 because another session created that path first, stop and ask the user to re-draft against the existing file rather than blindly appending or overwriting it.
  - Notes under `reference` hold one-off research pointers (`# <Title>` + `## Timeline` following neighboring frontmatter conventions) and are not pruning targets or archived.
- **R6: Optional policy-configured visuals.**
  - When `<area>/policies/context-prune.md` configures `## Visuals` (attachment folder, format, visual skill/tool) and a diagram, graphic, or chart materially improves comprehension of `## Current` over prose or a table, Stage 2 proposes it (type, purpose, asset path, embed location), Stage 3 seeks explicit approval, and Stage 4 generates, visually verifies, and embeds it using the policy's `## Link style`. When newer timeline entries make an existing embedded visual stale, Stage 2 proposes updating or removing it.
- **R7: Optional policy template (`templates/context-prune-policy.md`).**
  - Optional policy note at `<area>/policies/context-prune.md` with `## Thresholds`, `## Protected notes`, `## Link style`, and optional `## Visuals`. Built-in defaults apply when absent.
- **R8: Minimal `record` updates (`skills/record/SKILL.md` and `.claude/skills/record/SKILL.md`).**
  - Exclude `<archive>` and `<reference>` (when set) from the `context` path list in both procedure and adapter.
  - Amend `record`'s Vocabulary to explicitly admit user-world research pointers (the topic the user investigated, links to reports produced, and unconfirmed agent recommendations) while continuing to exclude general knowledge and routine task actions. Keep one-off transactional events (purchases, refunds, shipments, one-time notices) routed to area notes under `context` so skills that search `context` alone keep finding them.
  - In Step 4 item 2, when filing one-off research pointers and `reference` is configured, list markdown paths under `<reference>` on demand (independently of whether `context` is `[]`) so existing topic notes under `reference` are discovered and reused rather than duplicated.
  - In Step 4 item 4, when `reference` is configured (and valid per R1), file one-off user-world research pointers that belong to no active project and maintain no ongoing area standard into a fitting topic note under `reference` (append-only under `## Timeline`, create-only for new files, `filed` outcome, reported in the answer). When `reference` is unset or invalid, keep existing `context` filing behavior unchanged for backwards compatibility.
  - Extend Step 4 item 5 to forbid filing under `<archive>`, and enforce `read_only`/`<area>` write guards on `<reference>` as well.
  - Keep Step 2 ("Search before absence") searching all of `notes`, including `<archive>` and `<reference>`.
  - Clarify in Invariant 6 that normal tasks leave everything above `## Timeline` untouched, while `skills/context-prune/SKILL.md` governs user-approved updates to `## Current`, `## Open`, and `## References`.
- **R9: Symmetric recall and run-record recall-miss tracking (`AGENTS.md`, `templates/run.md`).**
  - Update `AGENTS.md` Configuration, Every session step 4 (read user-authored top prose, `## Current`, `## Open`, `## References`, and active `## Timeline`; skip `<archive>` during routine path-matched recall while keeping full-`notes` fallback search), Context notes, and Skills list.
  - Update `templates/run.md` (`Corrections`) recall-miss locations to `in a context note, in an archive note, or elsewhere in the notes` so over-pruning is directly measurable.
- **R10: `README.md` and contract tests.**
  - List `skills/context-prune/SKILL.md` and `templates/context-prune-policy.md` in `README.md` Layout and note periodic user-approved consolidation in the practice overview.
  - Add stdlib `unittest` contract tests in `tests/test_context_prune_contracts.py` verifying configuration keys, adapter trigger parity, symlink resolution, key invariants, and repository generality.
- **Metric:** line-conservation and user-prose violations across `context-prune` runs (target: 0).
- **Metric:** recall misses (`in a context note` and `in an archive note` over-pruning signal) before vs after pruning, counted from run records.
- **Metric:** approval rate of `context-prune` drafts and direct user reference to pruned notes without repeating prior research.
- **Observation:** two weeks after merge, or after five `context-prune` runs, whichever comes first, the user's decision record gets the observed effect.

## Decisions

- **D1: Dedicated `context-prune` skill instead of extending `record`.** Overloading `record` would inflate a hot-path procedure read on every task and lose a dedicated `skill:` ledger (`record` is never a value of `skill:`). Separating periodic user-approved consolidation keeps everyday recording fast and collision-free while making pruning runs directly observable.
  - *Revisit when* users consistently expect pruning to happen inline during normal `record` steps rather than as a dedicated pass.
- **D2: External mirrored archive files instead of deleting lines or keeping `## Archive` inside active notes.** Deleting distilled lines risks losing subtle nuance outside `runs/`; keeping an in-note `## Archive` leaves long-lived notes heavy in editors and full-file reads. Mirroring the note's relative path under `<archive>` (`<archive>/<rel>-archive.md`) keeps active notes lean, prevents basename collisions across folders, preserves 100% of timeline lines non-destructively, and keeps history one link away.
  - *Revisit when* users report friction following links to separate archive files or archive recall misses occur twice.
- **D3: Fixed English synthesis headings (`## Current`, `## Open`, `## References`) with configured-language bodies.** Matches existing Luminary conventions (`## Timeline`, `templates/run.md`, `templates/record-policy.md`) so procedures locate synthesis sections unambiguously across all languages without bespoke frontmatter keys.
  - *Revisit when* non-English users reject English structural headings in their own context notes.
- **D4: Carry-forward re-pruning and explicit preservation of user edits inside synthesis sections.** Re-reading `<archive>` on every subsequent prune run defeats the context savings of external archiving. Treating existing `## Current`/`## Open`/`## References` as carried-forward approved state and highlighting any change to existing bullets in Stage 3 preserves manual user edits while keeping provenance traceable.
  - *Revisit when* carry-forward synthesis drifts from archived facts in two runs.
- **D5: Single-pass synthesis and archiving for `split-context` targets.** Leaving dozens of superseded lines raw in a newly split topic note forces an immediate second prune run. Allowing one run to synthesize the split target and archive its superseded entries into the target's own archive file (reported as its own ledger row) completes topic reorganization in one review cycle.
  - *Revisit when* single-pass split drafts grow too large to review comfortably in one approval step.
- **D6: Optional `reference` routing with backwards-compatible fallback.** Existing `luminary.local.toml` files lack `reference` and `archive`. Treating unset `reference` as disabled preserves current `record` behavior without breaking existing setups or rewriting local config unasked, while keeping `record`'s "not general knowledge" boundary intact.
  - *Revisit when* unconfigured `reference` repeatedly causes one-off research pollution across new setups.
- **D7: Optional visuals configured via policy, not hardcoded in the repository.** Visual skills and attachment folders differ per user and vault. Putting `## Visuals` in `templates/context-prune-policy.md` keeps the repository portable while letting users opt into diagrams, graphics, or charts when visuals improve comprehension over prose or tables.
  - *Revisit when* a built-in visual check or standard export helper shows repeated need across runs.

## Risks

- **Over-pruning hides a still-useful detail in `<archive>`.** Mitigated by requiring explicit user approval of every archived batch in Stage 3, keeping full-`notes` fallback search reaching `<archive>`, linking the archive file from `## References`, and tracking `in an archive note` recall misses in `templates/run.md`.
- **Concurrent session appends to `## Timeline` while the user reviews a Stage 3 draft.** Mitigated by Stage 2 snapshotting `## Timeline` and Stage 4 re-reading immediately before editing to preserve every post-snapshot line verbatim.
- **Partial write failure leaves duplicate or missing lines.** Mitigated by archive-before-shrink write order (destinations written and verified before source lines are removed) and exact-line deduplication on append.
- **Drafts become too long to review carefully.** Mitigated by bounding Scan batches to 1 to 3 notes per run and supporting selective per-note/per-action approval.
- **Optional visual generation slows down routine pruning.** Mitigated by making `## Visuals` opt-in through the policy and requiring that a visual meaningfully improve comprehension over prose or a table before proposing one.

## Verification

- Offline repository unit and contract tests (`python3 -B -m unittest discover -s tests -v`) and whitespace/diff check (`git diff --check HEAD`).
- Live verification (outside the repository, in the user's vault after rollout) on three representative context note types: a mixed area/research note, a long-lived system/device note, and a large project note with pre-existing user-authored prose above `## Timeline`.

## References

- Change proposal format: <https://github.com/josephjang/change-proposal>
- `docs/superpowers/specs/2027-01-01-context-prune-design.md`: design specification and architecture diagram (`docs/superpowers/specs/figures/2027-01-01-context-prune-flow.svg`).
- `docs/changes/2026-12-03-para-context-notes.md`: PARA context-note structure whose D4 revisit condition this proposal addresses while preserving its append-only `## Timeline` for everyday `record` runs and its zero-bespoke-metadata principle.
- `docs/changes/2026-11-23-record-skill.md`: write-time safety checks (`record`) preserved and reused by `context-prune`.
