---
name: record
description: Write the run record of a task and the feedback note of a correction, and file the facts the task learned into context notes. Reserve a path no other session has taken, re-read a shared note just before changing it, run the searches behind every claim of absence at the moment of writing, and end the record with the result of these checks. Use at the end of every task in this repository, and whenever the user corrects you, before writing anything under the configured area's runs or feedback folders.
requires: file tools that can read and write under the configured notes, and a search over them. An operation that creates a file only if it does not exist is used when present (see "Without a create-only operation"). A question tool is used when present (see "File the facts").
---
# record: write the run record and the feedback note, and file the facts

This is the procedure. It is the same for every user and names no runtime. The user's rules for facts are in the policy note at `<area>/policies/record.md`, started from `templates/record-policy.md`; when the note is missing, its lists are empty. The procedure reads `## Not recorded` and `## Never written` and ignores any other section in an existing policy note. Every task uses this skill, so a record never has `skill: record`; the `skill` field names the task's own skill or stays empty. The reasons behind this shape are in `docs/changes/2026-11-23-record-skill.md`, `docs/changes/2026-11-23-file-facts.md` and `docs/changes/2026-12-03-para-context-notes.md`.

Other sessions write to the same notes while this one works. What this session read at its start may no longer be true. Every step below that looks at the notes does so at the moment of writing, not from memory.

A record is a run record (`templates/run.md`, one per task) or a feedback note (`templates/feedback.md`, one per correction). Do the steps in order. Step 4 belongs to the run record only.

## Vocabulary

A context note is an ordinary markdown file under the configured `context` folders outside the excluded paths (`<area>`, `read_only`, `context_exclude`, hidden folders, and when set `<archive>` and `<reference>`), as `AGENTS.md` ("Context notes") defines it. The context list is the markdown paths under `context` outside those excluded paths, listed on demand.

A fact is one statement about the user's world that the task learned: something the user has, pays, ordered, agreed to, was told, or must do by a date, or a user-world research pointer (a topic the user investigated, a link to a report produced, or an unconfirmed agent recommendation). It is not general knowledge, and not routine task mechanics. A fact has a subject (what it is about), a date (when it became true or was observed), and a source id when the source has one (a mail thread id). It is written as one line, in the configured language:

`- <date> <statement> (<run record name>, <source id>)`

- The statement is the agent's own sentence. It may carry names, dates and amounts from the source. It never quotes a passage.
- The statement of an agent recommendation says that it is unconfirmed, until the user confirms it.
- One-off research is a research pointer that belongs to no active project and maintains no ongoing area standard. A one-off transactional event (a purchase, refund, shipment, or one-time notice) is never one-off research, so skills that search `context` alone still find it.
- Every date in it is an ISO date.
- The run record name is the record's file name without its extension.
- A detail is kept when a later task would plausibly use it: who, what, when, how much, until when.
- A detail that grants access or identifies an instrument is never written: passwords, codes, full account and card numbers, approval and transaction numbers. Neither is anything on the policy's Never written list.
- When neither rule decides a detail, ask about the fact before writing (step 4), naming the detail; without an answer it stays `pending` rather than writing the undecided detail.

## 1. Draft

Compose the record in the template's shape before touching the notes.

- The headings are exactly the template's, in English. The bodies are in the configured language.
- Every section is filled. "none" is a value; an empty section is not.
- `session` is the runtime's session id. When the runtime gives none, use the time the session started.
- A task that follows another skill adds that skill's fields and ledger as its procedure says.
- List the facts the task learned, each with its subject. A skill's procedure may say which facts it extracts and mark some as ask-first. With none, the Facts section says "none".
- When `## Learned` records a candidate principle or a candidate mechanism, start that bullet with the fixed English prefix `- candidate principle: ` or `- candidate mechanism: ` regardless of the configured `language` (with an optional English `[project: <name>]` tag immediately after the colon when the candidate targets a specific external project rather than Luminary itself, e.g. `- candidate mechanism: [project: <name>] <text>`), and write `<text>` in the configured `language`. Non-candidate reflections do not start with `- candidate `.

## 2. Search before absence

An absence claim is any statement in the draft that something does not exist in the notes. There are three kinds:

| section | the claim |
|---|---|
| Recall | "looked for and did not find" |
| Corrections | "recall miss: none", or a correction not marked as a recall miss |
| Learned | no earlier run or feedback note has this need, friction or choice |

For each claim, run a search now, even if the same search was run earlier in the session.

- Search where the thing would be: the notes (including `<archive>` and `<reference>` when configured), the run records, the feedback notes.
- Include the records written since this session started, the same day's among them. Another session may have finished one a minute ago.
- When a search finds something, the claim is false. Change the draft: link the record, name the candidate, mark the recall miss.

Then write the `Searched:` line in Recall. It gives, for each query, the words, where it was run, and how many results it returned.

A claim with no query behind it does not go into the record. Run the search or remove the claim.

## 3. Reserve the path

Choose the path now, not earlier.

- A run record goes to `<area>/runs/YYYY/YYYY-MM-DD-<slug>.md`. A feedback note goes to `<area>/feedback/<id>.md`.
- Reserve the path with an operation that creates the file only if it does not exist.
- When the path is taken, try the next free suffix: `-2`, `-3`, and so on. For a feedback note the suffix is part of its `id`.
- Never overwrite a record this session did not create. A record this session created earlier is changed by editing it.

### Without a create-only operation

List the folder immediately before writing, choose a free path, and write at once. Say in the check line that the path was listed, not reserved.

## 4. File the facts

Do this for the facts of the draft, and for the facts earlier run records left pending: search the run records for Facts lines that begin `- pending:`. Skip the step when there are none of either.

1. Drop each fact whose subject is on the policy's Not recorded list; its outcome is `not recorded`.
2. List the context notes now (markdown paths under `context`, excluding `<area>`, `read_only`, `context_exclude`, hidden folders, and when set `<archive>` and `<reference>`). For one-off research, when `reference` is configured and valid (`AGENTS.md`, "Configuration"), list the markdown paths under `<reference>` as well, also when `context` is `[]`. When `context` is `[]`, no target note under `context` can be identified without it, and the fact is not routed to a valid `reference` folder, ordinary facts get the outcome `skipped: no context`.
3. Ask only when a fact is marked `ask-first` by its skill or carries a detail neither kept nor forbidden by the sensitivity rules. One question per subject, in one call; what does not fit in the call stays `pending`. A question is self-contained: the facts as they would be written (naming any undecided detail), where they came from, the target note or new path the agent proposes, and the answers offered (`file`, `not recorded`, `later`, or whether to include the undecided detail).
   - On `not recorded`, re-read `<area>/policies/record.md` immediately and append the subject with the date under `## Not recorded`; the subject is not asked about again.
   - Without a question tool, do not ask in chat text; the fact stays `pending`.
   - On `later`, the fact stays `pending`.
4. For every remaining fact (ordinary facts, and asked facts the user approved), choose its root, then its target note under that root. The root is `<reference>` for one-off research when `reference` is configured and valid, and `context` for everything else. When `reference` is unset or invalid, one-off research is filed under `context` too; report an invalid one.
   - Match by folder, file name, and what the note covers. When paths alone leave two or more notes plausible (such as a payments note and an accounts note), read or search under the root to choose the fitting note.
   - When an existing note fits: re-read it immediately before writing and append the fact line at the end of its `## Timeline` section (appending a `## Timeline` heading at the end of the note if it does not have one yet). When the same source id and the same statement are already there, do not append again. The outcome is `filed`.
   - When no existing note fits:
     - under `<reference>`, one-off research gets a new topic note;
     - a one-off transactional event goes into an existing or newly created area note for that kind of event rather than a separate file per merchant or sender;
     - one-off research under `context` goes into an existing or newly created area note that collects one-off research, rather than a separate file per topic;
     - a fact about an ongoing subject (a person, a device, a vehicle, a project, an ongoing area of responsibility) gets a new note in the fitting folder under `context`, or in a new subfolder under `context` when no existing folder fits.
     Create a new note with a create-only operation, following the frontmatter conventions of neighbouring notes in that folder (or the vault's note template when present), `# <title>`, and `## Timeline` with the fact line, without any Luminary-specific key or routing `aliases`. If another session created the same path first, re-read that note: when it covers the subject, treat it as an existing note that fits instead of taking a numeric suffix; otherwise choose a more specific file name. The outcome is `filed`.
5. A fact is never filed under `read_only` (`skipped: read-only`), `<area>`, `context_exclude`, or `<archive>`.
6. Everything in a context note above `## Timeline` belongs to the user and is changed only on the user's answer. Never write or edit `aliases` when filing facts.
7. When a pending fact of an earlier record gets its outcome, re-read that record and change the line's `pending` to the outcome, followed by this record's name.
8. Reversals after reporting: when the user tells the agent to drop a subject after a filing was reported, re-read `<area>/policies/record.md` and add the subject with the date under `## Not recorded`, re-read the note and remove the appended line, and delete a note created for that line alone in the reported run on the user's word. When the line is no longer in that note, `context-prune` may have moved it: search the notes, `<archive>` included, for its statement, then for its source id. Show the user where it is now and which bullets of `## Current`, `## Open`, or `## References` rest on it, and remove or correct them on the user's word.

The Facts section of the run record has one line per fact: `- <outcome>: <note path, or -> | <date> <statement> (<source id>)`. A `not recorded` line holds the subject only, without the statement.

Every task that files one or more facts states in its answer each fact filed and the note path written, marking any note or folder created in this run as new.

## 5. Change shared notes

The record step often changes other notes: a decision entry, a principle, a policy row, the `violations` of an earlier feedback note, a link in an earlier record. The context notes and the policy that step 4 writes are shared notes too.

- Re-read the note immediately before changing it.
- Apply the change to the content as it is then, never to the copy read earlier.
- When what another writer did cannot be reconciled with the change, stop and ask the user.

## 6. Write and check

Write the record to the reserved path. Its Result section ends with one line that begins `Record check:` and reports:

- the path taken, whether it was reserved or listed, and any suffix;
- the shared notes that were re-read, or "none";
- the facts by outcome, and the context notes written (marking any new note or folder), or "no facts";
- the number of absence claims and the number of queries;
- whether the headings match the template;
- any check that was skipped, with the reason.

A skipped check is allowed only when it is named here. The line is what the next observation counts.

## Invariants

1. A record written by another session is never overwritten.
2. No claim of absence without a query on the `Searched:` line, run at write time.
3. A shared note is changed only on top of its content at that moment.
4. The headings are the template's.
5. Every record ends its Result with the `Record check:` line.
6. During normal tasks, a `## Timeline` is only appended to, except in a reversal (step 4, item 8), and everything above it is changed only on the user's answer (user-approved synthesis updates to `## Current`, `## Open`, and `## References` and user-approved removal of archived, split, or moved `## Timeline` lines are governed by `skills/context-prune/SKILL.md`). No Luminary-specific frontmatter key or routing `aliases` is written when filing facts. A Not recorded line is written only on the user's answer.
7. No passage of a source, and no detail that grants access, is written into a context note or a Facts section.
8. Every filed fact, its note path, and any note or folder created while filing are reported in the answer.
