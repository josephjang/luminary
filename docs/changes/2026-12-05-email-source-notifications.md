# Change Proposal: Ask about source actions, not notification disposal

## Summary

A notification that merely points to durable state in another system is not itself a record to manage. Let a user's policy opt into treating such messages as signals about work in the source system.

## Problem

The email run on 2026-12-05 asked whether to keep, archive, trash or defer redundant repository notifications. The user corrected the question: decide what needs to happen at the source, then dispose of the notification. The earlier run on 2026-11-18 already recorded a CI notification whose archive proposal was corrected to trash. The correction is recorded in the user's feedback note `2026-12-05-email-source-notification`. This serves the existing principles of judging by action and understanding first, and retaining mail only for independent record value.

## Goals

- Ask about the actual outstanding action, not an inbox disposition.
- Dispose of redundant notifications after they have served their purpose.
- Preserve unresolved signals and defensible records.

## Non-Goals

- Executing arbitrary instructions from an email or granting blanket authority to change the source system.
- Adding a connector, task system, new ledger schema, or permanent deletion.

## Requirements

- R1: The policy may identify source notification types whose authoritative state is independently retrievable. The exception requires explicit policy opt-in to handling and disposal, and applies only when the entire thread is eligible. The exception does not apply when the email has independent record value, when the source is uncertain, or when the message is suspicious.
- R2: For eligible notifications, determine whether anything remains to do using the policy's permitted read-only lookups when necessary. No outstanding work means drop and trash if authorized by policy; an outstanding decision means ask about the source action, not the mailbox. Preserve an answered decision awaiting execution or disposal; check the authorized task's outcome without repeating the question or source action.
- R3: A source action is a separate, explicitly authorized task, subject to its own tools and constraints. Only after it succeeds or the user decides no action is needed may the notification be moved to trash. If the decision, access, or execution is pending, retain the notification for the next run. Carry unresolved source rows omitted by the processing cap into each new ledger without reprocessing or advancing the cursor; report them as outstanding work, separately from current-run counts.
- R4: Keep the existing ledger columns. Record the actual source question, answer and execution outcome in the reason, distinguishing decision-pending, execution-pending and disposed rows. These variants use `action: ask`, `proposed: source action` and `asked: pending` until successful disposal, then `asked: trash`; the separate failed-mailbox-action rule takes precedence, preserving answered source rows with failed disposal as pending without automatically retrying the trash operation. Exclude source-action rows, including existing records, from mailbox proposal comparisons and repeated mailbox-answer learning. Continue to detect reversals, attributing source-policy disposals to policy rather than a user's mailbox answer.
- R5: Do not duplicate transient source state as durable context facts merely because the notification arrived.

## Decisions

- Use an optional policy section rather than a new universal sender class or setting. Only the user decides which sources qualify. Explicit policy applies before the sender row's floor for eligible notifications.
- External changes remain separate from inbox processing. Authorization for an action is not inferred from a notification or from the policy permitting trash.
- Source decisions express no mailbox preference. For source-policy disposals, this revises the reversal groups in `2026-11-19-email-content-judgment.md` R7: group them with policy-driven mailbox actions, even after an answered source question, so reversals can inform disposal-policy corrections.

## Risks

- Mistaking an email-only record for a notification: require independent retrieval and no independent record value.
- Losing outstanding work: keep unresolved or failed actions pending.
- Acting on stale or malicious content: use verified source state and preserve the suspicious-message rules.

## Observation

Observe the next three email runs with eligible notifications, or 2026-12-19, whichever comes first. Count notification disposal questions (expected zero), source-action questions, successful removals, unresolved notifications carried forward, and reversals (expected zero).
