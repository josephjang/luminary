# Change Proposal: Treat status marker removal as a retry signal

## Summary

Allow a bookmark policy to treat complete removal of the agent's status tags between runs as a fresh processing request, rather than an unresolved hold.

## Problem

The existing scan holds items with a missing verified status marker. The manual run `2026-12-05-bookmark-check` and clarification `2026-12-05-bookmark-hold-clarification` showed the removal was deliberate; the user confirmed the desired meaning in `2026-12-05-bookmark-marker-removal-retry` and its feedback note. This serves P2, P6, P8 and P11.

## Goals

- Make a deliberate removal eligible under the normal bounded selection, including existing removal holds.
- Judge the current source anew and preserve checked summaries as reusable results of their own address.
- Preserve existing handling of conflicting edits and address changes.

## Non-Goals

- Reverting edits during an active run, replacing existing summaries, changing provider scope, or processing without an authorized trigger.
- Changing tags other than the agent's status markers.

## Requirements

- Add an optional Markers policy value, `On marker removal: retry` or `hold` (the existing behavior, including when absent).
- Detect removal of all current and earlier status markers on a previously verified item of the same address. In retry mode, consider it unprocessed with a fresh attempt budget. An earlier `held: marker removed by the user` row qualifies under the same conditions. An explicit `leave` still wins; address changes and remaining conflicting markers do not qualify.
- Reserve the fresh attempt with its selection cause and the scanned marker set, preserving this evidence through recovery and subsequent Mark reads. An interruption before a decided result resumes Judge, never skips fresh judgment because an older summary exists.
- Decide the intended processing outcome first, then write its appropriate marker through Mark: done for completed, reviewed for reviewed, and not done for failed or deferred processing. Verify reads the written marker back before finalizing that outcome. Keep the existing no-write exceptions, including conflicts and disallowed shared collections; compare the scanned agent-marker set before every new write, including resumed attempts. A marker removed during an active update or ambiguous recovery remains a conflict; do not retry that write in the same run. Preserve existing summary deduplication and no-overwrite rules.
- Keep the existing best-effort status writes where authorized; fresh reads and verification cannot guarantee preservation of a concurrent tag edit between the final read and write on providers without conditional updates. Write nothing when a conflict is detected before the update and stop additional writes when one is detected afterwards. This does not extend unattended authorization.
- Record the removal-triggered retry in the selection reason. Items that do not fit the batch remain eligible.

## Validation and observation

Check the decision for removed verified done, reviewed and not-done markers, old removal holds, absent policy, explicit leave, other remaining markers, changed address, interrupted update and later verified outcomes. Observe the next three eligible removal-triggered runs or 2026-12-19, whichever comes first: no user-tag overwrites or duplicate notes; removed tags cause fresh processing, not a hold. Existing conflict checks remain unchanged.

### Pre-merge verification

Two independent design reviews and a targeted review of the fixes were completed. A local synthetic fixture traced the selection-to-Verify flow, including reuse of unchanged checked notes, a simulated tag-only update and a detected marker conflict. The broader decision table covers removal, selection, recovery and authorization cases; it is a manual procedure walkthrough, not a runnable bookmark test suite. No real bookmark write was performed. Provider and unattended trials remain required before any new unattended authorization.

## References

- `docs/changes/2026-12-05-bookmark-actions.md`, R6 and D7.
- `skills/bookmark-actions/SKILL.md`.
