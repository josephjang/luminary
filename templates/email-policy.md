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

## Attention label

<!-- Optional, off by default. A second label that highlights the threads a run leaves in the
     inbox for your individual review, action or confirmation. none, or no section, turns it off.
     Name one label of your own, different from the marker label and not a system label.
     A run creates it if it does not exist, without a color; set the color
     in the mailbox yourself. An invalid name or a failed creation turns it off for that run only.
     Applied after the marker label, never instead of it, to: act, know, unsure or suspicious
     threads kept in the inbox (not kept newsletters waiting for automatic summaries), pending
     source notifications, individual intake reviews, threads you moved back to the inbox, and
     failed removals. Skip file or drop threads waiting only for an ordinary later or pending
     answer, even when unsure. Never apply it to intake issues whose save or check has not passed.
     Removed when a thread leaves the inbox, by the run or by you (archive, trash or spam), from
     any thread carrying it, marked or not; the marker stays. The agent never removes it from a
     thread still in the inbox, and adds it again only when a run writes a new qualifying row for
     that thread. Older-mail bulk rules skip threads carrying it. -->

- none

## Limits

- Threads per run: 80
- Questions per call: 4
- Ignore threads older than: none <!-- a date, or none. Bounds ordinary new/updated runs on a full inbox. -->

## Holds

<!-- Dated holds replace open-ended keep. When this section is missing or has invalid values,
     keep leaves the thread in the inbox without a dated hold. The run reports the gap
     and skips ordinary due-hold processing. Authorized newsletter intake exits still
     go to individual intake review under Due holds, including exits from older mail.
     With a question tool, the run asks about each new or selected carried exit individually.
     With a positive Backlog summaries per run limit, carried exits (unanswered or
     removal failed) use the slots left after recovery, oldest first. Excess exits wait.
     If that limit is zero, missing or invalid, only unanswered exits use Threads per run,
     oldest first after carry and before new mail, even with intake off. Failed removals
     wait. These individual questions and actions never move email_until.
     Without a question tool, the run records new exits and defers all exit reviews
     without using slots for carried exits. Removal requires your explicit archive or
     trash answer, fresh checks and operations limited to the reviewed messages.
     Default interval (days): positive integer; next-look offset when a thread has no date.
     Deadline window (days): non-negative integer; days before an action deadline when it becomes due.
     Holds per run: positive integer; separate budget from Threads per run. -->

- Default interval (days): 7
- Deadline window (days): 7
- Holds per run: 20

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
     instant in ISO 8601 with offset (bounds fresh candidates only). Keep existing read/save
     exceptions in the sender row unless explicitly fulfilled below.
     An individual archive answer cannot waive a failed checked save.
     Only sure optional issues judged file can override that row's floor and ask default.
     The ledger still follows into notes. The digest holds paraphrases and mailbox links.
     No paid calls. Set Intake backlog to on with a positive Backlog summaries per run
     (separate budget from Holds per run) to admit kept issues without a hold and due
     reading holds of Intake class oldest first (excluding observed origin and suspicious rows).
     With invalid or missing Holds, otherwise eligible pre-holds actionable keeps use
     backlog slots for individual review only. A legacy keep made with invalid Holds
     remains excluded.
     Set Intake older mail to on (requires active Newsletter intake, a date in Ignore
     threads older than, and a positive Backlog summaries per run; orthogonal to Intake
     backlog) to also admit older-mail newsletters through existing older-mail paths:
     observed kept newsletters, clean carried observed: later/pending Intake class rows,
     clean bulk-excluded unmarked Intake class threads, and eligible unmarked older Intake
     class threads found during Older-mail observation. The newest message must still
     predate the current cutoff, even for previously observed mail and automatic retries.
     Recovery and kept backlog use Backlog summaries per run before new older mail.
     Older mail ignores Intake start and Web editions entry start instants and never
     moves email_until or updates the older-mail group summary table. Missing, off,
     incomplete or malformed values fail closed.
     Save commitments: optional per-publication entries naming the publication, trusted
     sender metadata/pattern, an existing writable folder under notes outside read_only,
     and filename/date convention for one agent-written per-issue note from mail text
     (partial mail text is saved as partial without automatic archive and asked individually).
     Web editions: no web reading unless separately registered below. Each entry must identify
     a publication and trusted sender, profile file in this policy folder, start instant
     (bounds fresh candidates only) and approval to read the public index and edition, save
     a standalone note and archive after verification. Name any specific save commitment this
     replaces. See skills/email/web-issue.md. -->

- Intake mode: off
- Intake class: none
- Intake start: none
- Intake backlog: off
- Backlog summaries per run: 0
- Intake older mail: off
- Save commitments: none
- Web editions: none

## Older mail

<!-- Optional; applies only when "Ignore threads older than" is set to a date, and operates
     independently of Holds. Separate budgets from Threads per run, Holds per run and
     Backlog summaries per run; never moves email_until.
     Threads observed per run: older threads handled per run (requires a question tool) so
       candidate bulk rules grow from observed answers. Take remaining deferred questions
       first, then individual Bulk handoffs, then unmarked threads older than the cutoff,
       newest first. Listing examines at most ten times this many threads per run.
       Visible required actions or suspicious requests in listed newsletters need individual
       review within this limit even when summary slots run out. The run reports any
       it cannot review and why.
       When Intake older mail is active, eligible Intake class threads use remaining
       Backlog summaries per run slots without using Threads observed per run slots.
       When no summary slot remains, the run asks no question about these candidates.
       - Clean carried observed: later/pending rows are copied forward unchanged in the ledger.
       - Clean bulk-excluded threads stay untouched and are reported as deferred for
         older-mail intake in Result. They count only toward Bulk's screening bound.
       - Eligible unmarked matches from Observation's own listing are skipped untouched
         and count only toward Observation's skip-scan bound.
     Rule threshold: number of uniform archive/trash answers you give on observed threads
       (automatic actions of auto rows never count) needed to name a candidate rule.
     Bulk per run: max unmarked older threads processed per run across user-adopted rules below;
       screening examines at most ten times this many threads per run.
     Adopted rules: only rules you explicitly add here run in bulk; never candidate rules.
       If matching rules disagree on mode or action, or all matches cannot be established,
       the thread needs your individual decision even if otherwise eligible for automatic
       intake. This includes overlaps with deferred ask rules. The run reports conflicts
       it cannot ask about and keeps deferred decisions out of automatic intake.
     action: archive, or trash (only when explicitly authorized for a drop rule; never act/know).
     mode: ask (default, confirms only that rule's accepted batch after showing its count
       and sample) or auto. -->

- Threads observed per run: 0
- Rule threshold: 3
- Bulk per run: 0

| rule | search | action | mode |
|---|---|---|---|
| <name> | <exact mailbox search clause> | archive or trash | ask or auto |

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

## Questions and reports

<!-- The proposal in a question follows the agent's content judgment: act and know propose keep
     (presented as keep until <date> when Holds is valid), file proposes archive, drop proposes
     trash. Write exceptions here. -->

- One question per topic. A question is self-contained. Questions come before the report.
- The report gives counts per class, then one bullet per topic. No message body. No slashes joining topics in one line.

## Sender classes

<!-- The first matching row wins. The last row, other, must stay.
     default class: the ordinary floor, resolved by Sort item 5 of skills/email/SKILL.md, including its eligible source-notification and newsletter intake exceptions.
     auto or ask: outside the eligible source-notification and newsletter intake exceptions, with auto, a thread the agent is sure is file or drop is archived or trashed without a question; with ask, every thread is asked about.
       act and know threads never leave the inbox without your answer, and unsure threads are always asked; act and know rows write ask.
     trash: allowed or forbidden. Without an explicit mailbox answer, authorized disposal under
       the eligible source-notification exception, or an explicitly adopted drop older-mail bulk rule,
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
