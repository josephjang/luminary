# Change Proposal: Load the summary rules for X posts only for an X post

## Problem

Every summary reads all of `skills/summary/SKILL.md`, 59 KB. About a quarter of it applies only to an X post: how to read its images and links, how to schedule and reuse the linked documents, when a bookmark's parent post stops, and which coverage to record. Most sources are not X posts. Of 85 ledger rows counted in the author's records, 61 were for something else, and each of those runs loaded these rules without using them.

This serves the principle of keeping the general and minimal form.

## Goals

- A summary of anything but an X post does not load the rules for X posts.
- A summary or a bookmark run that meets an X post follows the same rules as before.

## Non-Goals

- **New rules for X posts.** The sections move word for word, so that the move can be checked by comparison.
- **Moving what only a caller needs.** The checked-save receipt, the retained-proof validation and "Called by another skill" also apply to bookmarks that are not X posts.
- **A smaller runtime adapter.** Its X lines name commands, not rules, and are a separate question.

## Requirements

- **R1:** `skills/summary/x-expanded.md` holds the sections "Bookmark parent partial-stop contract", "Expanded X reading", "Expanded X orchestration", "Same-run child reuse" and "X coverage record". Only words that point to a place, such as "below", change.
- **R2:** The Source stage of the procedure names these sections and says when to read the file: before reading a recognized X post, and before resuming one or checking its coverage. The Record stage names the coverage entry.
- **R3:** "Replacement routing" stays in the procedure, under Save.
- **R4:** Links and paths in `x-source.md`, `skills/bookmark-actions/SKILL.md` and the Claude Code adapter of `summary` lead to the sections' new place.
- **Metric:** size of `skills/summary/SKILL.md`, from 59,254 to 45,279 bytes, measured with `wc -c`.
- **Observation:** by 2027-01-22, or after ten summaries of which at least three are X posts, whichever comes first, the author's decision record gets the number of summaries of other sources that read the file, and of X posts that were read without it. Both are expected to be zero.

## Decisions

- **D1: Decide by the address, not by the policy's option.** Reading the file only when expanded reading is enabled would skip the partial-stop contract, which also applies to a text-only bookmark. A recognized address is known before anything is fetched.
- **D2: Keep "Replacement routing" in the procedure.** The receipt for any checked save and the replacement of any bookmark's note depend on it, so moving it would send runs without an X post to the new file.
- **D3: A second file beside `x-source.md`, not one merged file.** `x-source.md` covers the paid lookup and its spending. Merging the two would mix that with the reading rules in one 39 KB file. Revisit if every X run turns out to need both in full.

## Risks

- A run that meets an X post reads one more file, about 900 bytes more in total than before.
- A session could miss the file and read an X post without its rules. The procedure, the adapter and the recovery step of `bookmark-actions` each name it.

## Verification

On 2026-12-22 a script compared the files with the version before the change. Of the existing lines, three differ, only in words that point to a place. The 229 relative links and anchors in the skills, the adapters and the proposals resolve. The 135 offline tests pass, but none covers the procedure's text.

A fresh read-only session on a smaller model got five situations and no hint about the new file: an ordinary page, an X post with expanded reading, a truncated bookmark post without it, the recovery of an interrupted X bookmark, and the replacement of an ordinary article's note. It opened the new file for the three X situations only, and gave the right rule for all five. No real summary or bookmark run was made.
