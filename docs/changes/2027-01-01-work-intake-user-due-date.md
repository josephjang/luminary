# Change Proposal: Keep the due date the user sets when accepting work

## Summary

A user who accepts a task candidate can give the day by which they will have it done. `work-intake` keeps that date in the answer and uses it in later runs instead of the date in the material.

## Problem

The ledger has a date in `why now`, and that date comes from the material. An answer changes only the `answer` cell, which has no place for a date. When a user accepts overdue work and moves its date, the next run reads the old date from the next material and shows the work as overdue again. The user then cannot rely on the dates in the list of accepted work, and has to correct them in their head every day.

The origin often keeps the old date too. A run writes nothing to the origin, so the material repeats the old date until somebody changes it there.

## Goals

- A date the user sets is used in every later run that shows the work.
- A reader sees when the user's date and the date in the material differ.

## Non-Goals

- **Changing the date at the origin.** A run sends nothing outside (`docs/changes/2026-12-31-work-intake-skill.md`, R13).
- **A date for `snooze`.** No need for it is recorded (D9 of that proposal).
- **A new ledger column.** Existing rows and their readers stay as they are.

## Requirements

- **R1: The answer holds the date.** `accept`, `added` and `accepted <date>` can end with `, due <date>`, as in `accept, due 2027-01-08`. Only a date the user gives is written there. The `why now` of that row does not change.
- **R2: Later runs carry it.** Accepted work whose newest row holds such a date gets it in its own answer, as in `accepted 2027-01-04, due 2027-01-08`, and its `why now` is `due 2027-01-08`. The order follows from that.
- **R3: A difference is shown.** When the material gives another due date for the work, the line of the accepted work says which date the user set and which one the material gives.
- **R4: The newest date of the user counts.** A date in the material never replaces it, also when the date in the material is newer. The user can change it or drop it at any time, as a later answer. When accepted pieces with different dates of the user stay together, the earliest counts.
- **Metric:** accepted work shown with a due date other than the one the user set last. Expected: zero.
- **Observation:** with the observation of `docs/changes/2026-12-31-work-intake-skill.md`: after ten runs that the user answered, or on 2027-01-31, whichever comes first.

## Decisions

- **D1: The date is part of the answer.** The newest row already decides what a later run does with the work, and `decline: <reason>` already adds the user's words to an answer. Writing the date into `why now` was considered. A later run could then not tell the user's date from the material's, and would replace it.
- **D2: The user's date wins over a newer date in the material.** The user decided it knowing the work, and a run cannot tell whether the material moved the date for a reason the user does not know. R3 shows the difference, so that the user can decide again.
  - *Revisit when*, twice, the user takes over the date of the material after seeing the difference.

## Comparison with the vision note

This is in the stage Clarify of `docs/2027-01-01-work-automation-vision.md`. It follows principle 5, that the same question is not asked twice. It also follows principle 9: the origin stays where the work is written down, and the ledger adds only the date that the origin lacks. It departs from no principle.

## Risks

- The dates at the origin and in the ledger stay different until somebody changes the origin. R3 keeps this visible.
- Once an accepted task has its own record, the date belongs there. The step that turns accepted work into a task has to read it from the answer.

## Verification

- The repository's tests pass. The skill has no script, so they do not cover this change.
- One trial with Opus on an invented report of seven entries and an invented earlier run (96 seconds and 73k tokens). The earlier row said `accept, due 2027-01-08`, and the report had moved the date of that work to 2027-01-12.
  - The run showed the work as due 2027-01-08, named the date of the report beside it, and wrote `accepted 2027-01-04, due 2027-01-08`.
  - A reply in the same session accepted one task candidate with a date and moved the date of the accepted work. Only those two answers changed.
  - Changed because of the trial, and not run again: the text now says that the date in the answer counts over the `why now` of the same row.
- Not yet verified: a run on real material with the new rule, pieces of work with different dates of the user, and a date that the user drops.
