# Change proposal: Where to keep a bookmark after its summary is verified

## Summary

Let the bookmark policy choose what happens to an intake item after Verify confirms a completed summary. The choices are to keep it in place, move it to a private archive collection, or send it to the provider's Trash. The summary remains available by source address in the notes. An absent setting means keep.

This draft covers newly verified completions in ordinary bounded batches after adoption. Independent review and the user's final design approval precede implementation. Enabling an individual policy requires separate verification and approval.

## Recorded need

The archive feasibility run of 2026-12-06 identified a practical reason to move a bookmark once its summary can be retrieved independently. The production markers run on that date showed why existing markers, including earlier names, must survive a move. The X API bookmark run on the same date recorded complete and held results in one batch. The distinction matters when a bookmark is about to leave intake.

Feedback on the notes as the source of truth and on intake scope (2026-12-05), and on test marker names (2026-12-06), explains three constraints. Results belong in the notes, collections can have purposes outside intake, and a marker's meaning survives a rename. This change serves the principles of adopting a mechanism from recorded need, keeping personal rules in the notes, re-reading shared state before writing, and designing for later retrieval.

## Policy and eligibility

Add an optional disposition setting to the existing bookmark policy template. Accept exactly one of `keep`, `archive`, or `trash`. A missing setting or explicit `keep` requires no new provider capability or disposition write. For `archive`, require one existing destination identified unambiguously by its stable collection ID in the connected account. Verify it is private, unshared, writable, outside intake, and distinct from Trash and the source. Exclude the archive destination from every intake scan, count and selection, including when Collections is `all`. An explicit intake list that includes the destination is a configuration error. Trash is always outside intake. Invalid settings, unresolved destinations or unsupported configured operations stop the run at preflight and are reported.

Only the transition through Verify to `summary / completed / verified` in a newly selected, post-adoption attempt can authorize an intent. Carry the originating policy and attempt across an interruption. Existing rows and markers supply history only. Never scan old completions for migration or infer intent from a legacy row. A separate, explicit request would be needed to design a migration. A fresh reprocessing request uses existing Scan, Select, batch limits and answer rules. This includes an eligible between-run marker removal when policy specifies retry. An archived item must first return to eligible intake to be selected again. A review, partial, failed, deferred, conflicted or unverified outcome cannot start disposition.

## Proof before a write

1. Run Result, Mark and Verify in their existing order. Keep their marker-removal, stale-marker, earlier-name, shared-collection and replacement-consent rules. Bind the verified row to provider, account, stable item ID, original collection, saved address, marker and result path. Two items saving one address have independent rows.
2. Re-read the persisted summary note. Its configured address field must match the current bookmark under Summary Recall's same-address rule. Apply Summary Save's **Checked-note evidence** to the retained note. Its first body line must support a whole read and a completed summary saving row must match the source, name that path directly or as a replacement, and have a numeric removed count. An exists-only row, a bookmark row or a check of fresh source text cannot prove the retained note.
3. For expanded X require Verify's complete, attempt-specific X coverage record and recheck all named notes. Account for the whole parent, required inspected images, all direct candidates, read non-document references and every required first-hop document. For a reused child, follow the reference to its completed child and actual saving/check rows and compare the retained address and note-byte digest. For an Article, require the proven relation and canonical Article identity, verified carrier mapping where applicable, complete body and required cover/inline image evidence, and the checked child note at its proven address. Apply Summary's replacement receipts and partial-stop rules. Unknown quote coverage where required, a pending child or an alias alone leaves proof incomplete. Disposition reads the evidence already earned. It grants no new source fetch, replacement or spend.
4. Immediately before sending, re-read the policy, item by ID, evidence and collection metadata. Require the same authorized mode and destination, connected account, eligible private intake collection, address and verified marker. Compare the item with the verified observation for intervening edits. Respect all exclusions and hold on changed, missing or ambiguous evidence. Even permission to mark shared items grants no permission to remove them. Recheck the configured mode for unattended use and its existing scope and one-run-at-a-time authorization.

## One item, one intent

Keep the summary outcome and the disposition state in the same private run record. A move failure leaves the checked note and the verified summary outcome available. Write the intent durably with the completion row before any disposition request. Record the item identity, attempt and source, summary path and proof references, originating policy choice, original and intended collection, verified marker, observed item version or time when available, and intent time. For keep, record the choice and finish. For archive or Trash, distinguish prepared, possibly sent, verified at destination, and held. Record the possibly-sent state durably **before** sending. Update the record after reading the response and after verification, including times, observed collection, evidence of conflicts, and any decision needed. Keep private note paths and reasons in the ledger.

| Choice | Raindrop request after the final read | Evidence of arrival |
| --- | --- | --- |
| Keep | None | Verified completion and policy choice |
| Archive | Single-item `PUT /raindrop/{id}` with only `{"collection":{"$id": destinationId}}` (substituting the numeric ID) | Fresh single-item GET shows the recorded destination |
| Trash | Single-item `DELETE /raindrop/{id}` on the eligible source item, sending it to Trash | Fresh single-item GET shows the provider's Trash collection |

Use `GET /raindrop/{id}` on the same account for each observation. Check identity, address, marker set and preserved user fields as well as collection. The marker PUT remains tags-only and separate from the collection-only PUT. Never submit tags, content, highlights or other user fields with a move. Never issue DELETE against an item in Trash or empty Trash. Bulk endpoints can affect multiple matches and cannot establish each item's guards. Use only the single-item operations above. Raindrop supplies no conditional update for this sequence. Pre- and post-reads can detect some concurrent edits, but an edit can still land between them. [Single raindrop](https://developer.raindrop.io/v1/raindrops/single) · [Multiple raindrops](https://developer.raindrop.io/v1/raindrops/multiple)

## Recovery and reporting

Read outstanding intents from the scoped ledger before ordinary selection, including intents attached to completed rows. Use the existing overlap checks and superseding recovery rows. Read only that known item by ID to reconcile an outstanding disposition even after it leaves intake. This narrow lookup neither lists excluded collections nor selects their items. Preserve the original intent and link the new observation to it.

- For a prepared intent positively known to precede dispatch, apply all guards again before sending once. If policy changed or was revoked, cancel the unsent intent and report it. A later policy never upgrades keep, retargets an intent, or authorizes sending an old request under new terms.
- For a possibly sent request, including timeout, lost response, rate limit or crash, use a fresh GET before drawing a conclusion. A matching item at the exact intended destination with intact evidence verifies its observed location. Record unknown attribution if the response was lost. A success response alone, a missing item in the scan, a 404 or denied access proves no arrival.
- If the item is still at source, elsewhere, edited or unreadable, or policy has changed during an unresolved attempt, keep the observations and hold for the user. A revoked policy permits only reconciliation within current read authority. When even read authority is lost, stop and report the last evidence. Never automatically replay an ambiguous PUT or DELETE, repeat Mark, move an item back, restore a trashed item, or change a marker to compensate. Hold even when a possibly sent request was recorded just before a crash and may never have reached the provider.
- Report completed summaries with their result paths separately from counts of kept, verified archive, verified Trash and held dispositions. Give the last confirmed location, intended destination and precise missing evidence for each hold. Stop the item on a conflict. Stop further provider writes on loss of account, policy validity or provider access. Preserve completed work and outstanding intents for read-back.

## Implementation and acceptance

After final design approval, update the existing bookmark procedure's stages, provider mapping, ledger, trials, tool scope and invariants, its policy template, runtime adapter and README skill description together. Preserve the adapter's token handling and marker retry contract. A generic HTTP retry must never replay a disposition write. Use the existing reader, note ledger and provider operations. Additional executable code would require a separately recorded need.

Before enabling a live policy, exercise the following cases with synthetic notes, rows and provider responses. Keep the resulting request sequences and rows for independent inspection.

| Trial | Expected observation |
| --- | --- |
| Missing policy setting, explicit keep, old completion, review or partial | Zero disposition writes. Old completions consume no batch slots on that basis. |
| Fresh verified archive and Trash, including two saves of one URL | Exactly one single-item mutation for each authorized ID, with markers and user data preserved and location read back. |
| Mismatched address, partial note, exists-only evidence, changed child digest or unproved Article identity | Zero removal requests. The report identifies the failed proof. |
| Shared or excluded source, public or ambiguous destination, archive under all, item already in Trash | Zero writes to these items. The destination and Trash never enter intake. |
| Crash before dispatch, lost reply after dispatch, read-back denied, concurrent move or marker removal | Recover from the row by ID, including outside intake. Verify arrival or report the hold. Zero ambiguous replays or rollbacks. |
| Policy revoked or destination changed mid-run, legacy row, explicitly requested fresh processing | Old authority cannot start a move. Fresh selection follows existing bounds and conflict guards. |

Observe by **2026-12-20**. Count newly verified eligible summaries by policy choice, confirmed arrivals, holds by reason, and cases where the retained summary could be retrieved by source address after intake exit. Check for false confirmations, unintended removals, duplicate writes, marker or user-field changes, and automatic processing of historical completions. The expected effect is one read-back-confirmed arrival per successful requested removal and zero of those faults. Report synthetic and authorized live observations separately, with the number of eligible cases in each. If none occurred, record that the live effect is still unmeasured.
