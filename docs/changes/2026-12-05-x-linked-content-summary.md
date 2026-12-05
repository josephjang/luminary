# Change Proposal: Read linked articles and attached images in X summaries

## Summary

Extend the shared X source reader, on explicit policy authorization, to read an X post's own text and attached images and summarize directly linked articles as separate sources. The same path applies to a direct X link and to bookmark actions.

## Problem

The text-only embed in `2026-12-05-bookmark-marker-removal-retry` left a post held. In `2026-12-05-systems-research-linked-summary` a user-authorized read of the linked article and public attachment produced two grounded notes, and the attachment contained details absent from the current article. `2026-12-05-web-artifacts-builder-summary` also showed the value of reading the substantive source rather than its pointer. The user explicitly authorized future direct X links and X bookmarks in `2026-12-05-x-linked-content-summary` and its feedback note. This serves P2, P6, P8, P13 and P14.

## Goals

- Use one source-reading contract for both entry points; a bare individual X post URL is a summary request when enabled.
- Read the author's actual post and all identifiable attached images. Treat the images as part of that post; read directly linked articles as independent sources with separate summaries and ledger rows.
- Preserve source identities, literal author content, and existing checked summary reuse. Report missing content and never advertise incomplete bookmark results as done.

## Non-Goals

- Crawling links recursively, other posts or threads, comments, executing scripts, login-only or private content, new connectors, or broadening bookmark collection or unattended authorization.
- Changing a bookmark's URL or any user tag or overwriting existing notes without the established approval.
- A new summary format hard-coded into the procedure; users can choose a fallback format for short posts in their own summary policy.

## Requirements

- Optional `X linked content: yes` in summary policy's Sources section; absent or no keeps text-only behavior. It authorizes discovery and reading in both direct and bookmark entry, not any request in source text.
- Start with the existing validated oEmbed reader. Extract only author-body anchors and discover attachments only from the official identity-checked public post representation. Read actual images, not metadata alone; only media demonstrably belonging to the post. Truncated author text remains partial even if links/images are available.
- For authorized expanded X attachments only, allow nontextual points to rest on identified visual evidence: the actually inspected image, its relevant region or relationship, and the observed support, never an invented quotation. Carry this evidence through Points, Compose, Check and correction reporting. Textual claims still require verbatim passages; retellings remain unchecked. This accepted exception to the passage-only rule preserves the grounding purpose of the original summary proposal's R6, R8 and D4.
- Apply public-destination, credential-free, checked-hop restrictions to every added request, including post HTML and attached media. Resolve direct author links only; restrict to public HTTP(S) document addresses, no authentication or private/local addresses, no arbitrary redirects, no credentials or note context in requests. Permit bounded checked redirect resolution, no nested link traversal. Report inaccessible, unsupported or uncertain media and links rather than guessing.
- Preserve the independent Judge and summary reads; Judge need not download linked documents, summary reads each authorized article separately. Record link and media coverage, note paths, and source-specific outcomes in the run. A bookmark is completed only when the post and all required linked documents/images are whole and checked and the post note's address matches. Existing whole text-only notes without evidence of required image coverage are held without unauthorized replacement. Reuse independently checked linked notes. Before scheduling a child, consult a run-wide map of resolved source identities to completed, independently whole-and-checked child results and durable provenance, in both direct and bookmark entry. Reuse a matching result without repeating acquisition or summarization; retain independent parent reads, per-parent resolution and limits, and explicit replacement requests. Completed earlier summary rows in either shared-record entry mode may prove a retained note was saved and checked; active calls, bookmark rows and exists-only rows cannot. This is not a cross-run processing cache. Interrupted runs recover a completed result only from coverage for that attempt and its matching checked notes; incomplete outcomes keep ordinary not-done recovery. Otherwise repeat missing reading while preserving existing notes. A bounded continuation may reuse verified child coverage and read non-document references on an unchanged parent and process still-pending direct links. Persist the validated author body identity, attachment identities and complete anchor set for that comparison.
- Route an explicitly authorized child replacement by retained note path and matching resolved source identity, preserving the original instruction, required overwrite acceptance and answer timestamp. Parent and child authorizations stay separate, including across bookmark recovery; each receiving summary call still applies Save.
- Direct requests can return and save labeled partial results under the existing direct-summary rules. The bookmark caller's existing partial-stop rules stay in force for truncated X body or unresolved required image content; successful linked summaries survive any later hold. Changes to previously verified bookmarks only on normal selection or explicit request.

## Validation and observation

Check text-only and expanded modes in both entry points; exact X post identity, direct article links, missing/ambiguous attachments, truncation, unsafe redirect, duplicate sources, preexisting notes with and without image coverage, independent reread, and interrupted marking. Manually check ten parents sharing ten articles in both entry modes: ten full child passes, separate parent reads and coverage, and no reuse of incomplete, active, changed or exists-only evidence. An explicit replacement must still reach Save. These trials have not been executed by a static contract review. Observe the next five eligible X links or 2026-12-19, whichever comes first: completeness of direct source reading, no duplicate notes, no premature success, no unauthorized requests. The previous real post is evidence of feasibility, not proof of all cases.

### Pre-merge verification

Read-only retrieval was independently repeated for a previously authorized public post: the embed and public page identified the same post, their author-body digest and anchor set matched between reads, and the direct article and attached image were read separately. A final fetch with the revised reader flags returned the same article and image bytes. The actual inspected image and article supported distinct claims. A local synthetic fixture traced separate summaries, retained note identity, complete coverage before a simulated done marker and a missing-image control. This is not a live provider run or automated end-to-end skill test; the operational observation and pre-unattended trials remain outstanding.

## References

- `docs/changes/2026-12-05-summary-x-oembed.md`
- `skills/summary/SKILL.md` and `skills/bookmark-actions/SKILL.md`
