# Change proposal: Prove Raindrop ordering metadata before an archive move

## Recorded need

In the 2026-12-06 bookmark archive live-validation run, Raindrop accepted one collection-only move. A fresh destination GET confirmed the item ID, address, tags and retained-note proof. Besides the expected collection references and `lastUpdate`, only `sort` changed. Verify and the final source baseline had included it in the preservation digest. The completed summary therefore has a held disposition. Preserve that judgment and its evidence.

The [preceding disposition proposal](2026-12-06-bookmark-summary-disposition.md) requires proof that the summary can be retrieved and the saved item survived the move. This proposal serves that purpose and the principles of specializing only for a recorded need and measuring the effect after adoption.

## Evidence for the field mapping

Raindrop documents `order` as an item update input and `-sort` as a list ordering by order. The item field table identifies `collection.$id` and omits the returned `sort` field. The documents alone cannot establish how a particular runtime represents the order value. [Single raindrop](https://developer.raindrop.io/v1/raindrops/single) · [Multiple raindrops](https://developer.raindrop.io/v1/raindrops/multiple)

Actual read-only observations found nine destination items and five intake items with distinct numeric sort values within each collection. Listing by `-sort` returned descending values in both. Comparing the destination lists under `-sort` and `-created` placed the moved item first in one list and sixth in the other. On the observed items, `collectionId` and `collection.oid` each matched `collection.$id` exactly. These observations support treating the returned number as a collection ordering value in this representation. They supply no new pre-dispatch evidence for the held move.

## Proposed procedure

Amend the Raindrop paragraph in Providers, the existing disposition companion baseline description and their manual trials. Use the existing record and canonical SHA-256 comparison.

1. Before taking a fresh Verify baseline, bind an explicit exclusion manifest to the intent. Cite the provider documentation and authorized read-only observations for this provider and runtime. To classify top-level `sort`, require numeric values on the items examined, distinct values sufficient to establish direction, agreement with documented `-sort` ordering and evidence distinguishing it from creation order. Reuse applicable evidence within its proven scope. Hold if the evidence or returned shape is insufficient.
2. Name the exact excluded paths. Retain the existing documented order and generated update time exclusions. For collection location, validate `collection.$id` against the required source or destination at each stage. Include the observed aliases `collectionId` and `collection.oid` as location only when each has the same typed ID as the canonical path. Pin the observed alias shape. Hold on a missing required path, mismatch or type change. Preserve other collection members. Admit only the validated numeric `sort` path as additional ordering metadata. Reject missing, null, boolean, string or mixed representations without coercion.
3. Record the manifest, its evidence reference and raw excluded values with presence and type in the private companion. At Verify persist the digest of the remaining typed projection with the completion and intent. Together with the separate exact identity, marker and tag checks, cover every user field and every unknown extra, including nested values, array order and missing versus null. Compare opaque extras exactly and hold if faithful comparison is impossible. A field name shared with another provider or a nested object confers no exemption.
4. At the final source GET validate the same manifest, source ID, version and existing guards. Persist the compared final baseline, its digest and diagnostic raw values before recording possible dispatch or sending the collection-only request. At arrival validate the destination, aliases, identity, tags, address and retained-note proof, and compare the preserved fields against both durable baselines under that same manifest. Record the observed raw metadata and the exact cause of any hold.
5. Recovery uses the original intent's comparison rules, durable evidence and dispatch certainty. Missing required evidence or a different manifest holds. A post-move read cannot supply a pre-move digest. Leave the historic held intent and its original projection intact. This prose change introduces no executable, index, general exclusion, replay or rollback.

## Acceptance and observation

Exercise the following synthetic cases during implementation. Each is a specified control, separate from the actual read-only observations above.

| Synthetic case | Required result |
| --- | --- |
| Only validated order, update time and matching location paths change on arrival | One verified arrival with both digests and raw before/after evidence. |
| Missing or invalid sort, mixed numeric and string samples, ambiguous ranking, or missing or disagreeing alias | Hold before dispatch when seen at source. A first failure at arrival holds after the single request. |
| Edited title, tag, note, unknown nested field, new collection member, reordered array or absent value replaced by null | Exact comparison or a separately bound guard holds the item. |
| Interrupted before or after dispatch | Positively unsent recovery uses the saved Verify manifest and normal final guards. Possibly sent recovery is observation-only and requires both original baselines. Missing evidence or changed manifest holds. |
| Replay observations of the historical trial against its recorded projection | The original sort difference still fails. Zero replacement baselines, repeated requests or compensating moves. |

After approval and merge of the procedure, validate one newly and individually authorized eligible item under the approved same-machine exclusive execution and freshness checks. Use a source requiring no paid X read. Verify retained-note retrieval, one collection-only request and a fresh destination GET against the precommitted evidence. Activate Archive only after the trial passes and the existing scoped activation approval requirements are met. A hold leaves activation pending.

By **2026-12-20**, report synthetic controls, read-only observations and authorized live trial outcomes separately. Expect one verified arrival for the fresh successful trial, zero false confirmations or repeat moves, and continued hold of the original intent. Record any failed guard or outstanding live trial explicitly.
