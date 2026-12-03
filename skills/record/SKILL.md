---
name: record
description: Write the run record of a task and the feedback note of a correction, and file the facts the task learned into their hubs. Reserve a path no other session has taken, re-read a shared note just before changing it, run the searches behind every claim of absence at the moment of writing, and end the record with the result of these checks. Use at the end of every task in this repository, and whenever the user corrects you, before writing anything under the configured area's runs or feedback folders.
requires: file tools that can read and write under the configured notes, and a search over them. An operation that creates a file only if it does not exist is used when present (see "Without a create-only operation"). A question tool is used when present (see "File the facts").
---
# record: write the run record and the feedback note, and file the facts

This is the procedure. It is the same for every user and names no runtime. The user's rules for facts are in the policy note at `<area>/policies/record.md`, started from `templates/record-policy.md`; when the note is missing, its lists are empty. Every task uses this skill, so a record never has `skill: record`; the `skill` field names the task's own skill or stays empty. The reasons behind this shape are in `docs/changes/2026-11-23-record-skill.md` and `docs/changes/2026-11-23-file-facts.md`.

Other sessions write to the same notes while this one works. What this session read at its start may no longer be true. Every step below that looks at the notes does so at the moment of writing, not from memory.

A record is a run record (`templates/run.md`, one per task) or a feedback note (`templates/feedback.md`, one per correction). Do the steps in order. Step 4 belongs to the run record only.

## Vocabulary

A hub is a note about one subject, as `AGENTS.md` ("Hubs") defines it: the `hub` and `aliases` keys in its frontmatter, and a `## Timeline` heading. The hub list is the search that section gives.

A fact is one statement about the user's world that the task learned: something the user has, pays, ordered, agreed to, was told, or must do by a date. It is not general knowledge, and not what the task itself did. A fact has a subject (what it is about), a date (when it became true or was observed), and a source id when the source has one (a mail thread id). It is written as one line, in the configured language:

`- <date> <statement> (<run record name>, <source id>)`

- The statement is the agent's own sentence. It may carry names, dates and amounts from the source. It never quotes a passage.
- Every date in it is an ISO date.
- The run record name is the record's file name without its extension.
- A detail is kept when a later task would plausibly use it: who, what, when, how much, until when.
- A detail that grants access or identifies an instrument is never written: passwords, codes, full account and card numbers, approval and transaction numbers. Neither is anything on the policy's Never written list.
- When neither rule decides a detail, the fact is asked about (step 4) with the detail named, and written without it until the answer.

## 1. Draft

Compose the record in the template's shape before touching the notes.

- The headings are exactly the template's, in English. The bodies are in the configured language.
- Every section is filled. "none" is a value; an empty section is not.
- `session` is the runtime's session id. When the runtime gives none, use the time the session started.
- A task that follows another skill adds that skill's fields and ledger as its procedure says.
- List the facts the task learned, each with its subject. A skill's procedure may say which facts it extracts and mark some as ask-first. With none, the Facts section says "none".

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

## 4. File the facts

Do this for the facts of the draft, and for the facts earlier run records left pending: search the run records for Facts lines that begin `- pending:`. Skip the step when there are none of either.

1. Make the hub list now. Drop each fact whose subject is on the policy's Not recorded list; its outcome is `not recorded`.
2. Match each fact's subject against the hubs' titles and aliases.
3. One hub matches, and the fact is not marked ask-first: re-read the hub and append the line at the end of its Timeline. When the same source id and the same statement are already there, do not append again. The outcome is `filed`.
4. No hub matches, several do, or the fact is ask-first: ask. One question per subject, in one call; what does not fit in the call stays `pending`. A question is self-contained: the facts as they would be written, where they came from, and the answers offered:
   - an existing hub the agent proposes, when one is close. On this answer the subject's name is added to that hub's `aliases`, then the facts are filed;
   - a new hub at a path the agent proposes, by the policy's New hubs or by the layout the notes already have. On this answer the hub is created from `templates/hub.md` with its `hub` line and its `aliases`, then the facts are filed;
   - `not recorded`. The subject is added to the policy's Not recorded list with the date, and is not asked about again;
   - `later`. The facts stay `pending`.
5. Without a question tool, do not ask in chat text. The facts are `pending`.
6. A hub under a `read_only` path is never written. The outcome is `skipped: read-only`.
7. A hub, an alias and a Not recorded line are written only on the user's answer. Everything in a hub above its Timeline is the user's: propose a change to it in chat, and write it only on an answer.
8. When a pending fact of an earlier record gets its outcome, re-read that record and change the line's `pending` to the outcome, followed by this record's name.

The Facts section of the run record has one line per fact: `- <outcome>: <hub path, or -> | <date> <statement> (<source id>)`. A `not recorded` line holds the subject only, without the statement.

## 5. Change shared notes

The record step often changes other notes: a decision entry, a principle, a policy row, the `violations` of an earlier feedback note, a link in an earlier record. The hubs and the policy that step 4 writes are shared notes too.

- Re-read the note immediately before changing it.
- Apply the change to the content as it is then, never to the copy read earlier.
- When what another writer did cannot be reconciled with the change, stop and ask the user.

## 6. Write and check

Write the record to the reserved path. Its Result section ends with one line that begins `Record check:` and reports:

- the path taken, whether it was reserved or listed, and any suffix;
- the shared notes that were re-read, or "none";
- the facts by outcome, and the hubs written, or "no facts";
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
6. A Timeline is only appended to. A hub, an alias and a Not recorded line are written only on the user's answer.
7. No passage of a source, and no detail that grants access, is written into a hub or a Facts section.
