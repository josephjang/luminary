# Change Proposal: Use the user's folder structure as context notes instead of hubs

## Summary

Luminary drops the bespoke hub mechanism (`hub` frontmatter, `aliases` routing, `templates/hub.md`, and asking before creating a note or adding an alias) and uses the user's own project and area folders directly, such as the Projects and Areas folders of a PARA vault. Two configuration fields name which folders hold ongoing context (`context`) and which paths inside them are left out (`context_exclude`, such as daily notes). At recall, a task lists the markdown paths under `context`, reads the notes the request touches, and searches `notes` for anything the paths alone do not show. At record time, facts are appended under `## Timeline` in the fitting context note without a prior question and without touching `aliases`; when no note fits an ongoing subject, a plain note is created in the fitting folder and reported in the answer. This replaces R1, R3, R4, R5, R6, D1 and D4 of `docs/changes/2026-11-23-file-facts.md`, while keeping its append-only `## Timeline` (D7) and on-the-fly listing with no stored index (D2).

## Problem

`docs/changes/2026-11-23-file-facts.md` marked a note as a hub with two frontmatter keys (`hub` and `aliases`), routed facts by matching a subject's name against titles and `aliases`, and required the user's answer before creating a hub or adding an alias. Across 133 runs in the author's vault (106 with a `Facts` section, 39 filing 83 lines into 16 hubs, 86 timeline lines in all), four problems appeared.

- **Non-standard metadata and alias bloat.** Obsidian and the author's own vault guide define `aliases` as other names or abbreviations for a note's title. Because filing matched only titles and `aliases`, a hub for payments was asked about in five runs after it was created and accumulated eleven merchant and product names in `aliases`, none of them another name for the note. Group hubs for online accounts, acquaintances, vehicles and games used `aliases` the same way. Decision D1 of `docs/changes/2026-11-23-file-facts.md` named repeated questions on facts of one kind as the condition for revisiting it.
- **Unnecessary prompts to mirror structure the vault already has.** Every new subject paused the task to ask whether to create a hub and where. Yet the author's vault already organizes ongoing work and life under PARA (`Projects` and `Areas`, separate from `Inbox`, `Sources` and `Permanent Notes`). Excluding daily logs, the agent's own area and a read-only folder, `Projects` holds three project folders and `Areas` holds five area folders with seventeen notes in total. One hub was created on a question with no facts to file and still holds zero lines.
- **Existing project and area notes stayed invisible.** Because recall listed only files carrying a `hub:` line, ordinary notes already living in `Projects` and `Areas` (project design notes, an organization note, a wardrobe inventory note) were skipped by the hub list until a separate hub file was created beside them.
- **Bespoke conventions where standard ones suffice.** Twice during the review of hubs, the author chose established conventions of the vault and tools over Luminary-specific ones, adopting a principle that note layout, metadata and file operations follow standard conventions unless standard ones demonstrably fail.

Meanwhile, no run record shows a task misreading current state from `## Timeline` (at most sixteen lines in one hub), and none of the sixteen hubs holds user-written prose above `## Timeline` (the one note with body text above it was an earlier agent draft). A maintained summary section therefore has no recorded need.

## Goals

- A user's existing project and area notes are visible to recall as they are, with no Luminary-specific frontmatter key.
- `aliases` stays untouched by the agent and keeps its standard meaning in note tools.
- Facts are filed into existing or new context notes without interrupting the user for routing, while every write and new file is reported in the answer so it can be undone or moved.
- What was filed without `aliases` is still found reliably by recall and by skills that check known subscriptions, orders and accounts.
- Sensitive details, `ask-first` sources, `Not recorded` subjects, `read_only` paths and concurrent writers stay as safe as before.

## Non-Goals

- **Maintained state summaries or full-note rewrites.** No record shows a task misreading `## Timeline`. Facts continue to be written only by appending dated lines under `## Timeline`, leaving everything above it to the user and avoiding concurrent rewrite collisions.
- **Hardcoding PARA folder names in the repository.** Folder names belong to the user's configuration; the procedure works with any folder names the user configures.
- **A stored index file or database.** Listing file paths under `context` and searching `notes` on demand needs nothing stored that can go stale or collide across sessions.
- **Moving or reorganizing the user's folders.** Existing notes stay where they are. Cleaning `hub` keys and non-synonym `aliases` out of existing notes is a vault migration done on the user's word, not by the procedure on its own.
- **Periodic lint or cross-note link graphs.** Neither has a recorded need.

## Requirements

- **R1: Configuration.** `luminary.example.toml` and `AGENTS.md` ("Configuration") define two list fields alongside `notes`, `area` and `read_only`:
  - `context`: folders under `notes` whose markdown notes hold the user's active projects and ongoing areas (for example `["Projects", "Areas"]`, or `["."]` when the whole `notes` root is small).
  - `context_exclude`: folders under `context` left out of the context listing and never chosen when filing facts (for example a daily-notes folder). `<area>`, `read_only`, and hidden folders (names starting with `.`) are always excluded without being listed here.
  When either key is absent from an existing `luminary.local.toml`, the agent tells the user and treats the missing key as `[]` until it is set; it does not rewrite `luminary.local.toml` unasked.
- **R2: Context notes.** A context note is any markdown file under `context` outside the excluded paths. `templates/hub.md` is deleted. No `hub` frontmatter key is required or written, and the agent never writes or edits `aliases` when filing facts. Everything in a note above `## Timeline` belongs to the user and is changed only on the user's answer. Facts are written only by appending `- <date> <statement> (<run record name>, <source id>)` at the end of the `## Timeline` section; when an existing target note has no `## Timeline` heading yet, the heading is appended at the end of the note when its first fact is filed.
- **R3: Context list and recall.** `AGENTS.md` ("Every session" step 4) replaces the hub list with three steps before acting on a request:
  1. list the markdown paths under `context` (excluding `<area>`, `read_only`, `context_exclude` and hidden folders); when `context` is `[]`, this list is empty;
  2. read the context notes the request touches, matched by folder or file name (in a project folder with many files, read its overview note first and then the files the request touches), reading a long `## Timeline` from its end;
  3. search `notes` for what the paths alone do not settle, including any specific name in the request that no file path matches.
  The run record's Recall names the context notes read, the searches run at write time, and under "Looked for and did not find" what was missing and each subject of the request that no note covered.
- **R4: Filing without routing prompts.** `skills/record/SKILL.md` step 4 ("File the facts") files the draft's facts and any earlier `pending` facts as follows:
  1. Drop each fact whose subject is on the policy's `Not recorded` list (`not recorded`).
  2. List `context` now. When `context` is `[]` and no target note can be identified without it, mark ordinary facts `skipped: no context`.
  3. Match each fact to an existing context note by folder, file name, and what the note covers (reading or searching under `context` when paths alone leave two notes plausible, such as a payments note and an accounts note). When the fact is not marked `ask-first` and has no undecided sensitive detail, re-read the chosen note immediately before writing and append the line under `## Timeline` unless the same source id and statement are already present (`filed`).
  4. When no existing context note fits:
     - a one-off event (a single purchase, refund, shipment, or one-time notice) goes into an existing or newly created area note for that kind of event rather than a separate file per merchant or sender;
     - a fact about an ongoing subject (a person, a device, a vehicle, a project, an ongoing area of responsibility) gets a new note in the fitting folder under `context`, or in a new subfolder under `context` when no existing folder fits.
     Create a new note with a create-only operation, following the frontmatter conventions of neighbouring notes in that folder (or the vault's note template when present), `# <title>`, and `## Timeline` with the fact line, without `hub` or routing `aliases`. If another session created the same path first, re-read that note and append under its `## Timeline` instead of taking a numeric suffix (`filed`).
  5. A path under `read_only`, `<area>` or `context_exclude` is never written (`skipped: read-only` for `read_only`).
- **R5: Ask-first, sensitive details, and reversals.** Only a fact marked `ask-first` by its skill (such as a mail thread whose row has `into notes: none`) or a fact carrying a detail neither kept nor forbidden by the sensitivity rules asks the user before writing. Without a question tool, or on `later`, it stays `pending` and is picked up by the next run that has a question tool. A subject is added to `Not recorded` (re-reading `<area>/policies/record.md` just before) when the user answers `not recorded` to such a question, or when the user tells the agent to drop a subject after a filing was reported; in the latter case the appended line is also removed (and a note created for that line alone in the reported run is deleted on the user's word).
- **R6: Reporting in the answer.** Every task that files one or more facts states in its answer each fact filed and the note path written, marking any note or folder created in this run as new.
- **R7: Policy template.** `templates/record-policy.md` keeps `## Not recorded` and `## Never written` and removes `## New hubs`. Existing policy notes that still carry `## New hubs` remain valid and that section is ignored.
- **R8: Skills and adapters.**
  - `skills/email/SKILL.md`: precondition 5 lists the context notes once for the run; Sort item 3 reads the context notes whose folder or title covers the sender or what the thread is about, and searches `context` for the sender or service name when no file name matches it, so a recorded subscription, order or account is recognized without `aliases`; the end-of-run report marks any newly created context note or folder as new.
  - `skills/summary/SKILL.md` (stages 3 and 6) and `skills/stylist/SKILL.md` (precondition 1) refer to context notes instead of hubs.
  - `.claude/skills/record/SKILL.md`, `.claude/skills/email/SKILL.md`, `.claude/skills/stylist/SKILL.md` and `.claude/skills/summary/SKILL.md` replace the `^(hub|aliases):` grep with listing markdown paths under `context` (excluding the R1 paths) and searching with Grep/ripgrep.
- **R9: Run record template.** `templates/run.md` names context notes instead of hubs in Recall, Facts (`- <outcome>: <note path, or -> | ...`) and Corrections (`in a context note, or elsewhere in the notes`).
- **R10: AGENTS.md and README.** `AGENTS.md` replaces the "Hubs" section with "Context notes" and updates "What Luminary is", "Configuration", "Every session" and "After every task". `README.md` updates the description of how context accumulates and removes `templates/hub.md` from the repository table.
- **Metric:** routing questions per run that files facts (baseline: 5 runs asked on payments alone and 16 hubs each asked on creation; target: 0 outside `ask-first` and undecided sensitive details), counted from run records.
- **Metric:** runs whose Recall read at least one context note, and recall misses by place (`in a context note` vs `elsewhere in the notes`), counted from run records.
- **Metric:** filed facts or newly created context notes that the user asks to move, delete, or add to `Not recorded` after the answer's report.
- **Observation:** two weeks after merge, or after ten runs that file a fact, whichever comes first, the author's decision record gets the observed effect.

## Decisions

- **D1: Configure context folders, not per-note `hub` frontmatter.** A frontmatter marker (`hub:` or `type: hub`) and keeping `hub:` for event-bucket notes only were both rejected: they hide ordinary project and area notes until each is tagged, and they violate the author's principle of using standard vault conventions rather than Luminary-specific keys. Naming the top-level context folders once in `luminary.local.toml` exposes every project and area note as it stands while keeping the repository free of any user's folder names.
  - *Revisit when* a vault mixes context notes and high-volume reference files in the same folders with no path boundary that `context` and `context_exclude` can express.
- **D2: List paths on demand and search bodies; do not write `aliases` or an index file.** Stuffing merchants and members into `aliases` distorted Obsidian's property, and a maintained `index.md` adds a shared file that collides across concurrent sessions. Listing paths under `context` (around twenty to forty files in the author's vault) plus searching `notes` for specific names in a request or email thread finds both the folder-level note and any counterparty recorded inside its `## Timeline`.
  - *Revisit when* the path list under `context` grows too large to read at session start, or recall misses `in a context note` are recorded twice.
- **D3: File and create without a prior question; report every write in the answer.** Asking before every new note turned routine bookkeeping into an interruption and produced an empty hub. Silent filing without a report was rejected because an unreviewed choice of note or new file could drift unnoticed. Post-hoc reporting in the answer, backed by `Not recorded` when the user rejects a subject, removes the interruption while keeping the user in control.
  - *Revisit when* the user moves or deletes agent-created notes or misfiled facts in three runs within the observation period.
- **D4: Keep append-only `## Timeline`; defer maintained summaries.** Letting the agent rewrite the whole note body (as in an agent-owned wiki) or adding a `## Current` section above `## Timeline` were both rejected: five sessions wrote to one device note on the same day in the author's records, and an append cannot overwrite another session's line or the user's own text above `## Timeline`, while zero runs have misread state from `## Timeline`.
  - *Revisit when* a task misreads the current state from a timeline, or a timeline grows too long to read from its end.
- **D5: Colliding creation appends rather than suffixing.** Run records take `-2`, `-3` on a path collision because each run wants its own file. Context notes represent one subject: when create-only fails because another session just created the same note, re-reading and appending keeps one note per subject.

## Risks

- **Noise or file sprawl from unprompted filing.** R4 routes one-off transactions and notices into area-level notes rather than per-merchant files, R6 reports every filed line and marks every new note or folder in the answer, and R5 remembers rejected subjects in `Not recorded`. D3 names the threshold for revisiting.
- **A fact lands in the wrong note when two notes overlap (such as subscriptions between payments and online accounts).** R4 requires reading or searching candidate notes under `context` when paths alone leave more than one plausible, and R6 shows the chosen path immediately in the answer.
- **A specific counterparty inside an area note is missed because it is no longer in `aliases`.** R3 step 3 and R8 (`email` Sort item 3) require searching `notes` / `context` whenever a specific name in the request or thread matches no file path.
- **Project folders with many sub-notes widen the path list.** R3 reads the overview note first in such a folder; D2 names when depth limits or filtering would be needed.
- **Another machine's `luminary.local.toml` lacks `context` right after pull.** R1 treats a missing key as `[]` (`skipped: no context` on ordinary facts, no unasked config edit) and tells the user at once.

## References

- Change proposal format: <https://github.com/josephjang/change-proposal>
- `docs/changes/2026-11-23-file-facts.md`: the hub design whose R1, R3 to R6, D1 and D4 this proposal replaces, and whose D2 and D7 it keeps.
- `docs/changes/2026-11-23-record-skill.md`: the `record` skill and write-time checks this proposal preserves.
- `docs/changes/2026-11-27-summary-skill.md` and `docs/changes/2026-11-24-stylist-skill.md`: the skills whose hub lookups move to context notes.
