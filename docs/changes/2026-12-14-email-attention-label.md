# Change Proposal: Highlight threads that wait for the user with an optional attention label

## Summary

Add an optional second mailbox label, the attention label, named in the email policy. A run applies it, after the marker label and never in its place, to each thread it leaves in the inbox for the user's individual review, action or confirmation, and removes it when a thread leaves the inbox, keeping the marker. Without the policy section, or with `none`, nothing changes.

## Problem

The run `2026-12-14-email-attention-label-backfill` records the need. Since dated holds, the inbox holds two kinds of kept threads under the same marker label: threads that wait for the user (an action, a decision, a restored thread, a failed removal) and threads that wait only for the run (kept newsletters that kept-newsletter intake will summarize and archive). In the mailbox the two look the same, so the user cannot see at a glance which threads need them. The user asked for the first kind to be highlighted by a label in the mailbox and for that label to disappear once a thread leaves the inbox, so that the label's list holds only what is still open. The same run applied such a label by hand to the threads that needed it at the time, which shows the selection rule below on the current inbox; the user's decision of the same day asks the email skill to keep the label current from then on.

The marker label cannot do this. It means "the agent touched this thread", is applied to every thread a run handles, and stays after the thread leaves the inbox, because reversal detection and undo depend on it.

This serves the principles of judging mail by what the user must do or know, of recording before adopting a mechanism, and of keeping the general and minimal form unless a recorded need asks for more.

## Goals

- A thread the run leaves in the inbox for the user's individual review, action or confirmation, in the cases R3 lists, carries the attention label in the mailbox.
- A thread that leaves the inbox, by the run or by the user, does not carry it.
- Policies without the new section behave exactly as before.

## Non-Goals

- Any change to classes, proposals, questions, holds, removals, the ledger columns, reason prefixes, reversal detection or `email_until`.
- Removing the label from a thread that stays in the inbox, or labeling the kept-newsletter backlog that intake summarizes on its own.
- Choosing the label's name or color for the user, or naming either in the repository.
- Re-labeling threads that no run processes (cap-deferred and copied rows, due threads left for a later run): their label stays as an earlier row or the user left it.

## Requirements

- R1 Policy. `templates/email-policy.md` gains an optional `## Attention label` section after `## Marker label`, with the value `none` by default. A missing section or `none` disables the mechanism. A valid value is one user label, different from the marker label (compared case-insensitively) and from the provider's system labels. An invalid value disables the mechanism for the run, which reports it.
- R2 Precondition. Label removal is a connector requirement only while attention handling is active; disabled attention preserves the baseline connector capabilities. When the section names a valid label and the label does not exist, the run creates it in Preconditions, before fetching, as it creates the marker label; creating it sets no color. If creation fails, the run continues with the mechanism inactive and reports it. Creating the attention label and applying or removing it are the only label changes besides the marker's.
- R3 Apply. In Act, after the marker label and never in its place, the run applies the attention label to each thread that stays in the inbox and whose row written in this run (not a row copied forward) is one of:
  - a thread of class `act` or `know`, marked `unsure`, or `suspicious:`, kept in the inbox (reported, dated hold, legacy keep, `later` or `pending`), including observed older threads, except newsletters eligible for automatic summaries under [Kept-newsletter eligibility](../../skills/email/newsletter-intake.md#kept-newsletter-eligibility) or [Carried Observation questions](../../skills/email/newsletter-intake.md#carried-observation-questions). Explicit or recovered observed origin excludes kept backlog. For observed keeps or clean deferred questions require active older-mail intake and a newest receipt strictly before the current cutoff. Review-only keeps and uncertain origins never qualify. For this attention exception alone, disregard only the reading-hold due-date gate, so an otherwise eligible reading hold waits for automatic summaries even before it is due;
  - a source notification row with `decision-pending:` or `execution-pending:`;
  - an `individual intake review:` row (fresh exit, carried or answered one, or keep) that stays in the inbox, message-scoped on the reviewed IDs after verifying every marker in the snapshot;
  - a `reversed:` row, and a restored thread's later rows while it stays, message-scoped on the reviewed message when the marker is (a restored intake archive); when the newest row no longer proves restoration, use the attention-specific historical lookup in [Attention label](../../skills/email/SKILL.md#attention-label), consulting older reversal and subsequent outcome rows for the exact account and thread without changing newest-row routing authority or persisting new state;
  - a `not done: archive` or `not done: trash` row, the failed-removal retry, unless it is an `intake:` recovery row.
- R4 Exclusions. Skip aborted re-checks and exits stopped by mismatches, unsupported operations, uncertain effects or unverified markers. Never apply the label to a thread that leaves the inbox in this run, to the kept-newsletter backlog that waits for automatic summarization (unless it exits to individual intake review or is a restored thread), or to an intake row that records a failed save or verification step or is otherwise unresolved (`intake:` pending, `not done:` naming save or verification, or an individual review recovery question with `proposed: later`), since intake forbids every mail write before its checks pass. A `file` or `drop` thread that only waits for an ordinary mailbox answer (`later` or `pending`, including every ordinary ask without a question tool and even when marked `unsure`) does not qualify, since the next run asks it; nor does a thread that Bulk or Observation reports for individual review without writing a row.
- R5 Remove on exit. When the run removes a thread from the inbox (an ordinary archive or trash, a due-hold answer, an intake verified archive, a source-notification disposal, an older-mail bulk rule or an approved intake exit's archive or trash), it removes the attention label after the removal succeeds and the shared Removal prerequisite in [Attention label](../../skills/email/SKILL.md#attention-label) passes, leaving the marker in place. Immediately before every attention removal attempt, including direct cleanup, sweep cleanup and retries, freshly read the complete conversation and establish that no message is in the inbox. If any message is in the inbox, skip cleanup; if complete membership cannot be established, leave the label and report an independent attention failure. Neither a successful archive nor an earlier check substitutes for this read. For intake, including authorized exits, verify the full disposition first and remove attention only from the reviewed message IDs. A failed removal leaves the label: an ordinary or due thread stays as a failed-removal retry, and a failed intake removal stays in intake recovery without attention writes.
- R6 Sweep. After every other Act write, the run lists the threads that carry the attention label and are not in the inbox (archived, in the trash or in spam), finishing every candidate-listing query to the last page and collecting distinct thread IDs in memory before any sweep removal. Only then does it remove the label from each candidate, marked or not; no sweep state is persisted. A thread is outside the inbox only when none of its messages is in it: mailbox searches that match single messages also find a thread with a sent reply or a newer inbox message, so every candidate must pass R5's shared Removal prerequisite before removal. This removes the label from threads the user moved out of the inbox and retries removals that failed. It writes no ledger row and no marker, and is the one exception to marker-first.
- R7 Errors. Applying and removing the label are idempotent: after a connector error, repeat the operation once, but renew R5's Removal prerequisite with a fresh read before any removal retry. Skip removal if a message is now in the inbox or membership cannot be established. If it still fails, count it in Result and continue. An attention failure never starts a reason with `not done:` (reserved for removals), never blocks, undoes or retries the thread's own action, and is never recorded in intake's `attempted-operation` or `verified-outcome` fields.
- R8 State and cursor. The label is presentation, not state. It never decides a class, proposal, question or removal, and no listing depends on it, with one exception: an older-mail bulk rule skips an unmarked thread that carries the label and routes it to ordinary individual handling, as it routes other threads its screen excludes (except that when `Intake older mail` is active, clean excluded `Intake class` threads hand off to older-mail intake uniformly, while non-`Intake class` and suspicious or actionable attention-labeled matches keep ordinary individual routing), because a bulk rule decides from metadata alone and the label is the only sign there that the thread needs the user. The pre-removal re-checks do not include the label. Attention writes and the sweep never advance or regress `email_until`, and add no ledger column or reason prefix.
- R9 Never fight the user. The run never removes the label from a thread that stays in the inbox, even when its new row would not qualify, and does not re-apply it to a thread unless the run writes a new qualifying row for that thread. The user may add or remove it by hand.
- R10 Record. Result reports threads labeled, labels removed on exit, labels removed by the sweep, attention failures, and an inactive mechanism with its reason. The report to the user carries the same counts.

## Decisions

The author confirmed these choices during review.

- Include labeled older mail in the bulk search. At screening, route non-`Intake class` and suspicious or actionable labeled matches to individual handling or explicitly report them for review, while clean `Intake class` matches hand off to older-mail intake when active. Searching only for unlabeled matches would hide those threads from both screening and observation.
- Leave existing labels on inbox threads even if their new row no longer qualifies. After manual removal, apply the label again only on a new qualifying row.
- Skip ordinary `file` and `drop` waits for `later` or `pending` even when `unsure`. The next interactive run asks for the decision. Independent grounds such as restoration still qualify.

### Implementation choices

- The label follows the row the run writes, using existing historical reversal and subsequent outcome rows when restoration evidence is absent from the newest row, without new state. Apply happens only at a row written in this run, which is the moment the run has just asked or reported; a user's manual removal therefore holds until the next qualifying row for that thread. Restoration history serves attention alone. Separately, [legacy hold origin](../../skills/email/newsletter-intake.md#legacy-hold-origin) can recover the group key of an uninterrupted renewal. The newest outcome remains authoritative. A later confirmed or external removal ends that restoration's eligibility. An incomplete or ambiguous attention lookup is reported without inferring restoration eligibility or delaying the thread's own action.
- Removal on exit is checked by a sweep over the label as well as at each removal, so threads the user archives in the mailbox also lose the label, which is what keeps the label's list to open items.
- Kept intake paths share [Kept-intake labeling](../../skills/email/SKILL.md#kept-intake-labeling) for reviewed-message scope and marker-first ordering, delegating attention eligibility to the central Apply rule. Local exit authorization and failed-save gates remain in intake; a marker-only keep does not itself qualify for attention.
- The label is never part of reversal detection, the pre-removal re-checks or intake's operation fields, so it affects mailbox handling only at older-mail bulk screening.
- Fail closed: a missing, invalid or uncreatable label turns only this mechanism off for the run.
- Amendments to prior proposals and procedures:
  - Amends `2026-11-17-email-skill.md` (the only label change besides the marker) and `skills/email/SKILL.md` Vocabulary, Preconditions, Fetch, Act, Record and Invariants.
  - Amends `2026-12-13-email-dated-holds.md` R11 and `skills/email/SKILL.md` Older mail: bulk screening excludes threads carrying the attention label.
  - Amends `2026-12-12-newsletter-intake.md` and `skills/email/newsletter-intake.md`: an authorized exit gets the attention label after the marker, message-scoped, and a verified intake archive removes it from the reviewed message; "all other labels" are preserved except for that removal.
  - Updates `.claude/skills/email/SKILL.md` with the connector's label operations and sweep searches. The skill's description does not change.

## Risks

- A label on a thread the user did not want highlighted: the rule follows classes and lifecycles the user already sees in questions, and the user can remove it by hand without the run adding it back until it writes a new qualifying row.
- The sweep removing a label the user set on archived mail on purpose: the policy comment says the label is only for threads in the inbox.
- More connector calls: label writes and retries, paginated sweep queries, and a fresh conversation membership read before every attention removal attempt. The adapter's literal-label fallback may enumerate all outside-inbox candidates and filter their message-label metadata by label ID, with separate trash and spam queries when needed.

## Verification

Walk the changed procedures through these cases without touching a mailbox, and run the repository checks (`git diff --check` and the unit tests).

| Case | Expected |
|---|---|
| Policy without the section, or `none`, and a connector without label removal | Baseline inbox processing remains supported; no attention label created, applied, removed or swept; no bulk exclusion; Result says nothing about attention. |
| Value equal to the marker label | Mechanism inactive for the run, reported; marker handling unchanged. |
| Label missing in the mailbox | Created before fetching, without color; creation failure leaves the mechanism inactive and reported. |
| New `act` thread reported with an action hold | Marker, then attention. |
| `know` thread asked and answered `archive` | Marker, archive, no attention applied; any attention label on it removed after the archive. |
| `file` thread on an `auto` row | Marker, archive; no attention. |
| Kept newsletter answered `keep until` (reading hold) with intake backlog on | Marker only. |
| Same, with intake backlog off | Marker, then attention. |
| Otherwise eligible newsletter reading hold not yet due, backlog on | Marker only; the attention exception ignores only the due-date gate. |
| Observed older `know` newsletter given a reading hold, backlog on | Backlog alone grants no exception. Check explicit or recovered origin and older-mail eligibility, including the current receipt cutoff. Apply attention after the marker if the issue no longer qualifies. |
| `know` newsletter kept while `Holds` is invalid | Marker, then attention; the legacy-keep exclusion still applies. |
| Kept backlog issue exits to individual review and stays in the inbox | Checkpoint the exit even on `later` or without a question tool. Verify all reviewed markers before attention. If verification fails, report it and retain direct lookup. Marker repair alone does not qualify. |
| Unmarked kept intake thread found without a new qualifying row | Shared kept-intake step applies only the reviewed-message marker; no attention application. |
| Intake issue with a failed save | No mail write, no attention. |
| Intake verified archive of a message that carries the label, no message remains in the inbox | Message-scoped archive, fresh conversation membership check, then attention removed from that message; marker kept. |
| Intake archive succeeds but another message remains or arrives in the inbox before cleanup | Fresh check finds that message; attention stays on the reviewed message; intake outcome unchanged. |
| Attention removal fails, then the user restores the thread before retry | Fresh retry check finds inbox membership; no label removal; the thread action is not repeated. |
| Complete inbox membership cannot be read before direct cleanup, sweep or retry | No attention removal; report an attention failure independently of intake outcomes. |
| Attention removal fails once and the conversation remains wholly outside the inbox | Fresh retry check passes; retry attention removal once, retaining the marker. |
| Source notification left `decision-pending:` | Marker, then attention; later disposal trash removes it. |
| Restored thread (`reversed:`) | Marker if unmarked, then attention. |
| Ordinary `file` thread restored, hold renewed, attention manually removed, hold renewed again | Recover the older reversal and intervening keeps; apply attention after the marker on the new row. |
| Same thread copied forward without processing | No attention lookup or reapplication. |
| Reversal belongs to another account or appears only in a quoted subject | No restoration eligibility from that evidence. |
| Older reversal followed by confirmed or external removal | That reversal no longer qualifies later rows; a later restoration needs its own evidence. |
| Attention restoration history incomplete or ambiguously ordered | Report the gap, infer no restoration eligibility, and do not delay the thread's own action. |
| Ordinary archive fails twice (`not done: archive`) | Thread stays; marker and attention applied; attention not removed. |
| Due-hold `archive` answer, thread already outside before the re-check | No write on the due path; the sweep removes the label; no ledger row for the sweep. |
| Multiple pages of archived labeled threads, with live offset pagination | Finish all listing pages before any sweep removal; process each distinct ID once, with a fresh membership check. |
| User archived a labeled thread in the mailbox | The next run's sweep removes the label; marker kept; no reversal, no row. |
| Labeled `act` thread in the inbox that the user replied to | The sweep's search lists it through the sent reply; the thread check finds a message in the inbox; label kept. |
| Intake's verified archive fails (`not done:` with `intake:`) | Stays in intake recovery; no attention write. |
| `file` thread on an `ask` row, no question tool (`pending`) | Marker only. |
| Ordinary `unsure` `drop` with `later` or `file` with `pending` | No attention added. Preserve an existing label while in the inbox. |
| Older-mail bulk rule matches an unmarked thread that carries the label | Excluded without a Bulk slot; routed to ordinary individual handling (or handed off to older-mail intake when active if it is a clean `Intake class` thread). |
| Attention write fails twice | Counted in Result; the thread's action, row and `email_until` unchanged. |
| User removed the label from a held thread | Not re-applied until a run writes a new qualifying row for it. |

An independent read-only review of the draft (2026-12-14) found that Gmail's `-in:inbox` matches single messages, so a sweep by search alone would strip the label from inbox threads with a sent reply; the thread-level inbox check in R6 and the adapter fixes it. The same review aligned the backlog exclusion with intake's backlog activation, kept failed intake removals out of the label, made the label's scope on restored intake archives message-scoped, added spam to the sweep, and stated the marker-first exception and the unlabeled `file` and `drop` waits. Repository checks at the head: `git diff --check` (0 issues) and `python3 -B -m unittest discover -s tests` (135 tests passed). No mailbox was touched.

## Observation

Five email runs after the change is merged and the policy names a label, or 2027-01-15, whichever comes first. Count:

- threads left in the inbox for the user without the label, where the run wrote a qualifying row (expected zero);
- threads carrying the label outside the inbox at the end of a run (expected zero);
- labels applied to the kept-newsletter backlog or to an unresolved intake row (expected zero);
- attention failures, and labels the user removed by hand from threads the run labeled.
