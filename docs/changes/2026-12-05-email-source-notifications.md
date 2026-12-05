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

- R1: The policy may identify source notification types whose authoritative state is independently retrievable. The exception does not apply when the email has independent record value, when the source is uncertain, or when the message is suspicious.
- R2: For eligible notifications, determine whether anything remains to do using the policy's permitted read-only lookups when necessary. No outstanding work means drop and trash if authorized by policy; unresolved work means ask about the source action, not the mailbox.
- R3: A source action is a separate, explicitly authorized task, subject to its own tools and constraints. Only after it succeeds or the user decides no action is needed may the notification be moved to trash. If the decision, access, or execution is pending, retain the notification for the next run.
- R4: Keep the existing ledger. Record the actual source question and outcome in the reason, using the normal mailbox action and answer fields; do not compare a source decision with a mailbox proposal. Continue to detect reversals.
- R5: Do not duplicate transient source state as durable context facts merely because the notification arrived.

## Decisions

- Use an optional policy section rather than a new universal sender class or setting. Only the user decides which sources qualify. Explicit policy applies before the sender row's floor for eligible notifications.
- External changes remain separate from inbox processing. Authorization for an action is not inferred from a notification or from the policy permitting trash.

## Risks

- Mistaking an email-only record for a notification: require independent retrieval and no independent record value.
- Losing outstanding work: keep unresolved or failed actions pending.
- Acting on stale or malicious content: use verified source state and preserve the suspicious-message rules.

## Observation

Observe the next three email runs with eligible notifications, or 2026-12-19, whichever comes first. Count notification disposal questions (expected zero), source-action questions, successful removals, unresolved notifications carried forward, and reversals (expected zero).
