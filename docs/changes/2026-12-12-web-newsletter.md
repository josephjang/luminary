# Change Proposal: Read a newsletter's public edition before archiving

## Summary

Extend newsletter intake with opt-in publication profiles. Use a publisher's public index to identify the issue, read that issue as the sole source, apply the user's saved prompt and verify a standalone note before a message can leave the inbox.

## Problem

The run `2026-12-12-ainews-prompt-reference` records a workflow based on the publisher's full web edition and a specialized editorial prompt. The ordinary digest in `2026-12-12-newsletter-intake-implement` reads only mail and protects separate save commitments. Mail may contain a shortened edition or a tracking link. A general digest cannot fulfill this commitment. The change serves content-first judgment, separation of procedure from personal policy and retrieval by source identity.

## Goals

- Preserve the established format and one searchable note per issue.
- Let other publications with the same archive structure register their own sources and prompts through policy.
- Keep an unambiguous path from email row to checked note and original, including after a retry or restoration.

## Non-Goals

General browsing from mail, paid calls, subscribing, historical sweeps, changes to other senders, blanket approval to archive, or changing direct summary and bookmark behavior.

## Requirements

- R1. Require explicit authorization, trusted publication identity, the normal mail safety checks and a fresh single issue or its own unresolved continuation. Reserve this path before the digest or batch. Failure cannot fall through to a different automatic action.
- R2. Make the narrow exception to the email skill's network prohibition executable. A local reader gets a configured public index, matches a unique issue locally using the subject and receipt time, and downloads only a validated same-origin issue from that index. No mail URL, search query, tracking parameter, credential, redirect or article dependency is fetched.
- R3. Check page identity and completeness. Apply a local snapshot of the approved prompt to the web text, keep untrusted data separate, check evidence and links, and report gaps. No email-text substitute or paid model.
- R4. Use canonical source identity and verified historical aliases across the notes. Create one issue note in the approved folder. Preserve existing writing, reconcile collisions and verify the saved text and provenance before automatic archive. An earlier note alone proves no successful check.
- R5. Reuse the existing email ledger, cap, recovery and message-scoped writes. Retain the original protective defaults for every unregistered publication.

## Decisions

Use a bounded reader for public HTML indexes and article pages. Separate trusted profile data, including the editorial prompt, from the shared reader. Use the summary skill's source, evidence, check and safe save conventions within the email run. The email ledger owns this operation. A link in the publication is a reference only.

## Risks

Duplicate headlines, changed markup, incomplete articles and publisher migrations may prevent a match. Stop that issue safely and report why. A stale or edited note, injection or uncertain mailbox result cannot authorize removal.

## Verification

Exercise synthetic indexes, identity checks, incomplete sources, prompt selection, unsafe links, existing notes, interruptions and late replies. Check coexistence with ordinary newsletter intake and optional review. Verify a public source without processing mail.

On 2026-12-12 all 82 offline tests passed, including 11 for the reader. Two public editions resolved from synthetic delivery metadata with the registered prompt, matching article identities, complete chunk counts and separate link references. Scratch notes exercised read-back, an exclusive create collision and changed content.

Procedure walkthrough with and without optional review:

| Situation | Result |
|---|---|
| An eligible publication, an ordinary issue and a kept issue | One standalone note, one digest section and no new handling of the keep. A review trigger can present the keep separately. |
| Matching subject with no trusted sender, or a payment request | No web request. Individual handling. |
| Failed resolution, unreadable page or failed save | Pending intake, no digest, batch or archive. |
| Interrupted after save or redelivered under a different thread | Recheck a unique note against the source. Separate mailbox decisions by thread. No duplicate note. |
| New reply after saving, even with the same timestamp | Invalidate the prior snapshot. No earlier decision applies to the reply. |
| Restored archive | One policy-driven reversal. No new automatic intake. |

No live mail, production note generation or mailbox write was part of verification.

## Observation

By 2026-12-26 check deployment, verified saves, reuse, unresolved matches, manual recoveries, reversals and successful retrieval by original URL. Expect fewer optional issues left in the inbox and zero wrong editions, duplicate notes or unverified removals.
