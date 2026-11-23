# Change Proposal: Write records through a skill that checks them

## Summary

Every task already ends with a run record, and every correction with a feedback note. This change gives that last step a fixed method: a `record` skill that picks a path no other writer has taken, re-reads shared notes just before changing them, makes every claim of absence name the search behind it, and ends the record with the result of these checks. The skill is a procedure the agent follows, not a program. It is the first mechanism derived from two principles the author adopted on 2026-11-23: shared state is re-read just before it is written, and nothing is recorded as absent before it has been searched for.

## Problem

The records are the only memory the agent improves from, and they are written by hand at the end of a task, under the same prose rule in `AGENTS.md` for every runtime. The author's first twenty run records show that this step fails in two ways.

- **Concurrent writers overwrite each other.** Several sessions now write to the same notes at once: sessions in separate worktrees, other machines through file synchronization, and different runtimes. In three records the same thing happened.
  - In one run, a session chose its record path at the start, another session wrote a record at that path in the meantime, and the first session overwrote it. The lost record was recovered only because the other session's transcript still held it.
  - In another run, the procedure file changed while the run was in progress, and a step had to be done again.
  - In a third, another session created a record in the same folder while the record was being written; this time nothing collided.
  
  One runtime refuses to overwrite a file the session has not read. That guard belongs to that runtime alone. A new file at a path chosen earlier is not covered by it, and other runtimes and other machines have no such guard.
- **Absence is recorded without a search.** `AGENTS.md` already says to search the notes before acting and to record what was looked for and not found. Two records still broke this rule.
  - One answered a design request without finding the author's existing project notes on the same question.
  - One wrote that no earlier record had the same friction, when a record from the same day did.
  
  In both, the search was skipped; the search tools were adequate. A false "nothing found" does more harm than a missing line: the next step builds on it. A candidate that should have been linked to an earlier record stays at one observation, and the author is never asked to decide.

A smaller drift makes both harder to see. The template's section headings are in English. Fifteen of the first eighteen records translated them into the configured language and three kept them, so no reader, human or tool, can find a section by its name across all records.

## Goals

- No record overwrites another record, whoever wrote it and from wherever.
- A shared note (principles, decisions, a policy) is changed only on top of its current content.
- Every claim that something was not found names the search that did not find it.
- Records keep one fixed structure: the template's headings, unchanged.
- Each record shows which of these checks ran, so their effect can be observed from the records alone.

## Non-Goals

- **A program or a hook.** The author decided that the checks start as a skill, because flexibility matters more than efficiency at this stage (D1).
- **A search index or a recall tool.** The recorded failures came from skipping a search, not from a weak one. An index is considered when searches that were run and recorded still miss (D4).
- **Rewriting the existing records' headings.** They stay as written. The skill reads earlier records with either heading language.
- **The overdue-observation listing and a `candidates` field in the run frontmatter.** Both follow from another principle and belong in a separate proposal.
- **A policy note for this skill.** There is nothing user-specific to configure yet (D2).

## Requirements

- **R1:** `skills/record/SKILL.md` exists and names no runtime. It is the procedure for writing a run record and a feedback note, from choosing the path to the final check.
- **R2:** Path. The record's path is chosen immediately before writing, by listing the target folder at that moment. If the path is taken, the next free suffix is used (`-2`, `-3`, and so on). When the runtime offers a write that fails if the file exists, it is used. An existing record is never overwritten. Changing an existing record that this session wrote is an edit (R3), not a new write.
- **R3:** Shared notes. Any note outside the record being written (principles, decisions, a policy, an earlier record, any other note) is re-read immediately before it is changed. If it changed since this session last read it, the change is applied on top of the current content, never on top of the stale copy. If the two cannot be reconciled, the agent stops and asks.
- **R4:** Search before absence. The Recall section has a `Searched:` line listing the queries run and where (notes, runs, feedback). Every claim that something was not found, in Recall ("did not find") or in Learned ("no earlier record"), is covered by a query on that line. A claim with no search behind it is removed or turned into a search before the record is written.
- **R5:** Structure. The headings are exactly those of `templates/run.md` and `templates/feedback.md`, in English. Section bodies are in the configured language. Every section is filled; "none" is a value.
- **R6:** The check line. The last line of Result begins `Record check:` and gives the result of R2 to R5: the path taken, with any suffix; the shared notes that were re-read; the count of absence claims and of queries; whether the structure matches. A check that was skipped is named, with the reason. This line is the skill's ledger.
- **R7:** `templates/run.md` gains the `Searched:` line in Recall and the `Record check:` line in Result. Both templates note that headings stay in English.
- **R8:** `AGENTS.md` "After every task" says that records are written by `skills/record/SKILL.md`. The "Skills" section lists `record` and says that a skill with no user rules has no policy note. A record keeps `skill:` empty, or the name of the task's own skill; `record` is never the value, because every task uses it.
- **R9:** `skills/email/SKILL.md` Record stage writes its record through `skills/record/SKILL.md`, adding its own fields and ledger as before.
- **R10:** A Claude Code adapter at `.claude/skills/record/SKILL.md` points at the procedure and names the tools: a directory listing and the search tool for R2 and R4, and the file tools for writing. The adapter notes that the runtime's own overwrite guard does not cover R2.
- **Metric:** records that overwrote another record. Baseline 1 in the first 20 records. Target 0.
- **Metric:** absence claims without a query on the `Searched:` line. Baseline 2 known in 20 records. Target 0.
- **Metric:** skipped checks, with their reasons, counted from `Record check:` lines.
- **Observation:** on 2026-12-19, or after 30 records written with the skill, whichever comes first, the author's decision record gets the observed effect.

## Decisions

- **D1: A skill, not a program.** A script that creates the file exclusively and validates sections was considered; it would be faster and could not be skipped by attention. The author chose a skill, because the checks are still being learned and a procedure is easier to change than code.
  - *Revisit when* a check in R2 to R5 is broken twice despite the skill, or when the `Record check:` lines show the same check skipped twice for cost. Then the check that failed becomes a script or a hook, and the others stay as they are.
- **D2: No policy note.** Every rule here holds for every user. A policy note would be empty.
  - *Revisit when* a correction shows a user-specific rule for records, such as a sensitive domain whose records omit their subjects.
- **D3: The checks report themselves in the record.** A separate log was rejected: the record is already written, and one line in it costs nothing.
  - *Revisit when* the observation needs counts across many records and reading the lines becomes friction; that would be a recorded need for a script that extracts them.
- **D4: Search first, no index.** A recall tool with an index (full-text and metadata, injected at the start of a task) was considered. It was rejected for now because both recorded failures were searches that never ran.
  - *Revisit when* a recorded search still misses the same kind of thing twice.
- **D5: Headings stay in English; existing records stay as written.** Translating the headings into the configured language was rejected, because a section has to be found by its name. Migrating the first records was rejected because nothing reads them by heading yet.
  - *Revisit when* a tool needs the old records by heading.

## Risks

- **A skill is followed by attention, and attention is what failed.** Accepted. The `Record check:` line makes a skipped check visible in the record, which a prose rule never did. D1 names the condition that turns a check into code.
- **Listing the folder just before writing leaves a short window for a race.** Accepted. Writes are seconds apart and the recorded collision was hours apart. The create-only write closes the window where the runtime has one.
- **The `Searched:` line can be filled without a real search.** Accepted. A false line is a false statement in a record, which a later correction exposes, and the author's feedback notes are where it would be recorded.
- **Every record grows by two lines.** Accepted.

## References

- Change proposal format: <https://github.com/josephjang/change-proposal>
- `docs/changes/2026-11-17-minimal-start.md`: the run record and feedback note this skill writes.
- `docs/changes/2026-11-17-email-skill.md`: the first skill, whose shape (procedure, policy, ledger) this one follows without a policy.
