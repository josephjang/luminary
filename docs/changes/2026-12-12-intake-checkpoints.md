# Change Proposal: Define intake operation checkpoints

## Summary

Name attempted operations and verified outcomes inside each existing intake reason, preserving the ten-column ledger and lifecycle prefixes.

## Problem

The recovery need recorded in `2026-12-12-newsletter-intake-handoff` and [the intake proposal](2026-12-12-newsletter-intake.md) requires distinguishing unsent writes, confirmed failures and uncertain delivery. The procedure requires these facts but leaves their representation to prose, making retries depend on interpretation.

## Decision

Use two operation-keyed fields, `attempted-operation` and `verified-outcome`, for save, marker and removal. Preserve each operation's attempt count and outcome across checkpoints and carry. Set uncertainty before dispatch, then update only from verified evidence. Missing legacy fields require reconciliation, not assumed permission to retry. Keep explanation separate and retain existing lifecycle routing, storage, save checks and retry limits.

Own the checkpoint and verified-artifact contract in a shared intake section before either save route. An artifact is a checked digest section or a checked standalone web note, bound to its route-specific source, identity, destination and proof. Shared Act consumes this contract directly; neither route inherits lifecycle rules from the other's save steps. Retain web profile and reservation checks and each route's output checks.

Use one shared checked-save checklist for identity discovery, unique reuse after fresh evidence checking, create-only writes, duplicate detection and saved-file read-back. Each route supplies its search identity and scope, destination, collision handling and output proof. Keep digest run-name reconciliation and web suffix allocation and exclusive issue ownership local. This prevents the two routes' persistence and recovery checks from drifting without changing their outputs.

Batch initial canonical-identity and registered-alias discovery for the bounded run's web issues in that checklist. Keep source matches separate from account-scoped mailbox decisions and retain same-run saves. This avoids requesting the same initial discovery separately for every issue without introducing a persistent index. Fresh pre-create and post-save duplicate checks remain mandatory. Targeted refreshes are allowed only with complete change coverage across notes, records and trusted alias mappings; otherwise repeat the required identity search. No runtime search trace establishes a full-corpus speedup.

## Verification

Walk through never-attempted removal after a verified marker, proven failure, timeout before read-back, removal with uncertain attribution, and legacy rows. Confirm that recording a later operation retains earlier effects and that an ambiguous removal cannot become a safe retry. These are procedure checks; the repository has no executable intake lifecycle harness.

For both routes, verify that no marker or removal precedes a checked artifact, that shared Act rechecks its unchanged proof, and that a checkpoint failure blocks writes.

Trace new saves, unique reuse, conflicting duplicates, an absent planned file and a missing previously verified file through the shared checklist. Confirm that web creation retains ownership through read-back and checkpoint publication, while digest collisions reconcile the reserved run name.

For batched discovery, walk through multiple canonical URLs and historical aliases, two accounts receiving one source, an issue resolved after the initial batch, and a concurrent note or pending checkpoint appearing after discovery. Initial results may be shared; mailbox decisions remain separate and later checks must see the concurrent changes. With plain search tools or an incomplete change listing, repeat the required search. With complete change coverage, refresh created, edited, renamed and deleted paths and revalidate mappings before relying on the refreshed matches. Truncated searches never prove absence. These are procedure checks, not measured runtime performance.

## Observation

By 2026-12-26, inspect interrupted intake records for missing operation fields, repeated ambiguous removals and prose-dependent recovery decisions; expect zero.
