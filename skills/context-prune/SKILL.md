---
name: context-prune
description: Consolidate, split, and archive context notes after user approval. Scans context notes or inspects named notes, drafts Current, Open, and References sections above Timeline without touching user-authored prose, proposes ongoing topic splits, one-off reference moves, optional policy-configured visuals, and external archive moves into mirrored per-note archive files, applies only approved edits in crash-safe and concurrent-safe order, and leaves a ledger in the run record. Use when the user asks to prune, clean up, split, summarize, or organize context notes, or asks which context notes need pruning.
requires: file tools that can read and write under the configured notes, a way to list and search markdown paths under notes, and a create-only file operation when creating new notes, archive files, or visual assets. A question tool is used when present (see "Without a question tool").
---
# context-prune: consolidate, split, and archive context notes

This is the procedure. It is the same for every user and names no runtime, folder name, visual tool, or personal rule. The optional user policy is at `<area>/policies/context-prune.md`, started from `templates/context-prune-policy.md`; when the policy note is missing, built-in defaults apply and optional visuals stay disabled. The state is in the run records (`skill: context-prune`). The reasons behind this shape are in `docs/changes/2027-01-01-context-prune-skill.md`.

Other sessions write to the same notes while this one works. Everyday tasks continue appending dated lines under `## Timeline` via `skills/record/SKILL.md`. This skill never modifies any note until the user approves a concrete draft, and always re-reads every touched file before applying changes.

A run has five stages: select, analyze and draft, approve, apply, record. Stop at the first precondition that fails and say which one.

## Vocabulary

- **Context note:** an ordinary markdown file under `context` outside the excluded paths (`<area>`, `read_only`, `context_exclude`, hidden folders, and when set `<archive>` and `<reference>`).
- **Designated synthesis sections:** the three fixed English headings `## Current`, `## Open`, and `## References` placed above `## Timeline`. Body text under them is written in the configured `language`. These are the only headings above `## Timeline` that `context-prune` may create or update, and only after user approval.
- **User-authored prose:** frontmatter, `# <Title>`, every paragraph, callout, table, or heading above `## Timeline` outside the designated synthesis sections, all non-bullet content inside a pre-existing designated heading, and any section below `## Timeline`. User-authored prose is strictly untouched.
- **Archive file:** the external per-note archive file at `<archive>/<relative-path-without-ext>-archive.md`, mirroring the active note's path relative to `notes` so identical basenames in different folders never collide. It holds `# <Title> Archive`, a backlink to the active note, and `## Archived Timeline`.
- **Reference note:** a plain markdown topic note under `reference` holding one-off user-world research pointers (`# <Title>` and `## Timeline`) that belong to no active project and maintain no ongoing area standard. Reference notes are not targets of `context-prune` and are not archived.
- **Snapshot:** the exact full content and `## Timeline` line list read in Stage 2 before drafting, used in Stage 4 to detect concurrent changes and preserve post-snapshot tail appends.
- **Disposition:** one of four outcomes assigned to every snapshot `## Timeline` line in Stage 2:
  - `keep`: stays in active `## Timeline` (for example within the recent keep window, default 7 days, unless superseded by a newer entry on the same subject or moved in a split).
  - `archive`: superseded by a newer entry or distilled into `## Current`, `## Open`, or `## References`; moves non-destructively to the note's archive file.
  - `split-context`: belongs to a distinct ongoing topic with a standard to maintain or active project scope; moves to a writable active `context` note (existing or newly created).
  - `move-reference`: one-off user-world research pointer with no ongoing standard; moves to a topic note under `reference` when configured and valid.
- **Visual proposal:** an optional diagram, graphic, or chart proposed for `## Current` when `## Visuals` is configured in the policy and a visual materially improves comprehension over prose or a table.

## Path-boundary validation

Before reading or writing any destination root, validate every configured destination path (`archive`, `reference` when set, and the policy's `## Visuals` attachment folder when configured):

- It must be a relative path strictly inside `notes` (not `.`, no `..` segments, not absolute).
- It must not equal or fall inside `read_only` or `<area>`.
- When both `archive` and `reference` are set, they must not overlap (neither equals or contains the other).
- Every `split-context` target must resolve to a writable path inside `context` outside `<area>`, `read_only`, `context_exclude`, `<archive>`, `<reference>`, and hidden folders.

## Preconditions

A run that stops here says why, writes a run record with `skill: context-prune` and `outcome: blocked`, and leaves no ledger table.

1. The configuration, `self.md`, and `principles.md` have been read, as in every session.
2. `context` is non-empty and `archive` is configured (non-empty) and passes path-boundary validation. If `context` or `archive` is missing, empty, or invalid, stop and tell the user which key must be set or fixed in `luminary.local.toml`. Never edit `luminary.local.toml` unasked.
3. Read `<area>/policies/context-prune.md` if it exists; otherwise use built-in defaults (`timeline lines: 20`, `file size KB: 15`, `recent keep days: 7`, `Protected notes: none`, `Link style: wikilink`, `Visuals: disabled`). If optional `reference` or `## Visuals` fails path-boundary validation, treat that optional feature as disabled and report the misconfiguration.
4. Reject any target note under `<area>`, `read_only`, `context_exclude`, `<archive>`, `<reference>`, or a hidden folder.

## 1. Select

- If the user named specific context note(s), target them directly after checking Precondition 4. If a named note has no `## Timeline` heading or zero timeline lines, report that it has no timeline entries to prune and make no edits to it.
- Otherwise, list all markdown paths under `context` (excluding `<area>`, `read_only`, `context_exclude`, `<archive>`, `<reference>`, and hidden folders) and inspect them against the policy or default thresholds:
  - `## Timeline` line count >= `timeline lines` (default `20`), or
  - file size >= `file size KB` (default `15`), or
  - mixed distinct topics inside one note, or
  - missing `## Current` on a long timeline.
  Skip notes listed under `## Protected notes` and notes with no `## Timeline` heading or zero timeline lines.
- Present a compact candidate table (path, size, timeline lines, signal) and ask the user which note(s) to draft in this run, recommending a bounded batch of 1 to 3 notes so drafts stay reviewable.
- **Without a question tool:** present the candidate table in chat, write a run record (`skill: context-prune`, `outcome: partial`, no ledger rows), and stop until the user names target note(s) in a follow-up turn.

## 2. Analyze and draft

For each selected target note:

1. **Read whole and snapshot:** Read the full note and record its exact snapshot (all text above `## Timeline`, every `## Timeline` line including the last line, and any sections below `## Timeline`).
2. **Account for 100% of snapshot `## Timeline` lines:** Assign every snapshot line exactly one disposition (`keep`, `archive`, `split-context`, or `move-reference`). Never drop a line without a disposition.
   - If `reference` is unset or invalid, do not assign `move-reference`; keep or archive in place and note in the draft that `reference` is not configured.
3. **Carry forward prior synthesis and preserve user edits:**
   - On a second or subsequent run on an already-pruned note, treat existing bullets in `## Current`, `## Open`, and `## References` as carried-forward approved state merged with new `## Timeline` lines, without reading `<archive>` by default (consult `<archive>` only if needed to resolve a contradiction).
   - Preserve direct user edits made inside `## Current`, `## Open`, or `## References` between runs unless a newer `## Timeline` entry explicitly supersedes them. Highlight any modification or removal of an existing synthesis bullet in Stage 3.
   - If an unpruned note already contains a user-authored heading named `## Current`, `## Open`, or `## References`, keep that heading in its existing position, preserve all non-bullet content inside it (paragraphs, `###` subheadings, tables, callouts) verbatim, and carry its existing bullets forward.
4. **Draft synthesis sections (in the configured `language`):**
   - `## Current`: concise bullets of current conclusions, active standards, and up-to-date state (newer facts supersede older ones; include ISO dates where freshness matters). For account, payment, subscription, or inventory context notes, retain active counterparty and service names in `## Current` so skills that search `context` alone (such as `email`) continue recognizing known counterparties after older timeline entries are archived.
   - `## Open`: unresolved questions, pending decisions, and unconfirmed agent recommendations. Explicitly label unconfirmed agent proposals as unconfirmed (never present them as confirmed user decisions). Omit `## Open` if empty.
   - `## References`: links to related reports, source notes, split sibling notes, and this note's archive file (when archived lines exist). For `wikilink` style, use vault-root-relative paths (`[[<archive>/<rel>-archive]]`, `[[<rel>]]`) so mirrored basenames stay unambiguous. Omit `## References` only when there are neither related links nor an archive file yet.
   - Every statement in `## Current` and `## Open` must trace back to carried-forward synthesis bullets or actual entries in the note (or `<archive>` when consulted); never invent facts.
5. **Single-pass synthesis and archiving for `split-context` targets:**
   - When `split-context` moves a large or superseded block of entries into a writable active `context` note, this run may also draft `## Current`, `## Open`, and `## References` for that split target and archive its superseded lines into `<archive>/<target-rel>-archive.md`. Give the split target its own draft block in Stage 3 and its own ledger row in Stage 5 so counts are never double-counted.
   - If the split target receiving single-pass synthesis is an *existing* context note, run the same Step 1 full read and snapshot on that target, highlight any changed/removed existing synthesis bullets in Stage 3, and state explicitly whether the target's prior timeline lines are kept or archived.
   - Notes under `reference` stay lightweight plain topic notes (`# <Title>` and `## Timeline` following neighboring frontmatter conventions) without synthesis sections or archive files.
6. **Optional visuals (`## Visuals`):**
   - Only when the policy's `## Visuals` section configures a valid attachment folder, format, and visual skill/tool, check whether a diagram, graphic, or chart would genuinely make `## Current` easier to understand than prose or a table.
   - Propose each new visual with its visual type, what it clarifies, a create-only versioned asset path (`<attachment folder>/YYYY-MM-DD-<slug>.<format>`), and its embed location in `## Current`.
   - When newer entries make an existing embedded visual stale, propose either updating it (writing a new create-only versioned asset path and updating the embed link) or removing only the embed link from `## Current` (never deleting the asset file on disk).

## 3. Approve (Hard Gate)

Present the concrete draft before touching any context, reference, archive, or visual file:

- Source note path and confirmation that all user-authored prose (and any sections below `## Timeline`) remain untouched.
- Full text of the proposed `## Current`, `## Open`, and `## References`, highlighting any change or removal of an existing synthesis bullet.
- Proposed visual additions, updates, or embed removals (if any), with asset paths.
- Proposed `split-context` targets (marking new files/folders as new, showing single-pass synthesis/archive details when applicable) and `move-reference` targets (marking new files/folders as new).
- Archive destination path (`<archive>/<rel>-archive.md`, or `-` when 0 lines are archived) and exact counts of snapshot lines kept vs archived vs split/moved.

Ask the user for explicit approval. The user may approve all, approve selectively (per note or per action, such as approving synthesis while declining a split or visual), request edits, or decline.

- If the user declines all edits for a note, write nothing for that note and record its ledger row with `Actions: none` and `Outcome: declined`.
- **Without a question tool:** present the complete draft in chat, write a run record (`skill: context-prune`, `outcome: partial`, ledger rows with `Outcome: awaiting-approval`), and stop without writing any target files. When the user replies in a follow-up turn, re-read and verify against the latest note state before applying.

## 4. Apply

Apply approved actions per note in strict crash-safe and concurrent-safe order:

0. **Pre-flight re-read (source and any existing single-pass split target):**
   - Immediately after Stage 3 approval and before writing any destination file, re-read the source note whole (and any existing `split-context` target receiving single-pass synthesis).
   - Compare against the Stage 2 snapshot. If anything other than pure tail appends to `## Timeline` changed (edits to user-authored prose, edits to `## Current`/`## Open`/`## References`, or modifications/deletions of snapshot `## Timeline` lines), stop without writing any destination or archive file, mark that note `Outcome: conflict`, and ask the user to re-draft against the updated note.
1. **Write split targets, reference targets, and approved visuals first:**
   - For a *new* `split-context` target receiving single-pass synthesis: if the create-only operation fails because another session created that path first, stop and ask the user to re-draft against the existing file (`Outcome: conflict`) rather than blindly appending or overwriting. Otherwise, if single-pass archiving is approved for that target, create and verify `<archive>/<target-rel>-archive.md` before writing the target's trimmed `## Timeline`.
   - For a *new* append-only `split-context` or `move-reference` target: create with a create-only operation following neighboring frontmatter conventions (no Luminary-specific keys, no routing `aliases`). On create-only collision, re-read and append moved lines under `## Timeline` (deduplicating exact matches).
   - For an *existing* append-only `split-context` or `move-reference` target: re-read immediately before appending moved lines under `## Timeline` (deduplicating exact matches). For an *existing* `split-context` target receiving single-pass synthesis, write its archive file (if any) first, then apply the Step 3 pre-edit re-read and update rules to it before shrinking the source note.
   - For each approved visual: generate the asset at the create-only versioned path inside the validated attachment folder using the policy's configured visual skill/tool, and verify it before embedding using the policy's `## Link style`. Never overwrite or delete existing asset files on disk. If the visual skill/tool is unavailable or fails verification, fall back cleanly: omit the embed, proceed with approved text edits, and report the visual failure in the answer and run record.
2. **Write the source note's archive file second (archive-before-shrink):**
   - If 0 lines are approved for `archive`, skip Step 2 (create no empty archive file) and record `Archive path: -`.
   - Otherwise, create `<archive>/<rel>-archive.md` using a create-only operation with `# <Title> Archive`, `Source: [[<rel>]]` (or markdown link per `## Link style`), and `## Archived Timeline` holding the approved archived lines verbatim.
   - If create-only fails because the archive file already exists, re-read it immediately: verify it belongs to this active note (stop and ask the user if an unrelated file occupies the path), then append the newly archived lines under `## Archived Timeline` (deduplicating exact matches).
   - Verify the archive write succeeded before touching the source note.
3. **Pre-edit re-read and update source note last:**
   - Re-read the source note immediately before editing.
   - Apply the same full-note divergence check as Step 0: if anything other than pure tail appends to `## Timeline` changed since Stage 2, stop without editing the source note, set run `outcome: partial` (ledger row `Outcome: conflict`), and report every already-written destination/archive path (a later retry deduplicates exact matches on append).
   - Otherwise:
     - Preserve every post-snapshot `## Timeline` line added by a concurrent session verbatim at the end of `## Timeline`.
     - Preserve all user-authored prose (including non-bullet content inside pre-existing synthesis headings and any sections below `## Timeline`) verbatim.
     - Insert or replace only the designated synthesis sections (`## Current`, `## Open` if non-empty, `## References` if non-empty), placing new sections immediately above `## Timeline` (or keeping pre-existing headings in place).
     - Remove only the approved `archive`, `split-context`, and `move-reference` lines from `## Timeline`.

## 5. Record

Write the run record following `skills/record/SKILL.md` with `skill: context-prune`.

- In `Result`, include the 7-column ledger table:
  ```markdown
  | Note | Actions | Kept | Archived | Split/Moved | Archive path | Outcome |
  |---|---|---|---|---|---|---|
  ```
  - `Actions`: comma-separated canonical tokens from `synthesize`, `split`, `move-ref`, `archive`, `visual` (or `none` when declined).
  - `Kept`: count of snapshot `## Timeline` lines kept; if concurrent post-snapshot lines were preserved in Stage 4 Step 3, write `<snapshot_kept> (+<concurrent> concurrent)` so `snapshot == snapshot_kept + Archived + Split/Moved` remains verifiable.
  - `Archive path`: vault-relative archive file path, or `-` when 0 lines were archived.
  - `Outcome`: one of `applied`, `partial`, `declined`, `awaiting-approval`, `conflict`.
  - Any `split-context` target that underwent single-pass synthesis/archiving gets its own ledger row.
- End `Result` with the `Record check:` line from `skills/record/SKILL.md`.
- In the answer to the user, report every created or modified file path (marking newly created notes, archive files, visual assets, and folders as new) and any visual fallback or conflict.

## Invariants

1. No context, reference, archive, or visual file is written before explicit user approval of the concrete Stage 3 draft.
2. 100% line conservation: every snapshot `## Timeline` line is accounted for as `keep`, `archive`, `split-context`, or `move-reference`; no line is silently deleted.
3. Archive-before-shrink: all approved split targets, reference targets, visual assets, and archive files are durably written and verified before any line is removed from the source note's `## Timeline`.
4. Pre-flight and pre-edit re-reads preserve post-snapshot concurrent `## Timeline` appends verbatim and stop on any non-tail divergence rather than overwriting concurrent edits.
5. User-authored prose (including custom headings, non-bullet content inside pre-existing synthesis headings, and sections below `## Timeline`) is strictly untouched.
6. Standard markdown only: no Luminary-specific frontmatter keys, no edits to `aliases`, no central index file, and no writes outside validated paths inside `notes` (never under `read_only` or `<area>`).
7. Unconfirmed agent recommendations remain explicitly labeled as unconfirmed in `## Current` and `## Open` until the user confirms them.
