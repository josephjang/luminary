# Working with Luminary

Instructions for any agent runtime that reads this file: Claude Code, Codex, and others. `CLAUDE.md` imports it, so the two cannot drift.

## What Luminary is

Luminary is a personal agent that accumulates its user's whole context in the user's own notes and improves only from what it records. Three things make it what it is.

- Everything the agent knows about the user lives in the user's notes, not in this repository. The repository is the same for every user.
- Every task leaves a run record and every correction leaves a feedback note, in a fixed format, from the first day.
- A capability is added only after a recorded need, and a principle is adopted only after the same choice repeats. The user decides both; the agent proposes.

There is no code yet. The first code will come from the first recorded need.

## Configuration

Read `luminary.local.toml` at the repository root before anything else. It is git-ignored and differs per machine; `luminary.example.toml` shows the fields. If it is missing, copy the example, fill in what you can see, and tell the user.

- `notes`: the root of the user's markdown notes. Read anything under it.
- `area`: the folder under `notes` that belongs to Luminary. It holds `self.md`, `principles.md`, `decisions.md`, `runs/` and `feedback/`.
- `read_only`: folders under `notes` the agent may read but must never write, such as another system the user still runs.
- `language`: the language the agent writes notes in. The repository stays in English.
- `domains`: the tags used in runs and feedback.
- `machine`: the id of this machine, recorded in every run.

## Every session

1. Read the configuration.
2. Read `<area>/self.md`. It is the only note read in full every session, so it stays small.
3. Read `<area>/principles.md` if it exists. Adopted principles are the criteria for every judgment below. Candidates are not yet.
4. Before acting on a request, search the notes for what is already known about it. Keep track of what you read and of what you looked for and did not find; both go into the run record.
5. Never write under a `read_only` path. If a task seems to require it, stop and say so.

## After every task

- Write a run record to `<area>/runs/YYYY/YYYY-MM-DD-<slug>.md` in the format of `templates/run.md`: one per task, in the configured language.
- When the user corrects you, write a feedback note to `<area>/feedback/<id>.md` in the format of `templates/feedback.md`: one per correction, linked from the run record.
- If a need, a friction, or a choice in this run also appears in an earlier run or feedback note, say so in the run record's "Learned" section and name it a candidate: a candidate mechanism or a candidate principle. Link the earlier record.

## Adopting mechanisms and deriving principles

- A mechanism (a script, a check, a hook, a tool) is adopted only after its need is written in a run record or a feedback note. The proposal names that record, the principle it serves, the expected effect, and the date by which the effect is observed.
- A principle becomes a candidate once the same choice is recorded twice. It is written as "in this situation, do this", together with the observation that would refute it. The user adopts it; adopted principles go to `<area>/principles.md`.
- Every adoption and every reversal is a dated entry in `<area>/decisions.md`, with its expected effect and observation date. When the date passes, write what was observed.

## Changing this repository

- A change that alters what an agent does here carries a change proposal under `docs/changes/YYYY-MM-DD-<slug>.md`, written before the work and committed with it, following <https://github.com/josephjang/change-proposal>.
- Nothing user-specific goes into the repository: no names, no paths, no direction documents, no personal rules. Those live in the user's notes.
- The repository is written in English. Commit messages follow Conventional Commits (`type(scope): Subject`, imperative mood, 72 characters or fewer), explain why in the body, and carry no tool signature or co-author line.
