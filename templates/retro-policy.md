---
type: policy
skill: retro
updated: YYYY-MM-DD
---
# retro policy

<!-- Your rules for the retro skill, at <area>/policies/retro.md, in the configured language.
     The procedure (skills/retro/SKILL.md) and scanner (skills/retro/scan.py) are the same for every user;
     this note is yours. Keep the headings and the setting names before the colons as they are, in English;
     adjust the values to match your vault's language and preferred review size. The scanner warns about a
     setting name that is not listed here. -->

## Decision fields

<!-- How skills/retro/scan.py parses entries in <area>/decisions.md.
     Replace the labels and add empty/none markers in your configured language when your decisions.md
     is not written in English. Built-in English empty markers ((empty), -, none, pending) always apply too.
     A "- candidate principle:" or "- candidate mechanism:" bullet with only an empty marker is no candidate. -->

- entry heading: ###
- due label: Observation date:
- observed label: Observed:
- empty markers: (empty), -, none, pending

## Legacy candidate terms

<!-- Optional localized keywords and negation phrases used to find candidates in the ## Learned bullets
     that do not start with the structured "- candidate principle:" / "- candidate mechanism:" prefix.
     Merged with built-in English defaults (candidate principle, candidate mechanism, candidate /
     not a candidate, no candidate). -->

- candidate terms: candidate principle, candidate mechanism
- negation terms: not a candidate, no candidate

## Batch limits

<!-- Bounded caps per retro run so sessions stay light.
     initial_recent_days: lookback window on the very first retro run (anchors cutoff).
     overdue_decisions: max overdue date-based decisions presented per run.
     older_feedback: max older unreviewed prose feedback items presented per run.
     older_runs: max older historical runs scanned per run (drains newest-first).
     agenda_soft_cap: soft cap on total numbered agenda items asked per run.
     queued_revisit_days: days before an unshipped queued-check or queued-mechanism resurfaces when its
       ledger row names no revisit date. -->

- initial_recent_days: 7
- overdue_decisions: 5
- older_feedback: 5
- older_runs: 20
- agenda_soft_cap: 10
- queued_revisit_days: 14

## Project candidates

<!-- How candidates tagged for a specific non-Luminary project ([project: <name>]) are shown:
     separate (listed briefly outside decision questions) or omit. -->

- separate

## Health digest

<!-- Whether to include a 1-line recent run health summary (missing Record check, recall miss):
     on or off. -->

- on
