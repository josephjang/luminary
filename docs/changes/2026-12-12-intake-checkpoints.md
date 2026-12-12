# Change Proposal: Define intake operation checkpoints

## Summary

Name attempted operations and verified outcomes inside each existing intake reason, preserving the ten-column ledger and lifecycle prefixes.

## Problem

The recovery need recorded in `2026-12-12-newsletter-intake-handoff` and [the intake proposal](2026-12-12-newsletter-intake.md) requires distinguishing unsent writes, confirmed failures and uncertain delivery. The procedure requires these facts but leaves their representation to prose, making retries depend on interpretation.

## Decision

Use two operation-keyed fields, `attempted-operation` and `verified-outcome`, for save, marker and removal. Preserve each operation's attempt count and outcome across checkpoints and carry. Set uncertainty before dispatch, then update only from verified evidence. Missing legacy fields require reconciliation, not assumed permission to retry. Keep explanation separate and retain existing lifecycle routing, storage, save checks and retry limits.

## Verification

Walk through never-attempted removal after a verified marker, proven failure, timeout before read-back, removal with uncertain attribution, and legacy rows. Confirm that recording a later operation retains earlier effects and that an ambiguous removal cannot become a safe retry. These are procedure checks; the repository has no executable intake lifecycle harness.

## Observation

By 2026-12-26, inspect interrupted intake records for missing operation fields, repeated ambiguous removals and prose-dependent recovery decisions; expect zero.
