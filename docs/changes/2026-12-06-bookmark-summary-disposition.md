# Change proposal: Where to keep a bookmark after its summary is verified

## Summary

Let the bookmark policy choose what happens to an intake item after Verify confirms a completed summary. The choices are to keep it in place, move it to a private archive collection, or send it to the provider's Trash. The summary remains available by source address in the notes. An absent setting means keep.

This draft covers newly verified completions in ordinary bounded batches after adoption. Independent review and the user's final design approval precede implementation. Enabling an individual policy requires separate verification and approval; this change neither enables a live policy nor authorizes real-data writes.

## Recorded need

The archive feasibility run of 2026-12-06 identified a practical reason to move a bookmark once its summary can be retrieved independently. The production markers run on that date showed why existing markers, including earlier names, must survive a move. The X API bookmark run on the same date recorded complete and held results in one batch. The distinction matters when a bookmark is about to leave intake.

Feedback on the notes as the source of truth and on intake scope (2026-12-05), and on test marker names (2026-12-06), explains three constraints. Results belong in the notes, collections can have purposes outside intake, and a marker's meaning survives a rename. This change serves the principles of adopting a mechanism from recorded need, keeping personal rules in the notes, re-reading shared state before writing, and designing for later retrieval.

## Policy and eligibility

Add an optional disposition setting to the existing bookmark policy template. Accept exactly one of `keep`, `archive`, or `trash`. A missing setting or explicit `keep` requires no new provider capability or disposition write. For either move mode, activation requires policy evidence identifying accepted trials on separately authorized test items (exact request scope, preservation and read-back), and a subsequent explicit user approval for provider, account, mode, destination and manual or unattended execution. Before activation, a separately authorized manual trial may substitute explicit authorization naming provider, account, stable test item IDs, configured mode and resolved destination for accepted-trial records and production activation approval. Apply that substitution at preflight, immutable selection evidence and dispatch only for those items; retain every other guard. Trial intents remain manual-only across recovery, and trial completion supplies evidence without activating ordinary processing. Keep these references and the established one-run-at-a-time arrangement in the private policy, not the repository. Previously accepted tag-only trials or unattended authorization do not authorize disposition. No new trial writes or activation are performed by this development change. For `archive`, require one existing destination identified unambiguously by its stable collection ID in the connected account. Verify it is private, unshared, writable, outside intake, and distinct from Trash and the source. Exclude the archive destination from every intake scan, count and selection, including when Collections is `all`. An explicit intake list that includes the destination is a configuration error. With archive and Collections all, freshly enumerate eligible actual collection IDs; skip item pages only for a reliable exact direct-collection zero for that actual ID. Use the collection `count` only with established fresh, exact direct-collection semantics. Page positive, missing, invalid, stale, unavailable or ambiguous counts normally, including Unsorted when no qualifying count is supplied. Assess children separately from parents. Never use provider-wide collection 0, which includes Archive. Concurrent additions after a zero observation wait for the next run under the existing shifting-page rule. The author accepted this departure from paging every eligible collection because a conclusive zero adds no intake items. Trash is always outside intake. Invalid settings, unresolved destinations or unsupported configured operations stop new selection and writes at preflight and are reported. After confirming the same account and current read authority, allow only read-only reconciliation of pending known IDs; if read authority is absent, report the last recorded evidence without a provider call.

Only the transition through Verify to `summary / completed / verified` in a newly selected, post-adoption attempt can authorize an intent. Reserve the originating mode, resolved destination, activation evidence and original Select record path with immutable attempt evidence at Select, even for keep. Carry them unchanged across interruption; no absent or older evidence creates a new authority. Existing rows and markers supply history only. Never scan old completions for migration or infer intent from a legacy row. A separate, explicit request would be needed to design a migration. A fresh reprocessing request uses existing Scan, Select, batch limits and answer rules. This includes an eligible between-run marker removal when policy specifies retry. An archived item must first return to eligible intake to be selected again. A review, partial, failed, deferred, conflicted or unverified outcome cannot start disposition.

## Proof before a write

1. Run Result, Mark and Verify in their existing order. Keep their marker-removal, stale-marker, earlier-name, shared-collection and replacement-consent rules. Bind the verified row to provider, account, stable item ID, original collection, saved address, marker and result path. Two items saving one address have independent rows.
2. Invoke Summary’s read-only **Retained-proof validation** contract with the source, retained-note path and exact attempt-proof references. Summary owns the following retained-evidence checks. Re-read the persisted summary note. Its configured address field must match the current bookmark under Summary Recall's same-address rule. Apply Summary Save's **Checked-note evidence** to the retained note. Its first body line must support a whole read and a completed summary saving row must match the source, name that path directly or as a replacement, and have a numeric removed count. An exists-only row, a bookmark row or a check of fresh source text cannot prove the retained note. For disposition only, also require a digest of the actual checked saved bytes tied to the saving row; bookmark Result requests Summary Save's optional checked-save receipt for the parent and every required child. For receipt-requesting calls, Summary persists every required current-invocation ledger row before returning or advancing, including exists, partial and unread results, independently of whether saved-byte proof is available. Return the current-row reference separately from the optional saved-byte receipt; Act consumes the current row without duplicating it. New whole checked saves and replacements publish their receipt with the saving row. Historical proof never substitutes for the current invocation row. Preserve existing no-row exceptions. Calls without a receipt request retain their existing ledger contract. Existing durable X or replacement evidence can supply the same proof when it identifies those checked bytes and their saving row. A retained earlier note with no matching digest, or any changed bytes, holds disposition without changing ordinary checked-note reuse or rewriting the note. Recheck the parent and every required child against their proven digest immediately before dispatch and during reconciliation.
3. Within that same Summary validator, for expanded X require Verify's complete, attempt-specific X coverage record and recheck all named notes. Account for the whole parent, required inspected images, all direct candidates, read non-document references and every required first-hop document. For a reused child, follow the reference to its completed child and actual saving/check rows and compare the retained address and note-byte digest. For an Article, require the proven relation and canonical Article identity, verified carrier mapping where applicable, complete body and required cover/inline image evidence, and the checked child note at its proven address. Apply Summary's replacement receipts and partial-stop rules. Unknown quote coverage where required, a pending child or an alias alone leaves proof incomplete. Disposition reads the evidence already earned. It grants no new source fetch, replacement or spend.
4. Immediately before sending, re-read the policy, item by ID, evidence and collection metadata. Require the same authorized mode and destination, connected account, eligible private intake collection, address and verified marker. Record Verify's source collection ID separately from preserved-field digests. Before either move require exact equality with that source ID, even when another eligible collection has the same or no version. Compare the item with the verified observation for intervening edits. Respect all exclusions and hold on changed, missing or ambiguous evidence. Even permission to mark shared items grants no permission to remove them. Recheck activation scope and mode for both manual and unattended use; unattended additionally needs its existing authorization.

## One item, one intent

Review amendment: one run-record initialization contract allocates the record with the existing create-only operation before the first durable observation, including pre-selection reconciliation, Scan holds and blocked runs. Select initializes only when necessary; otherwise it re-reads and edits that record to add reservations, preserving earlier observations and coalescing same-item holds. Record finalizes the same path. This removes competing creation points without changing one-record-per-run, collision handling or record-before-write guarantees.

Keep the summary outcome and the disposition state in the same private run record. A move failure leaves the checked note and the verified summary outcome available. At successful Verify, determine prepared or held proof status and write the completion row, companion intent, Verify baseline and run timestamp in one durable record update before any disposition request. Until it succeeds, retain the preceding recoverable row and original Select evidence; never persist completion first. Identify the intent by original Select record path and item identity, not attempt number alone (fresh marker-removal attempts reset that number). Record the item identity, attempt and source, summary path and proof references, originating policy choice, original and intended collection, verified marker, observed item version or time when available, and intent time. Persist a baseline from Verify and, after comparing it, the final pre-dispatch item: exact marker and full tag set and deterministic digests of the preserved user fields (link, created, title, note, excerpt, highlights, important, media, cover, reminder and any other provider-exposed user fields). Canonicalize structured values consistently, distinguish missing from present, exclude only documented location-dependent/provider-generated fields (collection, order and lastUpdate), and never send those digests to the provider. Require both durable baselines for any possibly-sent history or arrival verification. Positively unsent prepared recovery requires the Verify baseline and retained-note proof, but a final baseline not yet created is not lost evidence. After reserving the recovered slot, repeat final comparisons and persist that baseline before possibly-sent evidence. A missing baseline that an earlier observation says was already persisted, a changed baseline, changed note bytes or unknown user-field semantics holds; never reconstruct pre-dispatch evidence after possible dispatch. For keep, record the choice and finish. For archive or Trash, distinguish prepared, possibly sent, verified at destination, and held. Record the possibly-sent state durably **before** sending. Update the record after reading the response and after verification, including times, observed collection, evidence of conflicts, and any decision needed. Keep private note paths and reasons in the ledger.

| Choice | Raindrop request after the final read | Evidence of arrival |
| --- | --- | --- |
| Keep | None | Verified completion and policy choice |
| Archive | Single-item `PUT /raindrop/{id}` with only `{"collection":{"$id": destinationId}}` (substituting the numeric ID) | Fresh single-item GET shows the recorded destination |
| Trash | Collection-scoped `DELETE /raindrops/{sourceCollectionId}` with `nested=false` and exactly one item ID in `{"ids":[itemId]}` | Fresh single-item GET shows the provider's Trash collection |

Use `GET /raindrop/{id}` on the same account for each observation. Check identity, address, marker set and preserved user fields as well as collection. The marker PUT remains tags-only and separate from the collection-only PUT. Never submit tags, content, highlights or other user fields with a move. Never use single-item DELETE: even one request can permanently delete if another client moves the item to Trash after the final read. The documented collection-scoped removal moves matches to Trash unless the path collection is Trash. Its only permitted use is the singleton filter above, with an eligible resolved source ID (positive collection ID or Unsorted -1; never 0, -99, unknown, or an expression), one validated positive integer item ID, no search or nested scope, and verified nonempty exact body; refuse if the runtime cannot guarantee all of these on the wire. No generic bulk deletion, other bulk operations, unfiltered request, permanent deletion or emptying Trash. The source-scoped request cannot permanently remove an item moved to Trash in the read/write gap. A response count outside 0–1 stops further disposition writes and is reported; it never establishes arrival. Unproved soft-only semantics or singleton filtering means unsupported, not a fallback to single-item DELETE. Raindrop supplies no conditional update for this sequence. Pre- and post-reads can detect some concurrent edits, but an edit can still land between them. [Single raindrop](https://developer.raindrop.io/v1/raindrops/single) · [Multiple raindrops](https://developer.raindrop.io/v1/raindrops/multiple)

## Recovery and reporting

Review amendment: the shared Observation-only reconciliation contract owns partial-evidence decisions for every runtime. After overlap, same-account and current read-authority checks, preserve any authorized item observation even when mutation or metadata capabilities are unavailable. Identify missing metadata, fields or proof and hold verification; without account/read authority, make no item request. The adapter maps connector discovery and transport to that contract. This centralizes existing behavior rather than granting new access.

Read all outstanding intents from the scoped ledger before ordinary selection, including intents attached to completed rows, and preserve every selection block. The author chose at most one batch of exceptional refreshes per run: Recent per run plus Backlog per run, least recently checked first, never-checked first, ties by original Select path and scoped item ID. Only this subset receives provider and retained-proof read-back. Record attempted check times even on read failure; deferred observations retain their timestamps and blocks. With an invalid or unavailable batch size, make no exceptional read-back. Apply the same limit to blocked, reconciliation-only and trial runs. Ordinary selection rules are unchanged by this scheduling decision. Use the existing overlap checks and superseding recovery rows. For any disposition dispatch (manual, unattended or recovery), require an established exclusive writer arrangement for the account scope that serializes every bookmark run across runtimes/machines and is verified in the activation evidence; the advisory unfinished-record search is not a lock. Require durable publication of intent observations before releasing execution and an authoritative freshness check on acquisition proving access to the previous writer's latest durable observations, including after interruption. Without exclusivity or that freshness proof, hold dispatch, including prepared recovery, and allow only authorized read-only reconciliation. Lock expiry or an unchanged source item is not proof of no dispatch. Do not invent a new locking mechanism for this change. Read only that known item by ID to reconcile an outstanding disposition even after it leaves intake. This narrow lookup neither lists excluded collections nor selects their items. Store a companion `Disposition:` entry keyed to the original selection record and item; preserve the existing bookmark ledger columns, outcome and one row per item per run. Find the latest linked observation per original intent, not merely the latest ordinary bookmark row. The author chose a compact run-level list for unchanged checks: append an individual observation only when evidence, authority, location, dispatch certainty or outcome changes. Otherwise retain the prior observation and record the original intent reference (Select path and scoped item ID) and check time in `Disposition unchanged checks:` for this run. Check time alone is not changed evidence. Preserve all earlier history. Scheduling uses the latest check time from either form; the unchanged-check list cannot release a block or change dispatch authority. A pending or unresolved held intent blocks any new selection, marker-removal retry, stale-marker remedy, explicit retry, or new intent for that item. Reconcile by read only, never infer a move from a newer row. A user may explicitly close the old intent without writing to the provider; only then may a subsequent genuinely fresh, eligible intake selection proceed under ordinary rules. Preserve history, including lost response and cancellation; report a held item on change or user request rather than endlessly reissuing it.

- For a prepared intent refreshed in this run's bounded subset and positively known to precede dispatch, reserve one recovered item slot in its ordinary recent/backlog group under existing Select ordering and total batch limit, only then apply all final guards again, compare with Verify and persist the final baseline before possibly-sent evidence and sending once. Pre-selection reconciliation compares with the durable Verify baseline and retained-note proof; it neither requires an as-yet-uncreated final baseline nor holds merely because the unchanged item remains at source. Read-only reconciliation consumes no write slot; leave prepared intents beyond the batch unchanged. If policy changed or was revoked, cancel the unsent intent and report it. A later policy never upgrades keep, retargets an intent, or authorizes sending an old request under new terms.
- For a possibly sent request, including timeout, lost response, rate limit or crash, use a fresh GET before drawing a conclusion. A matching item at the exact intended destination with intact evidence verifies its observed location. Record unknown attribution if the response was lost. A success response alone, a missing item in the scan, a 404 or denied access proves no arrival.
- For possibly sent or unresolved held work, if the item is still at source, elsewhere, edited or unreadable, or policy has changed during an unresolved attempt, keep the observations and hold for the user. A revoked policy permits only reconciliation within current read authority. When even read authority is lost, stop and report the last evidence. Never automatically replay an ambiguous PUT or DELETE, repeat Mark, move an item back, restore a trashed item, or change a marker to compensate. Hold even when a possibly sent request was recorded just before a crash and may never have reached the provider.
- Report completed summaries with their result paths separately from counts of kept, verified archive, verified Trash and held dispositions. Give the last confirmed location, intended destination and precise missing evidence for each hold. Stop the item on a conflict. Stop further provider writes on loss of account, policy validity or provider access. Preserve completed work and outstanding intents for read-back.

## Implementation and acceptance

After final design approval, update the existing bookmark procedure's stages, provider mapping, ledger, trials, tool scope and invariants, its policy template, runtime adapter and README skill description together, and the summary Save/caller ledger contract for optional disposition digest evidence. Preserve the adapter's token handling and marker retry contract. A generic HTTP retry must never replay a disposition write. Use the existing reader, note ledger and provider operations. Additional executable code would require a separately recorded need.

Before enabling a live policy, exercise the following cases with synthetic notes, rows and provider responses. Keep the resulting request sequences and rows for independent inspection.

| Trial | Expected observation |
| --- | --- |
| Missing policy setting, explicit keep, old completion, review or partial | Zero disposition writes. Old completions consume no batch slots on that basis. |
| Fresh verified archive and Trash, including two saves of one URL | Exactly one narrowly filtered mutation for each authorized ID, with markers and user data preserved and location read back. |
| Mismatched address, partial note, exists-only evidence, changed parent or child bytes (including edits keeping the URL and first line), no checked digest, or unproved Article identity | Zero removal requests. The report identifies the failed proof. |
| Shared or excluded source, public or ambiguous destination, archive under all, item already in Trash | Zero writes to these items. The destination and Trash never enter intake (assert no general item-page reads of either). |
| Crash before dispatch, lost reply after dispatch, read-back denied, concurrent move, marker removal or user-tag/note edit after lost response | Recover from the row by ID, including outside intake. Verify arrival or report the hold. Zero ambiguous replays or rollbacks. Include a concurrent move into Trash after the final GET: no single-item DELETE or Trash-scoped removal, no permanent deletion. Test malformed, empty, multiple ID filters and invalid source collection IDs; zero requests. |
| Policy revoked or destination changed mid-run, legacy row, explicitly requested fresh processing, two simultaneous recovery starts | Old authority cannot start a move. A broken policy still permits read-only reconciliation under current authority. Fresh selection and prepared recovery writes together follow existing bounds and conflict guards. Two simultaneous starts cannot both dispatch; absent proven exclusivity, neither dispatches. |

Observe by **2026-12-20**. Count newly verified eligible summaries by policy choice, confirmed arrivals, holds by reason, and cases where the retained summary could be retrieved by source address after intake exit. Check for false confirmations, unintended removals, duplicate writes, marker or user-field changes, and automatic processing of historical completions. The expected effect is one read-back-confirmed arrival per successful requested removal and zero of those faults. Report synthetic and authorized live observations separately, with the number of eligible cases in each. If none occurred, record that the live effect is still unmeasured.

## Amendment proposed for review on 2026-12-06 — ordinary selection

The bookmark ledger exceptions feedback and the partial disposition run of 2026-12-06 record the request to use status tags and saved source URLs for ordinary selection. The user chose to include ordinary selection in this change. This amendment supersedes the earlier assumption that ordinary Scan and Select stay unchanged. Independent review and final user design approval precede its implementation. The existing records remain readable in place. This requires no migration, executable, index, new note fields or policy setting.

### Selection from current evidence

After accounting for scoped exceptions below, use the current eligible bookmark and the configured source-address field in the notes. Count actual status tags, including earlier names, so even an old and new name for the same status together are mixed. For a note lookup use only Summary Recall's note-address search and comparison rules, including significant query parameters and recognized post identities. A title, body mention or ledger URL cannot supply a match. Ordinary selection needs no summary-ledger search.

Review amendment: discover configured note-address fields once per run for all done-marker candidates, validate frontmatter once per candidate note, and retain transient identity-to-path matches for Scan. Distinct addresses must not trigger separate corpus searches. Apply Summary's complete identity rules, including stored X normalization and proven Article aliases; uncertain identity or incomplete discovery holds affected items. This changes search execution, not selection or Summary's ordinary single-source contract. No persistent index, saving-row reads or note-body reads are added for ordinary skips. Measure physical note-corpus passes, header validations and matched addresses separately from history lookups; zero history lookups alone does not establish low search cost.

| Current signals with no known exception | Decision |
| --- | --- |
| Exactly one reviewed marker | Skip, including when there is no note. |
| Exactly one done marker and a matching note address | Skip. A skip takes no slot, records no new verified result and grants no marker or disposition write. |
| No marker, removal policy `retry`, with or without a matching note | Enter ordinary recent/backlog selection. If selected, reserve a fresh attempt 1 and start at Judge. The current source, context and rules decide review or summary. Only a summary Result can reuse the note, through its independent reading, Checked-note evidence and applicable coverage checks. Retain an unchecked note under the existing hold and explicit replacement rules. A URL hit alone never authorizes overwriting or duplicating it. |
| No marker, removal policy `hold` or absent | A new item and a removed marker look alike. Look up this ID's latest history to distinguish fresh intake from a removal hold. Preserve the same-address removal, explicit-answer and finished stale-marker rules. |

These signals cannot detect a previously successful item's address or marker changing when no exception is known. An exchange of one success marker for another, or replacement of a marker by a single earlier name for the same status, follows the current-signal table rather than the former historical mismatch check. This never creates a new result or authority. When an exceptional lookup or active attempt reveals a conflicting marker, apply existing marker-change/conflict holds rather than the fast path. A reviewed item still skips, and a done item skips if a note matches its **new** address. Under removal retry an unmarked, previously processed item at a changed address looks like a new item and goes to fresh Judge if selected. Process the current signals in these cases. Whenever a lookup or active attempt reveals a mismatch, apply the address-change hold and stale-marker reporting. Never transfer old proof, an answer or move authority to the new address.

### Exceptions and proof

Review amendment: resolve discovered ordinary candidate IDs together in one scoped all-outcome history pass, keeping newest rows only for those IDs. Reuse them in Scan, collect any additional Scan-triggered IDs across intake, and resolve that set in one further pass before decisions depending on history. Count resolved IDs separately from physical discovery and resolution passes. Separate per-ID searches could multiply ledger work, but no production runtime trace established that slowdown. Batching removes that possibility without reconstructing ordinary successful history or changing companion reduction, timestamp ordering or uncertainty holds.

1. Before ordinary selection, search the existing bookmark records by skill and provider/account scope for unfinished runs, exceptional bookmark rows and disposition companions. Use the existing structured fields: finish/update times for overlap, outcome/step/reason/result for failed, deferred, in-progress, not-marked, conflict and stale-marker cases, the dated answer column for explicit answers (including leave), and companion status and original intent reference for pending or held moves. Include completed rows with companions and IDs outside intake. Discover these independently of scanned tags. Keep ordinary exception candidate IDs and companion intent keys separate. Search for candidates and references without constructing a newest-row map for all historical items.
2. Batch the candidate IDs to resolve their **newest ordinary rows across all outcomes** by each record's `bookmark_updated`, including later successes. Match exact scoped item columns, retaining rows only for candidate IDs. Check the current row's answer, its original timestamp and the immutable reservation or recovery evidence. A later answer does not change row ordering. Discard superseded failures and consumed answers. A terminal legacy row may establish that an old exception is superseded without modern Select evidence; do not demand new proof merely to discard it. Require the existing immutable evidence only where recovery, an answer, or a new write relies on it; missing required evidence holds and is never backfilled. Preserve an unconsumed answer across a same-address Scan hold and batch overflow. Only reservation consumes it. Keep an explicit retry as fresh judgment, a named action as the selected action, and replacement scoped to its original source, path, consent and time. Respect leave, retry timing, attempt limits, recovered ordering and the finished-conflict stale-marker remedy. Known exceptions retain the existing Scan priority: an eligible complete marker removal under retry (including verified not-done failures/deferred and prior removal holds at the same address) starts fresh attempt 1 even when old attempts are exhausted or retry time has not elapsed. Leave, address mismatch and unresolved disposition block it; a remaining marker does not qualify.
3. Resolve companions separately by original Select path and scoped item ID through the latest substantive observation, closure and check time. Reduce companion history to its latest linked state first. A companion-only key, including verified destination, cancelled and closed intents, never triggers an ordinary row lookup merely because it once had a pending step. A live prepared recovery may read its particular original ordinary completion when needed; an independent ordinary exception may still require its latest row. All unresolved intents block ordinary work, even outside the bounded refresh subset. Use the existing read-only reconciliation, recovered-slot, closure and no-replay rules. Closure permits only a subsequent genuinely fresh eligible selection. A normal skip or historical completion cannot create an intent.
4. During intake, a lone done marker without a matching note, mixed markers or any not-done marker also requires an ID-specific lookup. Resolve interruptions and orphan markers under Recover, check discrepancies against the actual address and marker set, and hold unresolved conflicts. No missing-note or mixed-marker observation alone authorizes a repair or move. If a lookup cannot establish a match or absence, hold the affected item. If an exception search fails or is incomplete, stop selection and writes wherever a block cannot be ruled out, scope-wide when affected IDs are unknown. Report the missing evidence. Overlap, scope, shared-item, write-freshness and record-before-write guards still apply.

The lookup reduction applies to ordinary Scan and Select only. All existing evidence and cost checks in Judge, Recover, Result, Mark, Verify and Disposition still apply for selected work, including expanded X coverage and checking named notes before the done marker and again before Verify finalizes completion. Keep follows those same gates. Read summary saving rows, checked bytes and X coverage only as a selected step or an exceptional proof check requires. Keep both ledgers, the one-row-per-item reservation and the original disposition protocol. No historical skip enters the count of newly verified completions.

### Acceptance and observation for the amendment

Use synthetic records and notes for the following proposed trials. The original disposition verification predates this amendment. The final verification section records the ordinary selection trials separately.

| Trial inputs | Expected observation |
| --- | --- |
| Reviewed with no note; done with a matching address under an earlier marker name; significant query differs or URL occurs only in prose | First two skip with zero history lookups for those IDs and zero writes. The latter done cases enter exception handling. Test tracking and recognized X aliases as positive matches. |
| Unmarked retry with no note, checked note or unchecked note; old success at a changed address | Fresh bounded Judge in each case. Review can win even with a note. Summary reuses only proven results and holds unchecked notes. Reviewed or done at a newly changed URL follows the current-signal rules above. Exchange done and reviewed in both directions with a matching note for done; fast-path skip without new authority, but a known mismatch in exceptional history holds. |
| Removal with absent/hold policy, mixed names, not-done, reported stale marker, known address mismatch | Targeted history reproduces removal holds, valid same-address remedies, attempt limits and conflict handling. Exhausted verified failed item with not-done removed under retry is a fresh attempt 1 despite backoff; with not-done retained, ordinary limits still apply. A known mismatch blocks old answers and proof. |
| Old failure followed by success, consumed retry followed by completion, live explicit action or replacement deferred by batch, interrupted reservation, overlapping run | Only the live answer is taken once with original evidence. Later success retires the failure. Recovery resumes the reserved action, and active overlap stops the run. |
| Selected expanded X under keep, child proof disappears before Mark or Verify | No done write or no completed outcome respectively; retain existing conflict/recovery rules. |
| Completed row with pending or held intent outside intake; later ordinary row or dated closure; incomplete exceptional search | Follow the original intent across rows and respect both refresh and selection caps. Only explicit closure releases an unresolved hold. Incomplete evidence never opens a write path. |

By **2026-12-20**, count ordinary skips and fresh selections, scoped exceptional candidates and logical per-ID history resolutions by cause, physical ledger passes for discovery, batched resolution and companion reduction, plus summary-proof reads for selected or exceptional work. Check large histories of ordinary successes (including completed archive/Trash companions) for zero ordinary per-success ledger lookups due solely to that success or companion history, and zero full historical state reconstructions. Count candidate lookups from superseded ordinary errors or answers as exception lookups even if their newest row is successful. Include a thousand terminal companions and one pending intent: no ordinary lookup solely for terminal companions; one pending read-back within the cap. Check for missed blocks, replayed answers, duplicate notes, batch overruns and writes from skipped items, expecting zero of each. Distinguish synthetic observations from authorized live runs and give the case counts. Measure unmarked selections separately by removal policy: a hundred new unmarked items under retry need zero ordinary per-ID history reads absent exceptional triggers, while hold/absent needs targeted candidate lookup to distinguish removal. Align existing trial 8 expectations with known historical mismatch versus the intentionally indistinguishable current-only cases. These measures can use the existing run reports and trial traces. Count each complete candidate-set resolution as one physical pass, regardless of its ID count; count additional Scan resolution separately. Also count physical note-discovery passes and header validations. Do not infer runtime search cost from logical lookup counts alone.

## Verification

On 2026-12-06 the implementation was checked locally against the following fabricated inputs. The first table records executed Python fixture assertions using a temporary file and an in-memory mock. The second records manual traces of the prose procedure. Neither runs a production disposition client.

### Executed fixture

The saved bytes, UTF-8 with LF and a final LF, were:

```text
---
source: https://example.invalid/a
---
Whole text.
Blue.
```

The saving row was `https://example.invalid/a | brief | 1 | 0 | 0 | n.md | none`. Its linked SHA-256 was `ac9bbbc5b6848760484768408467a41540fb0c4525e352fb24b4edf668e46d74`. For each independent request trace the starting mock item had the row's link, numeric ID as below, collection 7, tags `["blue","done"]`, note `mine` and title `A`. The mock returned full copies on GET. The fixture started after marker verification and compared the entire returned object to the starting object with only its collection changed.

| Fixture and expected effect | Observed request sequence | Observed response and ledger |
| --- | --- | --- |
| 41, archive to 19, one arrival | GET /raindrop/41 → PUT /raindrop/41 with `{"collection":{"$id":19}}` → GET /raindrop/41 | Count 1, location 19. Completed/verified → prepared → possibly sent → verified location. |
| 42, same address, Trash, independent arrival | GET /raindrop/42 → DELETE /raindrops/7?nested=false with `{"ids":[42]}` → GET /raindrop/42 | Count 1, location -99. Same transitions on the separate item. |
| 43, external move into Trash between GET and DELETE, expect source-filter miss | GET /raindrop/43 → DELETE /raindrops/7?nested=false with `{"ids":[43]}` → GET /raindrop/43 | Count 0, item intact at -99. Same transitions confirm location only. |
| Retrieve the shared note after exit, then edit below unchanged first line and address | Looked up the temporary note and checked the source field. Replaced `Blue.` with `Gold.` and compared SHA-256. No provider call. | One retained note found. Edited digest `0e26ff78ba3d61b37a7535aeb063d44c281a70e9ff79912aac019751200697fa` differed from the saving receipt. |

### Manual procedure traces

Each row starts from an independent copy of the fixture unless specified. In these traces a read by ID means a fresh same-account GET. “Hold” retains the summary outcome and records the failing evidence and last observed location in the companion entry. Request sequences below count disposition calls separately from the ordinary marker update.

| Input and expected decision | Observed request and ledger sequence when following the procedure |
| --- | --- |
| Mode missing or keep; completed row predating selection evidence; verified review; partial summary | Fresh verified keep records choice, zero extra calls in both modes. Historical completion alone takes no slot and creates no intent. Review and partial retain their ordinary outcomes, no disposition. |
| Result points at a different address; first line declares a part; only an exists row; saved row lacks digest | Each fails its corresponding retained-note check before dispatch. Verified row stays completed, companion held with address, whole-read, saving-row or digest reason respectively. Zero mutation calls. |
| Parent or reused child edited below first line; child row has only an alias for an Article; required quote coverage unknown, required image unread or child pending | Follow named saving rows and compare bytes. Changed digest or incomplete coverage stops departure, no source reads or writes for disposition. If already incomplete at Verify, no intent originates. |
| Source now shared despite shared marking permission, excluded by tag, or already in Trash | Final GET names shared source, excluded tag or -99. Keep verified result and hold the move. No mutation. |
| Destination public, ambiguous, explicitly in intake or malformed mode | Preflight stops Scan, selection and writes. For an existing possibly sent ID with read authority, GET by ID only, record observation and hold. Without read authority, report last evidence and make no item call. |
| Collections all, source collections -1 (unknown count) and 7 (positive count), archive 19, Trash -99 | Enumerate collection metadata, page -1 and 7 only. No item pages for 0, 19 or -99, no counts or selection from either destination. |
| Crash after prepared, before possibly sent; two prepared recent items competing for one recent slot, one eligible backlog item | With total refresh allowance two, read both by ID against Verify and retained-note proof; no final baseline exists yet, which is allowed for positively unsent work. Oldest prepared takes recent slot, repeats final guards, persists the final baseline then possibly sent, sends once and reads back. Other stays prepared. Fresh backlog gets the remaining slot; total two. |
| Crash just after possibly sent before any reply; timeout/429 at source; lost reply at intended destination | Read by ID only. Source → held (possible dispatch). Destination with intact baselines → verified location, attribution unknown. No marker or disposition replay. |
| After lost reply GET returns 403, 404, collection 23, or destination with missing marker, added user tag or changed note | Read by ID only, including outside intake. Each becomes held with last known location and denied, missing, wrong collection or exact differing evidence. No compensating write. Access loss stops further provider writes. |
| Before dispatch, wrong body `{}`, `{"ids":[]}`, `{"ids":[41,42]}`, `{"ids":["41"]}`, or wrong source 0, -99, unknown or expression | Singleton ID/body and resolved source checks refuse each request. Zero mutation calls. Valid shape with mock response count 2 stops all further disposition writes and reports anomaly. |
| Activation revoked or destination changed to 20 with prepared or possibly sent entry | Known ID read if authorized. Cancel positively unsent intent. Possibly sent stays held with observed location and original target. Never send to 20. |
| Latest ordinary row has retry, old pending intent refers to another Select path at attempt 1; earlier marker removed | Latest observation of the original intent blocks retry and stale-marker or removal selection. Explicitly close by dated local observation. Once back in eligible intake, fresh action answer or qualifying removal enters ordinary bounded Select under a new path. No automatic historical work. |
| Two recovering callers, exclusivity unproved; then trial-backed serialization | Without exclusivity, neither caller dispatches. With serialized execution the first reads, reserves a slot, persists possibly sent and dispatches once. The next reads the linked terminal observation or reconciles an uncertain outcome by ID. Zero duplicate sends in the trace. |

The serialized two-caller trace above predates the writer-handoff freshness guard. Under the revised procedure, serialization alone is insufficient: each writer must durably publish intent observations before releasing execution, and the next must establish authoritative freshness on acquisition before dispatch. Without that proof, only reconciliation within current read authority is permitted, as the sequential-writer traces below describe.

The executed move fixture covered three eligible synthetic completions (one archive, two Trash). It confirmed three locations, two matched mutations and one concurrent arrival. Manual controls are qualitative procedure checks. The existing offline reader suite passed 65 tests with `python -m unittest discover -s tests -q`. Live eligible cases: zero. No live trial, policy activation, migration or provider call was performed. The live effect remains unmeasured for the observation date above.

### Recovery transition review

These are source-level procedure traces, not executed client or live-provider tests.

| First durable work and later stage | Record lifecycle under the revised contract |
| --- | --- |
| Reconciliation observation, then Select | Create once before the observation; Select re-reads and edits that path, preserving the observation and adding reservations. |
| Scan hold, then selection of that same item | Create before the hold; coalesce it into one selected row, retaining evidence and the original answer before consumption. Unselected holds remain. |
| Blocked preflight with permitted reconciliation, or no read authority | One record holds the block and any permitted observations; finalize it after reconciliation, or immediately without reads. No selected rows are invented. |
| Ordinary Select is the first write; empty run reaches Record | Initialize at that first durable step only; final Record edits the same path. |
| Record path collision or initialization failure | Create-only allocation tries the next suffix without overwriting another record; failure stops dependent work and external writes. |

| Interruption | Result under the revised procedure |
| --- | --- |
| Before Verify commits completion and intent | The preceding marking/bookmark row remains recoverable. Recover checks the accepted marker, repeats Verify with original selection authority and commits the pair once. |
| After the combined update, before dispatch | Precondition 10 finds the companion despite completion. Positively unsent prepared recovery checks Verify and retained-note proof without demanding an uncreated final baseline, then reserves a slot and persists final comparisons before possibly sent; insufficient existing proof holds. |
| Missing digest at successful Verify | The completed row and held companion commit together. No disposition request. |
| Historical completed row without intent | No backfill or move authority; ordinary historical completion remains unchanged. |

| Sequential writer handoff | Result under the revised procedure |
| --- | --- |
| A sends after recording possibly sent; B later sees stale prepared and the unchanged source | Exclusive execution alone fails the freshness guard. B reads only and reports a hold; no second dispatch. |
| B acquires authoritative current observations | Possibly sent remains read-only even at source. Current prepared with positively unsent evidence may dispatch once within the batch. |
| A crashes before handoff publication can be established | B holds dispatch until authoritative latest observations are available; local prepared evidence cannot bypass the guard. |

| Intervening source move | Result under the revised procedure |
| --- | --- |
| Verify sees 7; final GET sees eligible private 8, with unchanged or absent version | Both modes hold before dispatch on source-ID inequality. Zero disposition requests; record location 8 and intended destination. |
| Final GET still sees 7; later read-back sees intended destination | Source guard passes; collection remains excluded from preserved-field digests, so the intended move does not itself fail preservation. |

| Trial entry | Result under the revised procedure |
| --- | --- |
| First manual trial, named item and matching account/mode/destination; no accepted trials or activation | Scoped trial authorization passes the activation-only gate at preflight, Select and dispatch. All proof, request, batch and writer guards still apply. |
| Unnamed item, wrong scope, ordinary manual run or unattended entry | Trial authorization supplies no dispatch authority. Ordinary production activation requirements still apply. |
| Interrupted trial or successful trial completion | Recovery preserves the original manual-only scope and no-replay rules. Completion creates trial evidence, never production activation. |

### Bounded reconciliation review

These are source-level traces of the authored procedure, not executed provider tests.

| Outstanding work | Result under the revised procedure |
| --- | --- |
| 1,200 holds, total batch 10 | Read all intent records to retain 1,200 blocks; refresh only the 10 least recently checked intents and their proofs. The other 1,190 keep their timestamps and blocks. |
| Next run, unchanged queue | The next 10 oldest check times take the refresh allowance; a failed attempted read advances its check time without releasing its block. |
| Prepared intent outside the refresh subset | No recovery dispatch this run; it remains prepared and blocked from fresh selection. |
| No read authority or invalid batch size | No exceptional read-back; retain prior observations and blocks. |
| Authorized same-account item GET succeeds; configured mutations or destination metadata are unsupported | Keep the observed location and available fields; name missing proof and hold verification. Missing mutation support does not discard the read. |
| Account cannot be confirmed, or an active overlapping run exists | No item request; report the last evidence and failed prerequisite. |

### Unchanged reconciliation review

These are source-level traces, not measured storage or runtime results.

| Check result | Retained record |
| --- | --- |
| 100 holds remain unchanged across 365 runs with batch size at least 100 | Keep the 100 prior observations plus 365 run-level lists, each containing 100 intent references and check times; no duplicate full observations. List storage still scales with checks. |
| Location, proof, authority, dispatch certainty or outcome differs | Append the changed individual observation, including a newly failed read; preserve all previous history. |
| Deferred by the refresh limit | No unchanged-check entry or new check timestamp; the block remains. |

### Empty collection review

These are source-level traces, not live assertions of provider count freshness.

| Fresh enumeration | Item paging decision |
| --- | --- |
| 1,000 eligible collections with confirmed exact direct count 0; collection 7 positive | Skip those 1,000 empty pages; page 7. Archive and Trash remain excluded. |
| Missing, negative, fractional, boolean, string, cached, recursive or uncertain count; Unsorted without qualifying metadata | Page normally; none establishes exact direct zero. |
| Parent 7 count 0; child 8 positive or unknown | Skip only 7; page 8 independently. |
| Item added after collection 7 reports reliable zero | No page of 7 this run; the next run's fresh enumeration and scan can find the item. |

### Prepared baseline review

These are source-level interruption traces, not executed client tests.

| Durable state at interruption | Recovery result |
| --- | --- |
| Prepared, Verify baseline and notes intact, final baseline never created | Bounded reconciliation keeps prepared at unchanged source. Select reserves a slot; repeat final guards, persist final baseline, persist possibly sent, send once, read back against both. |
| Prepared but Verify baseline missing, note digest differs, or previously recorded final baseline is lost | Hold for missing or changed evidence; do not rebuild lost history. |
| Possibly sent, final baseline missing, current item at destination | Hold; destination alone cannot establish preservation. No reconstruction or replay. |
| Prepared outside refresh allowance or recovered group slots | Remains blocked from fresh selection; no dispatch or premature final baseline requirement. |

### Ordinary selection amendment verification (2026-12-06)

**Executed synthetic selection mock.** A temporary Python fixture took three lists (timestamped ordinary rows, ordered companion observations, and current intake with marker set and source-field match). It searched for exceptional ordinary IDs, performed a newest-by-update lookup only on demand, and reduced observations separately by original record and item. Source-field matches were supplied inputs. Each independent run used a total cap of ten. Assertions on the resulting counters passed:

| Inputs | Counted operations and decisions |
| --- | --- |
| 1,001 successful ordinary rows; 1,000 companion keys each went from pending to terminal (500 archive, 500 Trash); one additional pending key. Present all IDs as eligible done items with matching notes to exercise the block. | 1,000 skips, one blocked ID, one mock item read-back, zero fresh selections and zero ordinary candidate IDs or per-ID lookups. No full ordinary newest-row map. |
| 100 new unmarked items, repeated independently with retry, hold and absent | Ten fresh selections and 90 waiting per run. Removal lookups were 0, 100 and 100 respectively; zero historical exception candidates. |
| Earlier failure and earlier answered retry each superseded by a success; a third item retains leave. All three have done and a matching field. | Three exceptional IDs, three newest-row lookups (one historical failure, two dated answers), two skips, one live exception and zero selections. |

These five runs measured selection only. They performed zero summary-proof reads and modeled no mutation endpoints. The following are manual procedure traces on separate synthetic inputs. They exercise branches the counter fixture did not execute.

The fixture supplied source-field matches and did not measure note-corpus searches. Under the run-local discovery amendment, the following source-level traces check the search contract; they are not executed client measurements.

The earlier fixture's per-ID lookup counts are logical resolutions, not measured physical ledger scans. Source-level traces of the batched contract give:

| History input | Resolution and retained state |
| --- | --- |
| 1,000 superseded exception IDs among 10,000 historical rows | One all-outcome resolution pass after candidate discovery; retain newest rows for those 1,000 IDs only, including superseding successes. No 1,000 separate corpus searches. |
| Additional unmarked hold/absent items, mixed markers and missing-note done items across many intake pages | Collect unresolved IDs across Scan; one further resolution pass before dependent decisions. Already resolved IDs, including confirmed absences, are reused. |
| Item 12 versus 123, same ID in another account, or source column mentions the ID | Only exact item-column and skill/scope matches count. Answers keep their timestamps and do not reorder rows. |
| Terminal companion without ordinary exception; pending intent outside intake | Companion reduction remains separate; the terminal key causes no ordinary lookup and the pending key keeps its block. |
| Search fails or truncates; an empty candidate set | Incomplete evidence holds affected IDs, scope-wide if unknown. An empty set performs no resolution pass. |

| Discovery input | Result under the revised contract |
| --- | --- |
| 1,000 distinct done addresses with matching note fields | One note-corpus discovery pass, each candidate header validated once, 1,000 transient matches; zero saving-row or body reads for skips. Selection limits do not affect this pass count. |
| Scheme, `www.`, trailing slash, tracking query or encoded-path variant | Compare discovered fields by Summary Recall; equivalent sources still match without another corpus search. |
| Significant document query differs; URL appears only in prose, even on a `source:` line after frontmatter | Neither supplies a match; a completed search permits the ordinary missing-note history path. |
| Stored scheme-less recognized X host and changed handle, same valid status ID; malformed host, user information or invalid port | The validated stored post matches; malformed identities do not. Apply Source validation, not a numeric substring match. |
| Canonical Article versus a carrier without proven identity | Apply Summary's separate Article rules; an unproved carrier supplies no match or write authority. Missing required identity proof holds. |
| Truncated search, unreadable header or unavailable configured field | Hold affected candidates and report uncertainty; do not infer absence, skip or authorize recovery from incomplete discovery. |

| Inputs and stage | Trace |
| --- | --- |
| Lone reviewed/no note; earlier done spelling plus tracking variant; validated X host/handle variant with the same status ID | Three skips. Changing a document query or putting the URL only in prose instead triggers two targeted missing-note lookups. A completed row with no matching note holds; a confirmed orphan goes to Recover. |
| Exchange reviewed/done in either direction with the required current note for done; change either successful item’s address | Four current-signal skips. With a scoped exception exposing the previous address or conflicting verified marker, Scan holds. A fresh unmarked retry starts Judge at the current address. |
| Three unmarked retry selections: no note and Judge chooses review; checked note and Judge chooses summary; unchecked note and Judge chooses summary | One review; two selected Result proof checks. One checked note reused, one unchecked note held. Zero duplicate notes. A matching note also permits fresh Judge to choose review. |
| Exhausted verified failure within backoff: remove all not-done markers, retain one, or retain both current and earlier names | Fresh attempt 1 only for complete removal under retry. One remaining marker retains the existing limits. Mixed tags enter conflict/removal handling. Under hold or absent, verified removal holds unless released by an applicable answer or the finished reported-stale remedy. |
| Named action and authorized replacement, each with a full batch, same-address removal hold and interruption after later reservation | Overflow preserves each answer. Each later reservation consumes it once; recovery uses its original action, target and timestamp. Leave blocks selection. An active overlap stops the run before recovery. |
| Expanded X under keep, one named child disappears before Mark, or after Mark before Verify | Two exceptional timing cases at selected proof gates. First stops before done; second stops before completion, without repeating Mark. |
| Held companion outside intake, later ordinary success/answer, bounded subset already full; then dated closure | Block persists through overflow and newer ordinary history. Closure preserves dispatch certainty; only fresh eligible intake may proceed. Incomplete exception search with unidentified affected IDs stops scope-wide selection and writes. |

The manual traces produced no missed blocks, answer replays, duplicate notes, batch overruns or writes from skips. They do not measure production rates. The existing offline reader suite passed all 65 tests (`python -m unittest discover -s tests -q`). Live runs, provider requests and paid calls for this amendment: zero. The December 20 live observation remains open.

### Receipt ownership review

The review found that a historical saving receipt could suppress the current invocation's row. Ownership now follows the request, including early partial and unread returns; calls without requests keep caller-owned persistence. These are source-level procedure traces, not executed client tests. Each assumes a reserved caller record and interrupts immediately after Result, before Mark, in either move mode.

| Result of a receipt-requesting call | Durable evidence before return and interruption |
| --- | --- |
| Reuse with prior saved-byte proof | Exactly one current `exists:` row plus a separate reference to historical proof; Act appends no row. |
| Reuse without saved-byte proof | Exactly one current `exists:` row and missing-proof result; ordinary reuse remains valid, only disposition holds. |
| New whole save or authorized replacement | Exactly one current saving row and its byte receipt, published together; Act appends no duplicate. |
| Partial parent stop or unread source | Exactly one current row with the existing partial or unread fields, even when Save never runs; no saving proof is invented. |
| No matching format | No summary row under the existing exception; return the exception reason, not a historical row as current. |
| Same-run child reuse without another call | Preserve the required `exists:` reuse row and saving-proof reference under Summary orchestration; never invent another child invocation. |
| Call without a receipt request | Caller persists the required row before its next step, whether historical proof exists or not. |

### Verify eligibility review

Reservation alone previously matched the combined completion instruction even after a failed or partial Result. The completion-and-intent contract now requires verified intended `completed` with action `summary` and original move authority. These source-level traces apply independently to archive and Trash, not executed provider tests.

| Result and marker verification | Outcome and companion |
| --- | --- |
| Unread source, not-done agrees | `failed / verified`; no companion and no disposition request. Ordinary retry rules remain available. |
| Partial summary, not-done agrees | `deferred / verified`; no companion and no disposition request. Existing answer rules remain available. |
| Whole checked summary, done agrees, original move authority | `completed / verified` and companion commit together; valid proof prepares, missing digest holds only disposition. |
| Review, conflicting marker, or absent original move authority | No completion-and-intent commit; follow ordinary Verify outcome or conflict handling. |

### Redirect retry guidance review

The address boundary rejects answers attached to an old source, so redirect guidance must include the intervening Scan hold. Tell the user to change the address, let the next run record `held: address changed` for the new address, then answer `retry` on that new row. These are source-level procedure traces, not executed client tests.

| Step | Recorded result |
| --- | --- |
| Redirect failure at A; user edits to B and answers retry on the still-newest A row | Scan detects A/B mismatch; records the B address-change hold without transferring the selecting answer, proof or authority. No selection or provider write. Report explains why the answer was not acted on. |
| User answers retry after the B hold exists | The answer belongs to B. With B unchanged and a batch slot available, Select reserves its original timestamp and evidence, consumes it once and begins fresh Judge. |
| Batch full, or interruption after reservation | Overflow retains the B answer; interruption resumes the reserved attempt without consuming or executing the old A answer. |
| Address changes again, or standing leave | Another mismatch holds without transferring the B retry; leave still prevents selection. |

### Retained-proof validation review

Disposition previously traversed Summary's saving and coverage representation itself. Summary now owns a read-only validator; movement eligibility, account identity, authority and provider baselines remain with Disposition. These source-level traces preserve the existing proof gates, not executed client tests.

| Checkpoint or retained evidence | Validator result and caller behavior |
| --- | --- |
| Verify, immediate pre-dispatch, bounded reconciliation, arrival read-back | Invoke the validator afresh with the same source, retained-note and attempt references; an earlier successful result never skips later checks. |
| Whole matching parent and all required children with actual saving rows and unchanged digests | Validated evidence references returned; Disposition still applies its independent provider and authority guards. |
| Exists-only row, missing saving row or digest, changed parent or reused child bytes | Precise missing/conflicting proof with affected source/path; no new proof, source read or note write; disposition holds. |
| Unfulfilled replacement, different authorization or changed replaced note | Fulfillment check fails; old coverage cannot substitute for the requested replacement. |
| Pending child, unknown required quote coverage, unread image or unproved Article relation/carrier | Coverage check fails for the exact attempt; no acquisition or spend to repair it. |
| Same-run child reuse | Keep its required exists row distinct from actual saving proof; the read-only validator creates neither row. |

### Review verification

- Initial PR review (Deep Review `5dc775f5`): 20 findings, 13 fixed, four already addressed by the resulting tree, three intentionally left. Applied the two answered scheduling/recording choices and the approved confirmed-empty exception; 18 patches, lint and the 65 existing offline tests passed. The subsequent selection amendment received independent design review and approval before implementation.
- Whole-PR review of the amended procedure (Deep Review `a6a24763`): 18 findings, 12 fixed, six left as documented design decisions; 12 patches, lint and all 65 existing offline tests passed. The fixes add no production executable. Two independent targeted reviewers checked the resulting proof ownership, completion/intent transition, recovery, batched lookup and record initialization against the findings and identified no further required fixes. All 45 change commits passed the repository checks during the final rebase onto the unchanged base; the final tree also passed the branch whitespace check.
- The review grades the change high risk because an enabled move changes stored provider state. The deliberate limits remain: the ordinary skip does not validate retained-note proof or detect every historical marker/address change; an unconditional archive write and the scoped Trash operation cannot prevent every external edit between reads; a held move requires explicit closure rather than a repeat write. The [provider's recovery help](https://help.raindrop.io/troubleshooting/lost-data) states that deleted bookmarks remain in Trash until it is emptied manually. This is documentation evidence, not a live restoration or concurrency test.
- No production account requests, migration, activation, or paid source reads were performed. Both review runs used Codex, which reports no dollar cost. The real-provider trial and post-activation observation remain separate from merge verification.
