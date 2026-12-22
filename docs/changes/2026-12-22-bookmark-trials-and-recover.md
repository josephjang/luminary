# Change Proposal: Load the bookmark trials only for a trial, and check before Recover's cases

## Problem

- **Every run loads text it does not use.** The Trials section of `skills/bookmark-actions/SKILL.md` lists the manual tests to run before the user authorizes unattended runs or a move mode. It is about 12.8 KB of a 100.8 KB procedure. An ordinary run follows none of it, but reads all of it.
- **Recover's list mixes checks with cases.** The list opens with "The first case that fits applies". Two of its entries are not cases. One says what to do before any paid X read. The other requires durable coverage before an expanded X item goes on to Mark or Verify. Read literally, an interrupted X item matches one of these first and never reaches the case for its step, such as `marking`, which decides whether the bookmark was already updated.

This serves the principle of keeping the general and minimal form.

## Goals

- An ordinary run does not read the trials.
- A trial finds the same instructions as before.
- An interrupted X item passes both checks and then gets the case for its step.

## Non-Goals

- **Moving the disposition sections.** A policy that archives or trashes needs them on every run, so moving them saves nothing there.
- **Shortening the trials or other repeated text.** The trials move word for word, so that the move can be checked by comparison.
- **New recovery behavior.** The checks and the cases keep their wording and their outcomes.

## Requirements

- **R1:** `skills/bookmark-actions/trials.md` holds the trials with their text and numbers unchanged. References such as "Trials 7" stay valid.
- **R2:** The Trials section of the procedure says when to read that file: when a run is itself a trial, before unattended runs are authorized, and before a move mode is activated.
- **R3:** Recover states the spend check and the coverage check before the list. The list holds only cases, and applies to an item that the checks neither restarted nor held.
- **Metric:** size of `skills/bookmark-actions/SKILL.md`, from 100,756 bytes to about 88,200 bytes, measured with `wc -c`.
- **Observation:** by 2027-01-22, or after five bookmark runs, whichever comes first, the author's decision record gets the number of ordinary runs that read the trials file, and of recovered X items that stopped at a check without reaching their case. Both are expected to be zero.

## Decisions

- **D1: Keep a short Trials section in the procedure.** Pointing every reference at the new file would change more lines and invite an ordinary run to open it. The section keeps the existing references valid.
- **D2: Move the checks out of the list instead of rewording "first case that fits".** A list that sometimes continues after a match is what caused the ambiguity.

## Risks

- A run that is a trial must open one more file. The section names the moments, and the policy already asks for the records of accepted trials.

## Verification

On 2026-12-22 a script compared the changed files with the version before the change. The trials are identical apart from the new heading and introduction. In Recover, every check and case is identical, and only the two checks moved. Outside Trials and Recover, the procedure is identical. The links in the new file resolve. No bookmark run was made, so the effect on a run is still to be observed.
