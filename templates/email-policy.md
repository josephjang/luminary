---
type: policy
skill: email
updated: YYYY-MM-DD
---
# email policy

<!-- Your rules for the email skill, at <area>/policies/email.md, in the configured language.
     The procedure (skills/email/SKILL.md) is the same for every user; this note is yours.
     The procedure reads every heading below. Keep the headings in English; change the values.
     A rule changes here, after the correction that showed the need is in a feedback note. -->

## Accounts

<!-- The addresses the skill may run on. The connected account must be one of them, or the run stops. -->

- <address>

## Marker label

<!-- Applied before any other action. Search for it to find everything the agent touched.
     The first run creates it in the mailbox if it does not exist. -->

- `luminary`

## Limits

- Threads per run: 80
- Questions per call: 4
- Ignore threads older than: none <!-- a date, or none. Bounds the first runs on a full inbox. -->

## Lookups

<!-- Read-only views the sort stage may consult when a row's special handling names them, for example
     "the comment thread of the document a notification is about, through the documents connector".
     Nothing here means nothing is looked up. -->

- none

## Questions and reports

- One question per topic. A question is self-contained. Questions come before the report.
- The report gives counts per class, then one bullet per topic. No message body. No slashes joining topics in one line.

## Sender classes

<!-- The first matching row wins. The last row, other, must stay.
     default class: a floor. The agent may raise a thread's class, never lower it.
     auto or ask: for rows whose default class is file or drop. act and know rows always go to the user; write ask.
     trash: allowed or forbidden. Only drop threads of an allowed row are trashed; everything else is archived.
     into notes: none (thread id, class and reason only), subject (also the subject), line (also one line by the agent). Never a message body.
     special handling: conditions, lookups, exceptions. -->

| sender class | how to recognize | default class | auto or ask | trash | into notes | special handling |
|---|---|---|---|---|---|---|
| <name> | <sender, domain, subject pattern, header> | act, know, file or drop | auto or ask | allowed or forbidden | none, subject or line | |
| other | no row above fits | (unsure) | ask | forbidden | subject | a repeated answer becomes a row above |

## Mailbox filters the user maintains

<!-- Filters at the provider that keep sender classes out of the inbox. The agent proposes them in Learned; you create them. -->

- none
