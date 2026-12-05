# Change Proposal: Preserve bookmark requests through selection and recovery

## Summary

Keep a user's unconsumed answer through a same-address removal hold, reserve its authorization before consuming it, and honor removal of a reported stale marker after a conflict run finishes.

## Problem

Review findings RIPPLE-2/DESIGN-5, SCAN-1 and SWEEP-1 trace three gaps in the bookmark procedure: reservation can lose replacement consent and its original time, Scan can discard an explicit answer, and a reported stale-marker remedy can leave a conflict hold unresolved. These repairs implement the answer and recovery commitments in the bookmark-actions proposal, R6 and D7–D8.

## Requirements

- Extend the existing attempt evidence with item/source association, the original answer and timestamp, explicit action, and replacement target, source identity and required overwrite acceptance. Reserve it before consuming the answer; recovery and Result use the same immutable evidence. Summary Save retains its ownership, read-only and changed-after-answer checks.
- Bind each replacement authorization to its named retained note path and source identity, including linked child notes. Forward the original instruction, required consent and original answer timestamp only to the matching parent or child summary call; preserve that association in immutable attempt evidence across recovery. Parent consent never authorizes child replacement or vice versa, and every receiving call applies Summary Save checks. An exact fulfilled authorization with a durable replacement saving row and unchanged note digest is not executed a second time during recovery of that attempt; ambiguous or changed notes still require the ordinary consent checks.
- A same-address marker-removal hold preserves every unconsumed answer and its details until actual selection, including when the batch is full. If Scan records a hold and Select takes the item in the same run, reserve only the selected row with its original answer evidence, not two equally recent rows. `leave` still prevents selection.
- Separately from ordinary verified-marker removal policy, removal of a recorded, reported stale marker after a conflict run finishes permits bounded fresh judgment. Require the same source, no remaining agent marker and no `leave`; do not infer removal without evidence or retry an active or ambiguous write.

## Validation and observation

Extend the procedure's manual trials for reservation interruption with replacement and explicit action answers, a note edited after authorization, removal holds with answers, and stale-marker removal with positive and negative eligibility controls. Include a named child replacement through a parent call, interruption after reservation, mismatched source/path, parent-only and child-only consent, and a child changed after the answer. Review the contracts statically; no executable bookmark harness is provided. Before unattended use, run the affected trials on authorized synthetic items and retain their records. Observe the next three affected runs or 2026-12-20, whichever comes first, for lost answers, repeated authorization requests, unintended replacements and conflict writes.

## References

- `docs/changes/2026-12-05-bookmark-actions.md`
- `docs/changes/2026-12-05-bookmark-marker-removal-retry.md`
- `skills/bookmark-actions/SKILL.md`
- `skills/summary/SKILL.md`, Save
