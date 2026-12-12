# Change Proposal: Review kept mail and archive reviewed newsletters in one approved batch

## Summary

Threads the user once chose to keep stay in the inbox indefinitely: no later run looks at them again unless a new message arrives. Add two stages to every email run. First, compare the account's marked inbox with the newest ledger row of each kept thread and present again only the kept threads that have a reason to be reviewed. Second, show newsletters, new and under review, as one numbered batch with a safe link back to each thread and a proposal, and archive only what the user explicitly approves, item by item.

## Problem

The inbox review on 2026-12-12 counted 184 marked threads in the inbox; 183 had a newest ledger answer of `keep`, 140 of them newsletters, 89 of those more than 14 days past their newest message. A payment notice stayed after the payment was made, and a kept thread with a deadline four days away had no path back to the user. The run of the same day needed one presented list and one answer to settle 30 threads, which the procedure does not describe. The records are the user's run records `2026-12-12-inbox-review`, `2026-12-12-email-retrospective` and `2026-12-12-email-answers-3`; the newsletter batch candidate goes back to `2026-11-17-email-run`. This serves the principles of judging mail by what the user must do or know, and of keeping the inbox for what is still open.

## Goals

- A kept thread is presented again when a deadline approaches, when later evidence bears on it, or after a long time, and not otherwise.
- Newsletters are decided in one answer with exceptions, not one question each.
- Nothing leaves the inbox without the user's explicit answer for that item, and every item's outcome stays in the ledger.

## Non-Goals

- Summaries of newsletters, tasks created from mail, a one-off sweep of the whole existing inbox, automatic archive or trash of kept threads, any trash in a batch, and any new connector or permission.
- Treating elapsed time or read state as evidence that something is done.

## Requirements

- R1 Kept set. The listing that finds reversals (inbox threads with the marker and no message newer than the cursor) also yields the kept set: threads whose newest ledger row is `asked: keep`, a reversal row from an earlier run (reason `reversed:`, since moving the thread back was the user's keep), or a reported `act` thread (`class: act`, `action: none`, `asked: no`, reason not `not done:`). No other row keeps a thread. Rows that are `pending` or `later` (carried over), source-notification rows and reversals detected in this run are not in it. A kept thread's reference date is the date of its `keep` answer, or for a reversal row or a reported `act` thread the date of the run that wrote that row. Marked threads with no ledger row are counted, and records whose ledger cannot be read by their header names are named; neither is guessed at. The previous run's record is never skipped, so its `pending` and `later` rows are always carried over; when its ledger cannot be read, the run stops. An answer written into an earlier row stands for that row only; a row in a newer record still wins. Threads with a newer message are handled as updated threads, as today.
- R2 Triggers. A kept thread is a review candidate only on one of three triggers, each named in its ledger reason: `deadline` (a date it carries, or a fact filed from it, falls within the policy's deadline window or has passed), `evidence` (a thread fetched in this run, a later ledger row, or a context-note fact concerns the same concrete matter and shows it done, changed or superseded), `age` (for the policy's review classes, the time since the later of its newest message and its reference date exceeds the policy's threshold). Evidence requires the same concrete item, not merely the same sender. A thread fetched in this run that is evidence for a kept thread names the kept thread's id in its own ledger row's reason, so the evidence persists as a later ledger row for a candidate that is not presented, even when that row holds no subject.
- R3 Separate the notice from the decision. A review asks what happens to the thread. When evidence settles the notice but not an underlying choice (a payment made, a subscription still to be decided), the question says so, and a mailbox answer is never recorded as that choice.
- R4 No repetition. After a review answer, the same trigger does not present the thread again: the same deadline date, the same evidence (its thread, or for a context-note fact with no thread id the note's path and the fact's date), or age counted again from that answer. A different trigger may. A deadline triggers only when it enters the window, or passes, after the reference date (R1), so a thread kept with the date already in view is not asked again. An answer's date is the date of the record that gave it, including an answering record that wrote into an earlier row.
- R5 Bounds. Review candidates are taken up to the policy's per-run limit, nearest deadline first, then evidence, then age, and the remainder is counted. Review never fetches as new, never advances `email_until`, and never displaces carried-over, new or updated threads or the preserved source-notification backlog. A candidate gets a row only with a deciding answer; one not asked, unanswered or unclearly answered gets no row and is found again next run. When a batch holds at least one carried-over, new or updated thread, the first such batch takes the last question slot of the call, so newsletters are not starved by individual questions; a batch made only of review candidates follows the review topics.
- R6 Batch. Newsletters of the policy's batch classes, both new threads of this run and review candidates, are shown as one numbered list per batch: sender, subject, a link to the thread built from the thread id and the account (never a link from the message), and a proposal (`archive` for review candidates past the threshold, otherwise the class proposal). The user approves the list as proposed, approves it with exceptions by number, or answers `later`. An answer may instead name items with what to do with each; it then applies to those items only. An item named with `trash` is neither trashed nor archived by the batch; it is asked about on its own. An answer that is not clear archives nothing.
- R7 Protection. A thread that is `act`, `unsure`, suspicious, a source notification, written by a person, carries a deadline or security matter, or is of a class outside the batch classes is never in a batch; it is asked about individually.
- R8 Apply safely. Before removing a batch item or a review candidate on the user's answer, by archive or (a review candidate answered `trash`) by trash, re-check the thread before labeling it, with one repeated inbox listing for all the items and a thread read only when the listing cannot show a newer message: still in the inbox, still marked if it was marked when listed (a new thread of the run is not, and is not changed by lacking the marker), and no message newer than the one listed. An item answered `archive` that is already out of the inbox is not changed: nothing is done to it, and its row keeps the answer with a reason saying it was already out of the inbox. A changed item is labeled but not removed; its row is `pending` with a reason starting `not applied: changed` that keeps the answer, so the next run carries it over and asks again with the same proposal and trigger, whatever ordinary sorting would give (unless a newer message makes it an updated thread), and it is never mistaken for a reversal. Archive is applied per item, repeated once on failure, then recorded `not done: archive`; the other items continue. A batch never trashes.
- R9 Ledger. Each batch and review item has its own row with the user's per-item answer. The reason starts with `review: <trigger>` or `batch <id> #<n>:`. Review rows are reported apart from current-run counts. Batch answers are explicit mailbox answers and are compared with their proposals per item.

## Decisions

- Reuse the reversal listing and the existing ledger columns, rather than a new state store. The mailbox and the ledger already hold all the state (the earlier email-skill proposal's state rule).
- This amends R7 of the earlier email-skill proposal (`2026-11-17-email-skill.md`): a thread already reported is reported again when it has a newer message, and now also when it is a kept thread with a review trigger.
- Put thresholds in the policy: `Kept review` (per-run limit, deadline window, review classes with their age thresholds) and `Batch review` (batch classes). A policy without these sections behaves as before. The template ships `Kept review` on; a per-run limit of 0 turns it off, as `Batch classes: none` does for `Batch review`, so the user never has to delete a heading.
- The age threshold only proposes. It is never a reason to archive without an answer.
- The batch list is the question itself, so that an answer always refers to a list that was seen. A list too long for one question is split into several batches.

## Risks

- Archiving something the user still wanted: per-item approval, exceptions, re-check before acting, archive only.
- Asking the same thing again: R4 and the trigger in the reason.
- Losing backlog under the cap: unpresented candidates have no row and are rediscovered from the mailbox and the ledgers, evidence from this run's mail through the evidence thread's own row; the cursor does not move.
- Reading many bodies: triggers come from the subject, snippet, ledger and filed facts first; text is read only for a plausible but unconfirmed trigger, within the limit.

## Verification

Mock cases, without touching a mailbox: a paid notice with a later receipt (evidence; archive proposed, subscription choice left open), a deadline within the window, an old newsletter (age; batch, archive proposed), a fresh newsletter (batch, keep proposed), a kept thread with a new reply (updated, not review), a reversal, a pending source row, an earlier review answered `keep` (no repeat), a legacy ledger without the `proposed` column, more candidates than the limit, an approved batch with exceptions where one item changed and one archive failed, an unclear answer, and a security notice in a newsletter class.

Result on 2026-12-12: two dry runs by an independent agent applying the procedure to these cases. The first found gaps (the batch starved by the question budget, older ledgers without `judged`, a deadline re-asked right after a keep, rows for unanswered candidates conflicting with rediscovery, unstated orders and answer dates); the procedure was revised, and the second run confirmed the fixes and found six smaller gaps, also fixed. No mailbox was read or changed.

## Observation

The next three email runs, or 2027-01-09, whichever comes first. Count kept threads in the inbox (expected to fall), newsletters kept past 14 days (expected to fall), review questions repeated for the same trigger (expected zero), batch items archived without approval (expected zero), reversals of batch archives (expected zero), and follow-up requests the user needed to settle a batch. Also check that a batch thread link opens its thread; until one is seen to, the question says a link may not open.
