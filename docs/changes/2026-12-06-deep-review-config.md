# Change Proposal: Commit the repository's deep-review policy

## Summary

Add `.deep-review/config.toml`, the repository's file of review policy for the deep-review engine. It states what is true of this repository for any reviewer: the language of a posted review, when a review may approve, that nothing is left out of review, that a reviewer's personal rules files are not review criteria, and which one static check exists. It holds no model, cost, scope default or path of any machine.

## Problem

Every deep-review run on this repository has used the engine's defaults, so the repository's policy was decided afresh by each run and by each person's own settings. Three recorded needs:

- No build, typecheck or test command exists here, and no lint beyond git's own whitespace and conflict-marker check, and each review run had to find that out again and report that no check ran (the fix passes recorded in `2026-11-28-summary-pr-review-fixes`, `2026-12-05-bookmark-actions-deep-review-fix` and `2026-12-05-email-source-change-to-merge-worker`, dated run records under the configured area's `runs/2026/`).
- A review's criteria must be this repository's own rules (`AGENTS.md` and what it imports). The engine otherwise lets its surveyor decide whether the reviewer's personal files, such as `~/.claude/CLAUDE.md`, also apply; that choice belongs to the repository, not to whoever runs the review.
- `config show` on a checkout (`2026-12-06-deep-review-config-guide`) reported every setting at its default, with no repository, operator or clone file applied.

The principles served are P2 (a recorded need precedes a mechanism), P7 (code and policy that are the same for every user live in the repository; personal values live elsewhere) and P8 (general and minimal first). This is a configuration file, not new procedure: it changes no skill and adds no code.

## Requirements

- Add `.deep-review/config.toml` with `schema = 1` and exactly these settings, all repository-first in the engine's ownership table:

  | Setting | Value | Why |
  |---|---|---|
  | `review.language` | `"en"` | The repository is written in English, so are its reviews. |
  | `review.approval` | `"clean"` | A published review may approve only when the engine decides to fix nothing and ask nothing and the grade of the risk and its worst case are low. Anything else posts a comment. The user chose this over the engine default `never`. |
  | `scope.exclude` | `[]` | Nothing is excluded. Procedures, adapters, templates, change proposals and the `weather` script are all behavior, and are reviewed. |
  | `conventions.user_rules` | `"ignore"` | A reviewer's own files outside the repository are not criteria. The repository's own `AGENTS.md` and its imports still count. |
  | `checks.build`, `checks.typecheck`, `checks.test` | `false` | There is no such command, so the survey is not asked to find one. |
  | `checks.lint` | `"git diff --check HEAD"` | The only static check that exists: it rejects whitespace errors and conflict markers in the lines that the working tree or the index adds or changes against the latest commit, which are uncommitted edits such as a fix run's. Content already committed is not checked. It does not see an untracked new file until the file is staged, and it is not a test of behavior; no review or fix report may present it as one. |

- Put nothing else in the file. In particular: no `budget.usd`, no model, no `scope.default` or `review.base` (operator-only settings), no `tools.path`, and no personal path or name. A setting is added later only after a recorded need, with its own proposal.
- Because the engine reads the repository's file as the base of a change holds it, never from the working tree, the policy applies to changes whose base contains this file. It does not apply to this change, and a run on the commit that adds it is reviewed with the engine's defaults. A later edit to the file applies from the next change.
- If the repository gains a real build, typecheck or test command, its check replaces the matching `false` in a proposal that names the command; until then `false` is the truthful value.

## Validation and observation

- Validate with the installed engine: `config validate` of the file as the repository layer, and `config show --config .deep-review/config.toml` to compare each value against the table above. Check that `git diff --check HEAD` exits 0 on a clean tree and fails on an injected whitespace error.
- No paid review is run for this change.
- Effect to observe: a review run on a change whose base contains the file reports these settings as repository-origin, no run spends effort looking for a check command, no personal rules file is applied as a criterion, and a review that posts approves only when it is clean. Observe the first three runs on changes whose base holds the file, or 2026-12-20, whichever comes first. A smaller sample is reported as such.
- Reversal: delete the file, or set `review.approval` back to `"never"`, if an approval posted under `clean` is later found to have passed a defect, or if `git diff --check HEAD` fails on changes that are correct.

## References

- `docs/changes/2026-11-27-summary-skill.md`, `docs/changes/2026-12-05-bookmark-actions.md` and `docs/changes/2026-12-05-email-source-notifications.md` (the changes whose fix passes recorded the missing checks)
- The deep-review engine's `config explain` for each setting above
