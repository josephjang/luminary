---
name: record
description: Write the run record of a task and the feedback note of a correction. Reserve a path no other session has taken, re-read a shared note just before changing it, run the searches behind every claim of absence at the moment of writing, and end the record with the result of these checks.
requires: file tools that can read and write under the configured notes, and a search over them. An operation that creates a file only if it does not exist is used when present (see "Without a create-only operation").
---
# record: write the run record and the feedback note

This is the procedure. It is the same for every user and names no runtime. It has no policy note: nothing in it differs per user. Every task uses it, so a record never has `skill: record`; the `skill` field names the task's own skill or stays empty. The reasons behind this shape are in `docs/changes/2026-11-23-record-skill.md`.

Other sessions write to the same notes while this one works. What this session read at its start may no longer be true. Every step below that looks at the notes does so at the moment of writing, not from memory.

A record is a run record (`templates/run.md`, one per task) or a feedback note (`templates/feedback.md`, one per correction). Do the steps in order.

## 1. Draft

Compose the record in the template's shape before touching the notes.

- The headings are exactly the template's, in English. The bodies are in the configured language.
- Every section is filled. "none" is a value; an empty section is not.
- `session` is the runtime's session id. When the runtime gives none, use the time the session started.
- A task that follows another skill adds that skill's fields and ledger as its procedure says.

## 2. Search before absence

An absence claim is any statement in the draft that something does not exist in the notes. There are three kinds:

| section | the claim |
|---|---|
| Recall | "looked for and did not find" |
| Corrections | "recall miss: none", or a correction not marked as a recall miss |
| Learned | no earlier run or feedback note has this need, friction or choice |

For each claim, run a search now, even if the same search was run earlier in the session.

- Search where the thing would be: the notes, the run records, the feedback notes.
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

## 4. Change shared notes

The record step often changes other notes: a decision entry, a principle, a policy row, the `violations` of an earlier feedback note, a link in an earlier record.

- Re-read the note immediately before changing it.
- Apply the change to the content as it is then, never to the copy read earlier.
- When what another writer did cannot be reconciled with the change, stop and ask the user.

## 5. Write and check

Write the record to the reserved path. Its Result section ends with one line that begins `Record check:` and reports:

- the path taken, whether it was reserved or listed, and any suffix;
- the shared notes that were re-read, or "none";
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
