# Change proposal: Prove Raindrop ordering metadata before an archive move

## Recorded need

In the 2026-12-06 bookmark archive live-validation run, Raindrop accepted one collection-only move. A fresh destination GET confirmed the item ID, address, tags and retained-note proof. Besides the expected collection references and `lastUpdate`, only `sort` changed. Verify and the final source baseline had included it in the preservation digest. The completed summary therefore has a held disposition. Preserve that judgment and its evidence.

The [preceding disposition proposal](2026-12-06-bookmark-summary-disposition.md) requires proof that the summary can be retrieved and the saved item survived the move. This proposal serves that purpose and the principles of specializing only for a recorded need and measuring the effect after adoption.

## Evidence for the field mapping

Raindrop documents `order` as an item update input and `-sort` as a list ordering by order. The item field table identifies `collection.$id` and omits the returned `sort` field. The documents alone cannot establish how a particular runtime represents the order value. [Single raindrop](https://developer.raindrop.io/v1/raindrops/single) · [Multiple raindrops](https://developer.raindrop.io/v1/raindrops/multiple)

Actual read-only observations found nine destination items and five intake items with distinct numeric sort values within each collection. Listing by `-sort` returned descending values in both. Comparing the destination lists under `-sort` and `-created` placed the moved item first in one list and sixth in the other. On the observed items, `collectionId` and `collection.oid` each matched `collection.$id` exactly. These observations support treating the returned number as a collection ordering value in this representation. They supply no new pre-dispatch evidence for the held move.

## Proposed procedure

Amend the Raindrop paragraph in Providers, the existing disposition companion baseline description and their manual trials. Use the existing record and canonical SHA-256 comparison.

1. Before taking a fresh Verify baseline, bind an explicit exclusion manifest to the intent. Cite the provider documentation and authorized read-only observations for this provider and runtime. To classify top-level `sort`, require numeric values on the items examined, distinct values sufficient to establish direction, agreement with documented `-sort` ordering and evidence distinguishing it from creation order. Reuse applicable evidence only for the same Raindrop Archive operation and proven response representation; other providers, modes or runtime representations require their own evidence. Hold if the evidence or returned shape is insufficient.
2. Name the exact excluded paths. Retain the documented order and generated update time exclusions only with their scalar documented types, pinning presence and type at Verify; never exclude an unexpected object/array by name. For collection location, validate `collection.$id` against the required source or destination at each stage. Include the observed aliases `collectionId` and `collection.oid` as location only when each has the same typed ID as the canonical path. Pin the observed alias shape, including absence. An initially absent alias is not required to appear, but appearance, disappearance, mismatch or type change holds. Hold on a missing canonical path. Preserve other collection members. Admit only the validated numeric `sort` path as additional ordering metadata. When a fresh source has no such field, keep the ordinary projection without a sort exception and pin absence. For a manifest using the sort exception, reject missing, null, boolean, string or mixed representations without coercion; appearance at arrival without the original exception holds.
3. Record the manifest, its evidence reference and raw excluded values with presence and type in the private companion. At Verify persist the digest of the remaining typed projection with the completion and intent. Together with the separate exact identity, marker and tag checks, cover every user field and every unknown extra, including nested values, array order and missing versus null. Compare opaque extras exactly when their complete typed JSON can be preserved; unknown meaning does not permit exclusion, and incomplete representation or unproved classification holds. Align the Shared evidence checks wording with the provider projection so an unknown field cannot silently disappear. A field name shared with another provider or a nested object confers no exemption.
4. At the final source GET validate the same manifest, source ID, version and existing guards. Require unchanged raw ordering and update-time values from Verify while the item remains at the source, even without a version. Allow changes only across the actual source-to-destination boundary, never as evidence of harmless intervening source edits. Persist the compared final baseline, its digest and diagnostic raw values before recording possible dispatch or sending the collection-only request. At arrival validate the destination, aliases, identity, tags, address and retained-note proof, and compare the preserved fields against both durable baselines under that same manifest. Record the observed raw metadata and the exact cause of any hold.
5. Recovery uses the original intent's comparison rules, durable evidence and dispatch certainty. Missing required evidence or a different manifest holds. Earlier intents without a manifest use their original recorded projection when fully established; never require new metadata retroactively, never add a new exclusion, and hold when the old projection/baseline is unknown or lost. A post-move read cannot supply a pre-move digest. Leave the historic held intent and its original projection intact. This prose change introduces no executable, index, general exclusion, replay or rollback.

## Acceptance and observation

Exercise the following synthetic cases during implementation. Each is a specified control, separate from the actual read-only observations above.

| Synthetic case | Required result |
| --- | --- |
| Only validated order, update time and matching location paths change on arrival | One verified arrival with both digests and raw before/after evidence. |
| Missing or invalid sort under an existing sort exception, mixed numeric and string samples, ambiguous ranking, newly missing or disagreeing alias, or unexpected object-valued order | Hold before dispatch when seen at source. A first failure at arrival holds after the single request. |
| Edited title, tag, note, unknown nested field, new collection member, reordered array, absent value replaced by null, or new alias present after an initially absent one | Exact comparison or a separately bound guard holds the item. |
| Same source, sort changed between Verify and final GET, including absent version | Hold before sending, even though sort is excluded from the cross-collection digest. |
| Interrupted before or after dispatch | Positively unsent recovery uses the saved Verify manifest and normal final guards. Possibly sent recovery is observation-only and requires both original baselines. Missing evidence or changed manifest holds. |
| Legacy normal intent with proven original projection; replay observations of historical held trial against its recorded projection | Legacy normal recovery remains valid under its proven unchanged old rules. The original sort difference still fails. Zero replacement baselines, repeated requests or compensating moves. |

After approval and merge of the procedure, validate one newly and individually authorized eligible item under the approved same-machine exclusive execution and freshness checks. Use a source requiring no paid X read. Verify retained-note retrieval, one collection-only request and a fresh destination GET against the precommitted evidence. Activate Archive only after the trial passes and the existing scoped activation approval requirements are met. A hold leaves activation pending.

By **2026-12-20**, report synthetic controls, read-only observations and authorized live trial outcomes separately. Expect one verified arrival for the fresh successful trial, zero false confirmations or repeat moves, and continued hold of the original intent. Record any failed guard or outstanding live trial explicitly.

## Implementation verification

Offline on 2026-12-06, a temporary fixture exercise checked typed JSON, SHA-256 digests and modeled dispatch counts against the following expected results. Each of the 48 assertions matched. Request counts below are simulated.

| Cases | Expected | Observed |
| --- | --- | --- |
| 1 authorized boundary | Both source digests match arrival after one request | Verify and final had collection IDs 7 (all three paths), order 2, sort 4 and update time 00:01Z. Arrival had IDs 9, order 1, sort 9 and time 01:01Z on the same date. All three digests were `3454af8411b3d5ebdb2a216af8eb8558705ba0ca2ec2831ae50354c2dfffb9ca`. |
| 20 shape failures | Source holds before dispatch, arrival holds after one request | Each stage held on boolean, null, string, object or absent sort, missing alias, alias disagreement or type change, missing canonical ID and object-valued order. |
| 7 content edits | Hold at arrival | Title, tags, note, nested array order, added null, new collection member and nested number-to-boolean edit all held. |
| 4 source edits | Zero requests | Changed sort with unchanged version or absent version held. Order and update-time changes with absent version also held. |
| 4 absence controls | Stable absence passes, appearance holds | Independently observed both outcomes for sort and an alias. |
| 5 representation controls | Four insufficient rankings hold before dispatch. Outside the exception a changed sort fails preservation. | Mixed samples, ties alone, ascending values and creation-equivalent ranking held with zero requests. Changed preserved sort held at arrival. |
| 7 recovery controls | Unsent work proceeds through final guards. Possibly sent work only observes. Legacy comparisons use the original digest. | One simulated dispatch for positively unsent work. Matched arrival verified with zero further requests. Lost final, lost Verify and changed manifest held. Intact legacy projection passed and its recorded sort difference held. |

The existing offline suite passed all 65 tests (`python -m unittest discover -s tests -q`). The earlier read-only observations remain the sole provider observations in this proposal. The separately authorized fresh-item trial and production activation remain pending.

### Review verification

Deep Review run `7358b072` found three issues: one minor duplication of the retained-proof invocation was fixed, and two unrelated existing duplications were left outside this change. The fix preserves the fresh arrival-time validation. Lint and the 65 existing offline tests passed before and after the fix and at all five change commits during rebase. The 48 synthetic assertions and read-only observations above are unchanged by this wording-only fix. No real mutation or activation has yet been attempted under the new projection. The review reports medium risk; Codex reports no dollar cost.
