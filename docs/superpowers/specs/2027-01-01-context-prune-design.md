# Context Note Pruning and Synthesis Design

Date: 2027-01-01
Status: Ready for user approval (builder check incorporated)

## Intent and Why

Luminary stores learned facts as append-only dated lines under `## Timeline` in ordinary project and area markdown notes (`context`). That design avoids concurrent-session overwrite collisions and supports agent recall, but over time two failure modes emerge:

1. **Human utility degrades.** Long-lived context notes accumulate dozens or hundreds of chronological entries, including superseded states, mixed ongoing topics, and one-off reference research. When a user opens a context note directly in their notes app, they see a wall of chronological log lines instead of current conclusions, open questions, or links to full reports.
2. **Recall degrades.** Reading long append-only timelines consumes context, mixes outdated facts with current ones, and blurs the boundary between ongoing areas/projects (which maintain a standard over time) and one-off reference research.

This design introduces a dedicated, human-approved consolidation and pruning workflow (`context-prune`) alongside targeted updates to `record`, `AGENTS.md`, and configuration (`luminary.example.toml`) so that context notes serve both the user and the agent symmetrically: everyday recording remains fast and append-only, while periodic consolidation turns raw timeline logs into concise, topic-focused, readable notes without losing history.

## Goals

- Give pruned context notes a consistent, human-readable top view (`## Current`, `## Open`, `## References`) where newer facts supersede outdated ones and unconfirmed agent proposals are clearly distinguished from confirmed user decisions.
- Optionally add or update diagrams, graphics, or charts in `## Current` when a visual meaningfully improves human comprehension over prose or a table, using the visual tool and attachment folder configured in the user's policy.
- Support splitting mixed context notes into focused ongoing topic notes under `context`, and routing one-off reference research (no ongoing area or project standard) into topic notes under a configured `reference` folder outside `context`.
- Move superseded or already-synthesized `## Timeline` lines non-destructively into per-note archive files under a configured `archive` folder (outside `context` listing), keeping active context notes lean.
- Strictly preserve user-authored prose and custom sections above `## Timeline`; only designated synthesis sections are drafted and updated, and only after explicit user approval.
- Keep read and write paths symmetric: recall reads user prose, the synthesis sections, and the active `## Timeline`, consulting archive files only when searching for older history.
- Keep everyday `record` execution fast, lightweight, and append-only under `## Timeline`.
- Record every pruning run with a structured `skill: context-prune` ledger so effectiveness can be observed and measured.

## Non-Goals

- External memory databases, vector indexes, or a maintained central `index.md` file.
- Unsupervised or automatic background rewrites of context notes without user approval.
- Rewriting, reformatting, or summarizing user-authored prose sections outside the designated synthesis headings.
- Hardcoding any user-specific folder names, note titles, or personal rules in the repository.
- Modifying `<area>` system notes (`self.md`, `principles.md`, `decisions.md`, `runs/`, `feedback/`, `policies/`) or `read_only` paths inside `context-prune`.
- Building a dedicated Python scanner script in v1 (defer until prose scanning records friction).

## Anti-Goals

Even if the procedure runs without errors, this design fails if:

- Any `## Timeline` line appended by a concurrent session between draft generation and user approval is lost or overwritten.
- Any user-authored paragraph or custom heading above `## Timeline` is altered or deleted.
- Any `## Timeline` line is deleted instead of kept, split, moved to `reference`, or archived in the separate archive file.
- Archive files appear in the active `context` path listing or pollute everyday context-note matching.
- The hot-path `record` skill grows heavy enough to slow down every task, or Luminary-specific frontmatter keys or routing `aliases` are reintroduced.

## Constraints

- **Repository generality and language:** All repository files (procedures, adapters, templates, proposals, docs) stay in English and contain no user-specific names, paths, or personal rules. Note body content written by the agent uses the configured `language`; structural headings matched by procedures stay fixed in English (`## Current`, `## Open`, `## References`, `## Timeline`, `## Archived Timeline`).
- **Standard vault conventions:** Use only ordinary markdown headings and standard links. Do not write Luminary-specific frontmatter keys or modify `aliases`.
- **Concurrent-writer safety:** Normal tasks only append to `## Timeline`. `context-prune` re-reads every touched file immediately before writing, uses create-only operations for new files, and preserves concurrent appends.
- **Proposal vs decision separation:** Every unconfirmed agent recommendation or pending choice in `## Current` and `## Open` must be explicitly labeled as an unconfirmed proposal (in the configured language), never presented as a settled user decision.
- **Runtime independence:** The procedure lives in `skills/context-prune/SKILL.md` (exposed via `.agents/skills` symlink) with a thin Claude Code adapter in `.claude/skills/context-prune/SKILL.md`, keeping trigger sentences in `description` synchronized.
- **Change proposal requirement:** Implementation in the repository must carry `docs/changes/2027-01-01-context-prune-skill.md` written before or with the changes, including observation metrics and an observation date.

## Approaches Considered

### Approach 1 (Selected): Dedicated `context-prune` skill + targeted updates to `record`, `AGENTS.md`, and configuration

Add a new skill (`skills/context-prune/SKILL.md`, `.claude/skills/context-prune/SKILL.md`, optional `templates/context-prune-policy.md`) for human-approved synthesis, topic splitting, reference routing, and external archiving. Add optional `reference` and `archive` keys to `luminary.example.toml`, add a brief reference-routing boundary to `skills/record/SKILL.md`, and update `AGENTS.md` recall rules to read the synthesized top sections plus active `## Timeline`.

- **Trade-offs:** Keeps the every-task `record` procedure small and fast; gives pruning its own `skill: context-prune` ledger for observation and measurement; enforces clear preconditions, approval gate, and concurrency invariants. Adds one new skill, adapter, and optional policy template to maintain.

### Approach 2 (Rejected): Extend `record` with a prune mode + read-only scanner script

Embed consolidation and pruning instructions inside `skills/record/SKILL.md` and add a Python scan script to detect bloated notes.

- **Trade-offs:** Avoids adding a new skill directory, but `record` is read at the end of every task; bloating `record` increases token cost on every run. Because `record` is never a value of `skill:`, pruning runs would also lose a clean dedicated ledger for observation.

### Approach 3 (Rejected): Minimal prose conventions in `AGENTS.md` and `record` with ad-hoc conversational pruning

Document the `## Current` / `## Open` / `## References` headings and `reference`/`archive` folders, and perform pruning ad-hoc without a fixed multi-stage procedure or ledger.

- **Trade-offs:** Minimal repository diff, but without fixed draft-approval, line-conservation, archive-before-shrink, and concurrent-append invariants, pruning quality and safety would drift across sessions and leave no comparable ledger.

## Design Decisions

<img src="figures/2027-01-01-context-prune-flow.svg" width="960" alt="Architecture showing everyday append-only record and recall alongside user-approved context-prune synthesis, topic splitting, reference routing, and external archiving.">

### 1. Configuration (`luminary.example.toml` and `AGENTS.md`)

Add two optional string keys alongside `context` and `context_exclude`:

- `reference = ""` (optional): folder under `notes` holding topic-based reference notes for one-off research that has no ongoing area or project standard to maintain. When absent or empty, `record` and `context-prune` do not move items to a reference folder (and report when a one-off item has no configured `reference` folder).
- `archive = ""` (optional): folder under `notes` holding per-note archive files for pruned `## Timeline` entries. Required by `context-prune` (if absent or empty, `context-prune` stops at preconditions and tells the user to set `archive` in `luminary.local.toml`, without editing `luminary.local.toml` unasked).

Exclusion rule: `<area>`, `read_only`, `context_exclude`, hidden folders, and (when set) `<archive>` and `<reference>` are always excluded from the `context` path listing without needing to be repeated in `context_exclude`. When an existing `luminary.local.toml` omits `reference` or `archive`, the agent treats the missing key as unset and does not rewrite `luminary.local.toml` unasked.

### 2. Pruned Context Note Structure

A context note remains an ordinary markdown file. Its layout is:

```markdown
---
(existing vault frontmatter, untouched)
---
# <Title>

(Any user-authored prose or custom sections above `## Timeline` — strictly untouched)

## Current
- Concise, up-to-date conclusions, active standards, and current state (ISO dates where freshness matters; latest facts supersede older ones).

## Open
- Unresolved questions, pending choices, and unconfirmed agent proposals (explicitly labeled as unconfirmed proposals vs user-owned open questions).

## References
- Links to related reports, source notes, split topic notes, and this note's archive file (`[[<archive note>]]` or relative markdown link matching vault convention).

## Timeline
- Active, unarchived dated fact lines only (still append-only for `record`).
```

Rules for the designated sections:

- `## Current`, `## Open`, and `## References` are the **only** headings above `## Timeline` that `context-prune` may create or update, and only after user approval.
- Any other text, callouts, or headings above `## Timeline` belong exclusively to the user and are never edited, reordered, or deleted by `context-prune`.
- Insertion position: when adding the designated sections for the first time, place them immediately above `## Timeline` (below any existing user-authored prose/sections). If an unpruned note already contains a user-authored heading named `## Current`, `## Open`, or `## References`, keep that heading in its existing position and carry its existing bullets forward as prior state rather than moving or silently overwriting them (design call).
- Omit `## Open` if there are no open questions or unconfirmed proposals (do not write filler `- none` bullets in user-facing notes). Omit `## References` only if there are neither related links nor an archive file yet.
- Body text under all sections is written in the configured `language`; the four headings (`## Current`, `## Open`, `## References`, `## Timeline`) remain fixed in English to match existing Luminary heading conventions.

### 2a. Re-pruning and User Edits Inside Synthesis Sections (Design Call)

On a second or subsequent `context-prune` run on an already-pruned note:

- Existing bullets in `## Current`, `## Open`, and `## References` are treated as **carried-forward approved state**, merged with the new `## Timeline` lines without re-reading `<archive>` by default (consult `<archive>` only if a contradiction or missing provenance needs verification).
- Every statement in the newly drafted `## Current` and `## Open` must trace back either to carried-forward bullets from the existing synthesis sections or to entries in `## Timeline` (or `<archive>` when consulted).
- Direct user edits made inside `## Current`, `## Open`, or `## References` between runs (such as manual bullets not in `## Timeline`, or removing an unconfirmed-proposal label after deciding) are preserved by default unless a newer `## Timeline` entry explicitly supersedes them; any modification or removal of an existing synthesis bullet must be highlighted in the Stage 4 approval draft.

### 3. Separate Archive File Convention

- **Path mapping:** Mirror the active note's path relative to `notes` under `<archive>`, appending `-archive` before `.md`. Example: `Projects/alpha/README.md` archives to `<archive>/Projects/alpha/README-archive.md`. Mirroring prevents basename collisions (such as multiple `README.md` files across project folders).
- **Archive file layout:**
  ```markdown
  # <Title> Archive

  Source: [[<active note>]]

  ## Archived Timeline

  - <dated timeline lines moved here, preserving original dates, wording, and run record references>
  ```
- **Creation and append:** First archive uses a create-only operation; subsequent prune runs re-read the archive file immediately before appending newly archived lines under `## Archived Timeline` (deduplicating identical lines if already present).
- **Link back:** The active note's `## References` includes a link to its archive file so a user reading the active note can jump directly to full history.

### 4. `context-prune` Skill Procedure (`skills/context-prune/SKILL.md`)

A run takes either user-named context note(s) or scans `context` for candidates, and proceeds through six stages:

1. **Preconditions**
   - Configuration, `self.md`, and `principles.md` have been read.
   - `context` is non-empty and `archive` is configured (non-empty). If not, stop (`outcome: blocked`), state which key is missing, and do not modify `luminary.local.toml`.
   - Read optional `<area>/policies/context-prune.md` (started from `templates/context-prune-policy.md`) if present; otherwise use built-in defaults.
   - Reject any target note under `<area>`, `read_only`, `context_exclude`, `<archive>`, or `<reference>`.

2. **Select (Scan or Explicit Target)**
   - If the user named specific note(s), target them directly.
   - Otherwise, inspect markdown files under `context` (excluding excluded paths) for pruning signals: `## Timeline` line count at or above threshold (default: 20 lines), file size at or above threshold (default: 15 KB), mixed distinct topics in one note, or missing `## Current` on a long timeline. Skip notes listed under the policy's `## Protected notes`.
   - Present a concise candidate table (path, size, timeline lines, signal) and ask the user which note(s) to draft in this run (recommend a bounded batch of 1 to 3 notes so drafts stay reviewable).

3. **Analyze and Draft**
   - Read each selected note in full. Record a snapshot of the exact `## Timeline` lines read (including the last line) to detect concurrent appends before apply.
   - Account for **100% of snapshot `## Timeline` lines**, assigning each line one disposition:
     - `keep`: remains in active `## Timeline` (e.g., within the policy's recent keep window, default 7 days, unless superseded by a newer entry on the exact same subject or moved in a topic split).
     - `archive`: superseded by a newer entry or fully distilled into `## Current` / `## Open` / `## References`; moves to the note's separate archive file.
     - `split-context`: belongs to a distinct ongoing topic (with a standard to maintain or active project scope); moves to an existing or newly created context note under `context`.
     - `move-reference`: one-off reference research with no ongoing standard to maintain; moves to a topic note under `reference` (when `reference` is configured; if `reference` is unset, keep or archive in place and note that `reference` is not configured).
   - **Single-pass synthesis and archiving for split targets (design call):** When `split-context` moves a large or superseded block of entries into a new or existing target context note, the same `context-prune` run may also draft `## Current`, `## Open`, and `## References` for that split target and archive its superseded lines directly into the split target's own archive file (`<archive>/<target-rel>-archive.md`), rather than forcing an immediate second prune run. Such a split target receives its own row in the Stage 4 draft and Stage 6 ledger so `Split/Moved` (on the source row) and `Kept`/`Archived` (on the split target row) remain transparent and non-double-counted.
   - **Reference notes remain lightweight (design call):** Notes under `reference` hold one-off research pointers (links to reports, run records, and brief factual summaries) and are not targets of `context-prune`; `move-reference` writes them as plain topic notes (frontmatter matching neighboring notes, `# <Title>`, `## Timeline` with moved lines) without creating archive files for them.
   - Draft the proposed `## Current`, `## Open`, and `## References` for the source note (and any split context target where helpful). Preserve every user-authored section above `## Timeline` verbatim, and carry forward existing synthesis bullets per Section 2a.
   - **Optional visuals (diagrams, graphics, charts):** When the policy's `## Visuals` section is configured (naming a visual skill/tool and attachment folder) and a diagram, graphic, or chart would genuinely make `## Current` easier to understand than prose or a table (for example an architecture map, workflow, or comparative chart), include a visual proposal in the draft (type, what it shows, target asset path, and embed location). If an existing embedded visual in `## Current` has become stale due to newer timeline entries, propose updating or removing it.
   - Check that every unconfirmed agent recommendation is labeled as unconfirmed, and that every statement in `## Current` and `## Open` traces back to carried-forward synthesis bullets or the note's actual entries (no invented facts).

4. **Approve (Hard Gate)**
   - Present the concrete draft to the user before writing any note:
     - Target note path and confirmation that user-authored sections are untouched.
     - Full text of the proposed `## Current`, `## Open`, and `## References`.
     - Proposed visuals (if any): visual type, what it clarifies, asset path under the attachment folder, and any stale visual updates/removals.
     - Proposed splits (target paths, marking new files/folders as new, and line counts/summaries).
     - Proposed `reference` moves (target paths, marking new files as new, and line counts/summaries).
     - Archive destination path and summary of how many lines move to archive vs stay in active `## Timeline`.
   - Wait for explicit user approval. The user may approve all, approve selectively (per note or per action such as approving synthesis while declining a split or visual), request edits, or decline.
   - Without an approval (or if the user declines), write nothing to context, reference, archive, or visual asset paths and still record the run (`outcome: done` or `cancelled` as appropriate).

5. **Apply (Crash-Safe and Concurrent-Safe)**
   Apply approved actions per note in strict order:
   1. **Split, reference, and visual targets first:** For each approved `split-context` or `move-reference` destination, create new files with a create-only operation (following neighboring note frontmatter conventions, with no Luminary-specific keys or routing `aliases`; on create collision, re-read and append under `## Timeline`), or re-read existing files immediately before appending moved lines (deduplicating exact matches). If an approved `split-context` target also includes single-pass synthesis and archiving, write the target's own archive file (`<archive>/<target-rel>-archive.md`) before finalizing the target note's `## Current` / `## Open` / `## References` and trimmed `## Timeline`. For any approved visual, generate and visually verify the asset (using the policy's visual skill/tool) into the policy's attachment folder before embedding its link in `## Current`.
   2. **Archive file second (archive-before-shrink):** Create `<archive>/<rel>-archive.md` via create-only (or re-read if it exists) and append all approved `archive` lines under `## Archived Timeline` (deduplicating exact matches). Verify the write succeeded before editing the source note.
   3. **Source note last:** Re-read the source note immediately before editing. Compare its current `## Timeline` against the Stage 3 snapshot:
      - Any line added after the snapshot by a concurrent session is **preserved intact** at the end of `## Timeline` (never dropped or overwritten).
      - Verify user-authored sections above `## Timeline` have not diverged unexpectedly; if another writer edited the synthesis or user sections in a way that cannot be reconciled cleanly, stop and ask the user.
      - Insert or replace only `## Current`, `## Open`, and `## References` (above `## Timeline`, below user-authored prose), and remove only the approved archived/split/moved lines from `## Timeline`.

6. **Record and Ledger**
   - Follow `skills/record/SKILL.md` to write the run record with `skill: context-prune`.
   - Include a ledger table in `Result`:
     ```markdown
     | Note | Actions | Kept | Archived | Split/Moved | Archive path | Outcome |
     |---|---|---|---|---|---|---|
     ```
   - Report every created or modified file path in the answer, marking newly created notes and folders as new.

### 5. Optional Policy Template (`templates/context-prune-policy.md`)

When absent, built-in defaults apply. When created at `<area>/policies/context-prune.md`, the procedure reads:

- `## Thresholds`: `timeline lines` (default `20`), `file size KB` (default `15`), `recent keep days` (default `7`).
- `## Protected notes`: note paths never suggested by Scan (still prunable if explicitly named by the user).
- `## Link style`: `wikilink` (default) or `markdown`.
- `## Visuals` (optional): when present, names the attachment folder under `notes` for generated assets (e.g., `Files`), the preferred output format (default `svg`), and the visual skill or tool to invoke when a diagram, graphic, or chart improves comprehension over prose or a table. When omitted, `context-prune` does not propose generated visuals.

### 6. Targeted Updates to `record`, `AGENTS.md`, and `README.md`

- **`skills/record/SKILL.md` and `.claude/skills/record/SKILL.md`**:
  - Keep the hot-path change minimal (a few lines).
  - Exclude `<archive>` and `<reference>` (when set) from the `context` path list.
  - Keep `record`'s Vocabulary boundary unchanged: general knowledge is still not filed as a fact. What routes to `reference` is a user-world research record (what the user investigated, links to reports produced, or unconfirmed recommendations) that belongs to no active project and has no ongoing area standard to maintain (design call).
  - In Step 4 ("File the facts"), when `reference` is configured, file such one-off research records into a fitting topic note under `reference` (append-only under `## Timeline`, create-only for new files, reported in the answer with `filed` outcome). When `reference` is unset or empty, preserve backwards-compatible behavior: file under `context` as before without breaking existing setups (design call).
  - Step 2 ("Search before absence") continues searching all of `notes` (including `<archive>` and `<reference>`) so absence claims remain truthful.
  - Clarify in Invariant 6 that normal tasks leave everything above `## Timeline` untouched, while `context-prune` may update `## Current`, `## Open`, and `## References` only after user approval.
- **`AGENTS.md`**:
  - Configuration: document optional `reference` and `archive` keys and their automatic exclusion from `context`.
  - Every session step 4 (Recall):
    - List paths under `context` (excluding `<area>`, `read_only`, `context_exclude`, hidden folders, `<archive>`, and `<reference>`).
    - When reading a matched context note, read user-authored top sections, `## Current`, `## Open`, `## References`, and active `## Timeline`. Do not read files under `<archive>` during routine path-matched recall.
    - Step 4's fallback content search over `notes` still searches across `notes` (including `<reference>` and `<archive>`) when paths alone do not settle a name or older fact (design call).
  - Context notes and Skills: document `context-prune` and its change proposal.
- **`README.md`**: list `skills/context-prune/SKILL.md` and `templates/context-prune-policy.md` in Layout and mention periodic user-approved consolidation in the practice overview.

### 7. Verification and Observation Plan

- **Change proposal (`docs/changes/2027-01-01-context-prune-skill.md`):** Written before or with repo edits, naming metrics and observation window (e.g., 2 weeks or 5 `context-prune` runs, whichever comes first):
  - Number of context notes pruned, lines archived/split, and zero line-conservation or user-prose violations.
  - Recall misses (`in a context note` vs `elsewhere in the notes`, noting separately when a missed fact lived in `<archive>` as an over-pruning signal, design call) before vs after pruning.
  - User approval rate and whether pruned notes are actually read/referenced directly by the user without needing re-research.
- **Live rollout verification (outside the repository, in the user's vault):**
  - Configure `reference` and `archive` in `luminary.local.toml`.
  - Run `context-prune` through the full draft-approval-apply flow on three representative note types: (1) a mixed area/research note requiring both topic splitting and reference separation, (2) a long-lived device/system area note with many superseded versions, and (3) a large project note that already contains user-authored prose above `## Timeline`.
  - Separately draft and finalize `<area>/self.md` once the pruning workflow is in place.

## Left to the Builder

- Exact wording and section prose of `skills/context-prune/SKILL.md`, `.claude/skills/context-prune/SKILL.md`, `templates/context-prune-policy.md`, and `docs/changes/2027-01-01-context-prune-skill.md`, consistent with the style of existing skills (`skills/work-intake/SKILL.md`, `skills/record/SKILL.md`).
- Exact phrasing of the approval presentation format and question-tool integration (handling sessions with and without an interactive question tool cleanly, matching existing skills).
- Checking whether any existing repository tests (`tests/`) or lint rules need updates or new validation checks.
