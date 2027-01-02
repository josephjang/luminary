# Working with Luminary

Instructions for any agent runtime that reads this file: Claude Code, Codex, and others. `CLAUDE.md` imports it, so the two cannot drift.

## What Luminary is

Luminary is a personal agent that accumulates its user's whole context in the user's own notes and improves only from what it records. Three things make it what it is.

- Everything the agent knows about the user lives in the user's notes, not in this repository. The repository is the same for every user.
- Every task leaves a run record and every correction leaves a feedback note, in a fixed format, from the first day.
- A capability is added only after a recorded need, and a principle is adopted only after the same choice repeats. The user decides both; the agent proposes.

The `email`, `weather`, `summary` and `retro` skills have local readers adopted from recorded needs. For the skills, see "Skills" below. What tasks learn about the user is kept in context notes; see "Context notes".

## Configuration

Read `luminary.local.toml` at the repository root before anything else. It is git-ignored and differs per machine; `luminary.example.toml` shows the fields. A git worktree does not get the file: when it is missing there, read the main checkout's (the first path of `git worktree list --porcelain`) and do not copy it, since copies drift apart. When the main checkout has none either, copy the example, fill in what you can see, and tell the user.

- `notes`: the root of the user's markdown notes. Read anything under it.
- `area`: the folder under `notes` that belongs to Luminary. It holds `self.md`, `principles.md`, `decisions.md`, `task-candidates.md` (the task candidates of `work-intake`), `runs/`, `feedback/` and `policies/`.
- `context`: folders under `notes` whose markdown notes hold the user's active projects and ongoing areas (for example `["Projects", "Areas"]`, or `["."]` when `notes` is small).
- `context_exclude`: folders under `context` left out of the context list and never chosen when filing facts (for example a daily-notes folder). `<area>`, `read_only`, hidden folders (names starting with `.`), and when set `<archive>` and `<reference>` are always excluded without being listed here.
- `reference`: optional relative folder under `notes` (never `.`, no `..`, outside `read_only`, `<area>` and `context_exclude`, non-overlapping with `archive`) holding topic notes for one-off user-world research pointers with no ongoing project or area standard.
- `archive`: optional relative folder under `notes` (never `.`, no `..`, outside `read_only` and `<area>`, non-overlapping with `reference`) holding per-note archived timelines created by `context-prune`.
  A `reference` or `archive` that breaks these conditions is reported and treated as unset everywhere, so it excludes nothing and nothing is written there.
- `read_only`: folders under `notes` the agent may read but must never write, such as another system the user still runs.
- `language`: the language the agent writes notes in and answers the user in, questions and final reports included, even when the request or the files are in another language. The repository stays in English.
- `domains`: the tags used in runs and feedback.
- `machine`: the id of this machine, recorded in every run.

When `context` or `context_exclude` is absent from an existing `luminary.local.toml`, tell the user and treat the missing key as `[]` until it is set; when `reference` or `archive` is absent, treat it as unset (`""`) without rewriting `luminary.local.toml` unasked (`context-prune` requires `archive`).

## Every session

1. Read the configuration.
2. Read `<area>/self.md`.
3. Read `<area>/principles.md` if it exists. These two are the only notes read in full every session, so both stay small. Adopted principles are the criteria for every judgment below. Candidates are not yet.
4. Before acting on a request, recall what is already known about it, in this order:
   - list the markdown paths under `context`, excluding `<area>`, `read_only`, `context_exclude`, hidden folders, and when set `<archive>` and `<reference>` (see "Context notes"); when `context` is `[]`, this list is empty;
   - read the context notes the request touches, matched by folder or file name (in a project folder with many files, read its overview note first and then the files the request touches). Read `## Current`, `## Open`, `## References`, the active `## Timeline` (a long one from its end), and user-authored prose above and below `## Timeline`. Do not read files under `<archive>` during routine path-matched recall; follow an archive link only when older history is needed;
   - search the notes for what the paths alone do not settle, including any specific name in the request that no file path matches (this fallback search covers `notes`, including `<reference>` and `<archive>` when needed). A line found under `<archive>` is history: take the present state from the active note that its `Source:` link names.

   Keep track of what you read and of what you looked for and did not find, each subject without a note covering it among them; both go into the run record.
5. Never write under a `read_only` path. If a task seems to require it, stop and say so.
6. Other sessions write to the same notes. Re-read a note immediately before changing it, and change it as it is then.

## After every task

- Write a run record to `<area>/runs/YYYY/YYYY-MM-DD-<slug>.md` in the format of `templates/run.md`: one per task, in the configured language.
- When the user corrects you, write a feedback note to `<area>/feedback/<id>.md` in the format of `templates/feedback.md`: one per correction, linked from the run record.
- Write both as `skills/record/SKILL.md` says: reserve the path, search before recording that something is absent, and end the record with its check line.
- List the facts the task learned about the user's world in the run record, file each into its context note, and report every filed fact and any newly created note or folder in the answer, as the same skill says.
- If a need, a friction, or a choice in this run also appears in an earlier run or feedback note, say so in the run record's "Learned" section and name it a candidate: a candidate mechanism or a candidate principle. Link the earlier record.

## Context notes

A context note is any ordinary markdown file under `context` outside the excluded paths (`<area>`, `read_only`, `context_exclude`, hidden folders, and when set `<archive>` and `<reference>`). It is where a task leaves what it learned and where the next task finds it.

- No Luminary-specific frontmatter key is required or written. Follow the vault's own conventions, and never write or edit `aliases` when filing facts.
- The context list is the markdown paths under `context` outside the excluded paths. It is made when it is needed and stored nowhere.
- During normal tasks (`skills/record/SKILL.md`), everything in a context note above `## Timeline` belongs to the user and is changed only on the user's answer or request (such as an inventory change of `stylist`), and facts are only appended as dated lines under `## Timeline` (appending the `## Timeline` heading at the end of an existing note when its first fact is filed), creating a plain note in a fitting folder under `context` when no existing note fits an ongoing subject (or under `reference` when configured for one-off user-world research pointers) and reporting every write and new file in the answer.
- Periodic user-approved consolidation is governed by `skills/context-prune/SKILL.md`: it keeps user-authored prose untouched, drafts and (only after user approval) updates `## Current`, `## Open`, and `## References`, splits distinct ongoing topics, moves one-off research pointers to `reference`, and moves older or superseded `## Timeline` lines into mirrored per-note archive files under `archive`.

## Skills

A skill is a repeated task whose method is fixed in advance. It has up to three parts, in three places.

- The procedure, in `skills/<name>/SKILL.md`: the stages, the vocabulary and the invariants. It is the same for every user and names no runtime, account, sender or rule. `email`, `weather`, `summary`, `context-prune` and `retro` also have scripts beside their procedures, adopted as a mechanism (see below).
- The policy, at `<area>/policies/<name>.md`, started from `templates/<name>-policy.md`: the user's rules for that skill, in the configured language. The procedure reads it, and writes to it only where it says an answer of the user is remembered, or an observation the run made is registered and reported in the answer. Any other rule changes there after the correction that showed the need is in a feedback note (which `retro` may apply directly to the target skill's policy note on explicit user approval). A skill with no user rules has no policy note.
- The ledger, in the run records the skill leaves: `skill: <name>` in the frontmatter and the rows the procedure defines in the Result section. The next run, the measurements, and the skill's autonomy are derived from it. State that changes over many runs, also by the user's answers, is kept in one note of the user instead, and the ledger is then its history: `work-intake` keeps its task candidates in `<area>/task-candidates.md`. `retro` is the exception: it keeps its open items and position markers in its own append-only run records, where the newest row per item counts, because the decisions, feedback and runs they refer to are already the user's notes, and a second note would repeat their state and be written by several sessions. `record` is used by every task, so it is never a value of `skill:`; its ledger is the `Record check:` line that every record carries. `weather` is also used by other tasks; its ledger is the `Weather:` line, in their records as well as in its own with `skill: weather`. Its own records also have a `Card:` line, which names the card that `skills/weather/card.py` drew for the answer, or the reason for none. `summary` is also used by `bookmark-actions`; its ledger table is then in that run's record, beside the bookmark ledger.

A runtime adapter points at the procedure and names the runtime's tools; for Claude Code it is `.claude/skills/<name>/SKILL.md`. Runtimes that read `.agents/skills`, such as Codex and the Antigravity CLI, get the procedures themselves: `.agents/skills` is a link to `skills/`. Start a skill from the runtime's adapter when there is one: read the adapter and then the procedure it points to, each to its end. After the context has been compacted, read both again before the next write. The sentence in a skill's `description` that says when to use it is in the procedure and in the adapter; a change to one is made to the other in the same commit. A skill is adopted like any mechanism: after a recorded need, with a change proposal. Skills that exist: `record` (`docs/changes/2026-11-23-record-skill.md`, `docs/changes/2026-11-23-file-facts.md`, `docs/changes/2026-12-03-para-context-notes.md`), `email` (`docs/changes/2026-11-17-email-skill.md`, `docs/changes/2026-12-12-web-newsletter.md`), `stylist` (`docs/changes/2026-11-24-stylist-skill.md`), `summary` (`docs/changes/2026-11-27-summary-skill.md`), `weather` (`docs/changes/2026-12-03-weather-skill.md`, `docs/changes/2027-01-02-weather-card.md`), `bookmark-actions` (`docs/changes/2026-12-05-bookmark-actions.md`), `meeting-room` (`docs/changes/2026-12-19-meeting-room-skill.md`), `work-intake` (`docs/changes/2026-12-31-work-intake-skill.md`, `docs/changes/2027-01-01-task-candidate-list.md`), `context-prune` (`docs/changes/2027-01-01-context-prune-skill.md`, `docs/changes/2027-01-02-context-prune-move-lines.md`) and `retro` (`docs/changes/2027-01-02-retro-skill.md`).

Any task that needs a forecast uses `weather`.

## Adopting mechanisms and deriving principles

- A mechanism (a script, a check, a hook, a tool) is adopted only after its need is written in a run record or a feedback note. The proposal names the principle it serves, the expected effect, and the date by which the effect is observed. The record of the need is named in the entry of `<area>/decisions.md` that adopts it, not in the proposal (`docs/changes/2026-12-19-meeting-room-skill.md`). Proposals written before 2026-12-19 keep the records they name.
- A principle becomes a candidate once the same choice is recorded twice. It is written as "in this situation, do this", together with the observation that would refute it. The user adopts it; adopted principles go to `<area>/principles.md`.
- Every adoption and every reversal is a dated entry in `<area>/decisions.md`, with its expected effect and observation date. When the date passes, write what was observed.

## Changing this repository

- A change that alters what an agent does here carries a change proposal under `docs/changes/YYYY-MM-DD-<slug>.md`, written before the work and committed with it, following <https://github.com/josephjang/change-proposal>.
- A proposal that automates the user's work is compared with the vision note that has the latest date, `docs/YYYY-MM-DD-work-automation-vision.md`. It uses the note's stages and concepts, and gives a reason where it departs from a principle.
- Nothing user-specific goes into the repository: no names, no paths, no user's direction document, no personal rules. Those live in the user's notes.
- The repository is written in English. Commit messages follow Conventional Commits (`type(scope): Subject`, imperative mood, 72 characters or fewer), explain why in the body, and carry no tool signature or co-author line. Pull request descriptions carry none either.
