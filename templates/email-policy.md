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

## Newsletter intake

<!-- Optional, off by default. Set Intake mode to save-and-archive to authorize both
     a digest per email run in the summary policy's Save folder and automatic archive
     after each issue's summary and original locator are verified. Name one exact newsletter
     class (know, ask, trash forbidden, into notes subject or line) and the activation
     instant in ISO 8601 with offset. Keep existing read/save exceptions in the sender row.
     An individual archive answer cannot waive the checked save on either route.
     Only sure optional issues judged file can override that row's floor and ask default.
     The ledger still follows into notes. The digest holds paraphrases and mailbox links.
     No paid calls or change to previously kept mail. No web reading unless separately
     registered below. Each Web editions entry must identify a publication and trusted
     sender, profile file in this policy folder, start instant and approval to read the
     public index and edition, save a standalone note and archive after verification.
     Name any specific save commitment this replaces. See skills/email/web-issue.md. -->

- Intake mode: off
- Intake class: none
- Intake start: none
- Web editions: none

## Record value

<!-- What counts as "value as a record" for you: the kinds of mail you keep so you can find them later,
     for example receipts, contracts and terms, account records, tax documents.
     Mail listed here counts as worth keeping: when it asks nothing of you to do or understand, it is judged file, not drop.
     Whether it is then archived or asked about follows its sender class row below.
     Nothing here means the agent judges record value from the content alone. -->

- none

## Source notifications

<!-- Optional: identify a pure notification type, the authoritative item and system, and whether
     disposal is explicitly authorized after no work remains. Without this opt-in the ordinary rules apply.
     Name each needed read-only lookup both in Lookups
     and in the matching sender row's special handling. Source-notification eligibility alone does
     not grant lookup access.
     This does not authorize changing the source. Mail with independent record value is excluded. -->

- none

## Kept review

<!-- Kept threads reviewed per run: 0 turns kept review off; kept threads then stay in the inbox until a newer message arrives.
     A policy from before this section, which lacks it, behaves the same way.
     Above 0, each run presents again the kept threads that have a reason to be reviewed (skills/email/SKILL.md, "Kept review"):
     a date within the deadline window, later evidence about the same matter, or age past a review class's threshold.
     Age only proposes; nothing leaves the inbox without your answer. -->

- Kept threads reviewed per run: 20
- Deadline window: 7 days
- Review classes: none <!-- sender classes and their age thresholds, for example "<class>: 14 days". none: no age trigger. -->
- Summarize before archive: none <!-- sender classes, normally a newsletter class, whose kept threads are summarized into the email run's digest before they are presented for archive. Needs the summary policy's Save folder. An archive then needs your answer and a verified summary; an issue that cannot be summarized (a save commitment, something you need to know) is asked on its own, saying no summary will be left. none: kept threads are presented without a summary. -->
- Summaries per run: 15 <!-- at most this many kept threads summarized per run; the rest wait for a later run. 0 turns summarizing off. -->

## Batch review

<!-- Optional. Sender classes whose asked threads, new or under review, are shown as one numbered list with a link back to each thread,
     answered at once: approve as proposed, approve with exceptions, or later. A batch only archives, and only approved items.
     Never in a batch, asked on their own instead: threads that need action, are unsure, suspicious, source notifications or written by a person,
     threads under review for a deadline, threads with a date you must act by (a due date, a closing time) or a security matter, threads proposed for trash,
     and threads of a class not listed here. An issue, sale or event date alone does not keep a thread out. -->

- Batch classes: none

## Questions and reports

<!-- The proposal in a question follows the agent's content judgment: act and know propose keep,
     file proposes archive, drop proposes trash. Write exceptions here. -->

- One question per topic. A question is self-contained. Questions come before the report.
- The report gives counts per class, then one bullet per topic. No message body. No slashes joining topics in one line.

## Sender classes

<!-- The first matching row wins. The last row, other, must stay.
     default class: the ordinary floor, resolved by Sort item 5 of skills/email/SKILL.md, including its eligible source-notification and newsletter intake exceptions.
     auto or ask: outside the eligible source-notification and newsletter intake exceptions, with auto, a thread the agent is sure is file or drop is archived or trashed without a question; with ask, every thread is asked about.
       act and know threads never leave the inbox without your answer, and unsure threads are always asked; act and know rows write ask.
     trash: allowed or forbidden. Without an explicit mailbox answer or authorized disposal under the eligible source-notification exception,
       only drop threads of an allowed row are trashed; other threads selected to leave the inbox are archived.
     Source notifications may override these sender defaults only under Sort item 5, its source-notification eligibility rules, and Act's resolution rules.
       Suspicious content is excluded; source eligibility does not grant lookup access or authority to change the source.
     other: has no default class; the agent's content judgment is the class. Each unmatched thread handled without a question is listed in the report.
       Its default class column must read (judged) for its auto and trash to take effect; (unsure), from earlier templates, asks about every unmatched thread.
       Trash allowed here means the agent's judgment, not a sender you listed, chooses trash for mail from senders no row above names.
     into notes: none (thread id, class and reason only), subject (also the subject), line (also one line by the agent). Never a message body.
     special handling: conditions, lookups, exceptions. -->

| sender class | how to recognize | default class | auto or ask | trash | into notes | special handling |
|---|---|---|---|---|---|---|
| <name> | <sender, domain, subject pattern, header> | act, know, file or drop | auto or ask | allowed or forbidden | none, subject or line | |
| other | no row above fits | (judged) | ask | forbidden | subject | repeated explicit mailbox answers suggest a row above; exclude source-action rows |

## Mailbox filters the user maintains

<!-- Filters at the provider that keep sender classes out of the inbox. The agent proposes them in Learned; you create them. -->

- none
