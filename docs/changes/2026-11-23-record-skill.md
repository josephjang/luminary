# Change Proposal: Write records through a skill that checks them

## Summary

Every task already ends with a run record, and every correction with a feedback note. This change gives that last step a fixed method: a `record` skill that reserves a path no other session has taken, re-reads a shared note just before changing it, runs the searches behind every "nothing found" at the moment of writing and lists them, and ends the record with the result of these checks. The skill is a procedure the agent follows, not a program. It is the first mechanism derived from two principles the author adopted on 2026-11-23: shared state is re-read just before it is written, and nothing is recorded as absent before it has been searched for.

## Problem

The records are the only memory the agent improves from. They are written by hand at the end of a task, under one prose rule in `AGENTS.md`. Several sessions on one machine now write to the same notes at once, and the author's first twenty-three run records show what that does to this step.

- **A record was overwritten.** A session chose its record path when it started. Another session wrote a record at that path in the meantime, and the first session overwrote it. The lost record was restored only because the other session's transcript still held it.
- **A session's view of the notes goes stale while it works.** The same session had looked for the previous run of its skill only at its start, and so missed the run another session finished meanwhile. In two later records, sessions were writing in the same folder at the same time; nothing collided.
- **"Nothing found" was recorded when something was there.** Two sessions that overlapped on one day each recorded that no earlier record had the same friction. Each had created its record while the other's did not exist or was unfinished, and each made its last edit after the other's record was there. The records do not say whether a search was run, or when. So a reader cannot tell a skipped search from a stale one, and the two candidates were never linked.
  
  A false "nothing found" does more harm than a missing line, because the next step builds on it. A friction that should count as its second observation stays at one, and the author is never asked to decide.

`AGENTS.md` already says to search the notes and to record what was looked for and not found. It does not say when, and it asks for no trace of the search.

One runtime refuses to overwrite a file the session has not read. That guard helps, but it belongs to that runtime, and nothing in the procedure depends on it.

A smaller drift makes all of this harder to check. The templates' section headings are in English. Fifteen of the twenty-three run records and all four feedback notes translated them into the configured language, so a section cannot be found by its name across the records. Both reviews of these records had to search for each section under two names.

## Goals

- A session never overwrites a record written by another session on the same file system.
- A shared note that the record step changes (decisions, principles, a policy, an earlier record) is changed on top of its current content.
- Every claim of absence in a record is backed by a search that was run when the record was written, and the record shows that search.
- New records keep the templates' headings unchanged.
- Each record shows which checks ran, so that their effect can be observed from the records.

## Non-Goals

- **A program or a hook.** The author decided that the checks start as a skill, because flexibility matters more than efficiency at this stage (D1).
- **Conflicts between machines.** A file that another machine wrote and has not yet synchronized is invisible to any check made here. No record shows such a conflict; all recorded collisions were sessions on one machine. The synchronization tool's own conflict handling stays the only guard until one is recorded.
- **A procedure file that changes during a task.** One record has this. It is left at one observation.
- **Finding the previous run of a skill.** The email procedure finds it once, at the start, and one record shows that going stale. It is a change to that procedure and is left for its own proposal.
- **A search index or a recall tool.** No record shows a search that was run, recorded, and still missed (D4).
- **Rewriting the existing records' headings.** They stay as written (D5).
- **A policy note for this skill.** There is nothing user-specific to configure yet (D2).

## Requirements

- **R1:** `skills/record/SKILL.md` exists and names no runtime. It is the procedure for writing a run record and a feedback note, from the write-time checks to the final check line.
- **R2:** Path. The path is chosen immediately before writing, and reserved by an operation that creates the file only if it does not exist. If the path is taken, the next free suffix is tried (`-2`, `-3`, and so on). For a feedback note the suffix is part of its id. A record that this session did not create is never overwritten. The adapter names the create-only operation of its runtime. A runtime that has none lists the folder immediately before writing and says so in the check line.
- **R3:** Shared notes. A note other than the record being written, which the record step changes (decisions, principles, a policy, an earlier record or feedback note), is re-read immediately before the change. The change is applied to the content as it is then. If it cannot be reconciled with what another writer did, the agent stops and asks.
- **R4:** Search before absence. An absence claim is any statement that something does not exist in the notes: "did not find" in Recall, "recall miss: none" in Corrections, "no earlier record" in Learned.
  - Every such claim is backed by a search run at write time, at the same moment as R2. The search covers the records written since the session started, including those of the same day.
  - Recall has a `Searched:` line giving each query, where it was run (notes, runs, feedback), and how many results it returned.
  - A claim with no query behind it is removed, or the search is run first.
- **R5:** Structure. The headings are exactly those of `templates/run.md` and `templates/feedback.md`, in English. Section bodies are in the configured language. Every section is filled; "none" is a value. The `session` field is filled with the runtime's session id, or with the session's start time when the runtime gives none.
- **R6:** The check line. The last line of Result begins `Record check:` and reports R2 to R5.
  - The path taken, how it was reserved, and any suffix.
  - The shared notes that were re-read.
  - The number of absence claims and the number of queries.
  - Whether the structure matches.
  - Any check that was skipped, with the reason.
- **R7:** `templates/run.md` gains the `Searched:` line in Recall and the `Record check:` line in Result. Both templates say that headings stay in English.
- **R8:** `AGENTS.md` changes in four places.
  - "After every task" says that records are written by `skills/record/SKILL.md`.
  - "Every session" says that a note is re-read immediately before it is changed.
  - "Skills" says that a skill has a policy note only when the user has rules for it. It also says how each ledger is found: a task skill's by `skill: <name>` in the frontmatter, and `record`'s by the `Record check:` line that every record carries. `record` is never a value of `skill:`.
  - The opening section and the list of skills name `record`.
- **R9:** `README.md` lists the `record` skill and no longer says that `email` is the only one.
- **R10:** `skills/email/SKILL.md` Record stage writes its record through `skills/record/SKILL.md`, adding its own fields and ledger as before.
- **R11:** A Claude Code adapter at `.claude/skills/record/SKILL.md` points at the procedure and names the tools: the create-only operation for R2, the search tool for R4, and the file tools for writing. It says that the runtime's refusal to overwrite an unread file is a second guard and not the check.
- **Metric:** overwrites of another session's record that were noticed, by the author or by an agent, and written down in a record's Corrections. An overwrite nobody notices leaves no trace, so this counts only the noticed ones. Baseline 1 in 23 records. Target 0.
- **Metric:** collisions avoided, counted from `Record check:` lines that report a suffix. No target; it shows how often the check mattered.
- **Metric:** absence claims with no query behind them, counted by reading every record written with the skill at the observation date. Baseline 2 known in 23 records. Target 0.
- **Metric:** skipped checks and their reasons, counted from `Record check:` lines.
- **Observation:** on 2026-12-19, or after 30 records written with the skill, whichever comes first, the author's decision record gets the observed effect.

## Decisions

- **D1: A skill, not a program.** A script that creates the file and validates the sections was considered; it could not be skipped by inattention. The author chose a skill, because the checks are still being learned and a procedure is easier to change than code.
  - *Revisit when* one record is overwritten despite the skill. Then R2 becomes a script or a hook; this is the condition the principle itself names.
  - *Revisit when* another check is broken twice, or skipped twice for its cost. Then that check becomes code and the others stay.
- **D2: No policy note.** Every rule here holds for every user, and a policy note would be empty.
  - *Revisit when* a correction shows a user-specific rule for records, such as a domain whose records omit their subjects.
- **D3: The checks report themselves in the record.** A separate log was rejected: the record is already written, and one line in it costs little. The line is found by its prefix, not by the `skill:` field, because every task uses this skill and that field names the task's own.
  - *Revisit when* counting the lines by hand becomes a recorded friction. That would be the need for a script that extracts them.
- **D4: Search at write time; no index.** A recall tool with an index was considered. It was rejected for now: the recorded failures are searches that were stale or left no trace, not searches that ran and missed.
  - *Revisit when* a search that was run and listed still misses the same kind of thing twice.
- **D5: Headings stay in English; existing records stay as written.** Translated headings were rejected for new records, because the check line and the search line have to be found in a section with a known name. Migrating the old records was rejected because nothing but a reviewer reads them by heading yet.
  - *Revisit when* a tool needs the old records by heading.
- **D6: The path is reserved by creating the file, not by looking.** Listing the folder and then writing was the first design. It was rejected as the main method because the list is stale by the time of the write, which is the failure this proposal is about. It stays as the fallback for a runtime with no create-only operation (R2).

## Risks

- **A skill is followed by attention, and attention is what failed.** Accepted. The `Record check:` line makes a skipped check visible in the record, which the prose rule never did. D1 names the conditions that turn a check into code.
- **An unnoticed overwrite cannot be measured.** Accepted. Reserving the path makes it unlikely, and the metric says what it counts.
- **The `Searched:` line can be filled without a real search.** Accepted. The result counts make an invented line easier to catch, and a false line is a false statement in a record, which a correction exposes.
- **A search at write time still misses a record that another session finishes a minute later.** Accepted. The claim is then true when written, and the later record's own search finds this one.
- **Every record grows by two lines and a few searches.** Accepted. The cost is observed with the skipped checks.

## References

- Change proposal format: <https://github.com/josephjang/change-proposal>
- `docs/changes/2026-11-17-minimal-start.md`: the run record and feedback note this skill writes.
- `docs/changes/2026-11-17-email-skill.md`: the first skill, whose shape (procedure, policy, ledger) this one follows without a policy.
