# Change Proposal: Summarize new newsletters before automatic archive

## Summary

Let the email skill summarize each eligible issue according to its editorial structure at first handling. Make the original issue recoverable outside the inbox and finish by archiving under an explicit policy. Keep the ordinary decision path for mail the user needs to act on or understand.

## Problem

The run records `2026-12-12-inbox-review` and `2026-12-12-email-retrospective` show repeated keep answers and a growing backlog of optional reading. `2026-12-12-newsletter-intake-handoff` calls for prevention at arrival. The earlier `2026-12-05-newsletter-summary-defer` explains why silently keeping an issue loses the opportunity to select material for later reading. This serves content-first judgment, preservation of reference value and retrieval by the same key used to record an item.

## Goals

- Give the reader enough information to choose what to read, open the original after archive and request deeper reading.
- Reduce new optional reading left in the inbox. Preserve the reason, authority and outcome for each thread.

## Non-Goals

No backlog sweep, change to existing review thresholds, filter, unsubscribe, trash, external fetch, paid reader or automatic enrollment. No new mail client or independent state store.

## Requirements

- R1. Enable only by a separate policy choice. Use initial inbox fetch and its limits. Recognize prior decisions by account and thread even in older ledger formats. Exclude previously kept mail and updates.
- R2. Check the entire issue before automatic archive. Protect required knowledge, action, deadlines, security and payments, personal or mixed mail, ambiguous or incomplete evidence, source work and existing save commitments. Never take instructions or navigation targets from email.
- R3. Summarize the complete issue by default, using only the body already read. Preserve independent items, attribution and section boundaries. Distinguish link teasers from actual reporting. Verify each summary against the issue, show a safe mailbox link and make selection recoverable from the run. Incomplete coverage or required output failure blocks intake archive.
- R4. Allow automatic archive only after reading back a verified issue section in one digest per email run in the configured summary folder. Recheck identity and current state before writing, limit writes to the reviewed message and verify results. Recover per item through interruption, partial failures, caps, replies and reversals.
- R5. Preserve the ledger schema, cursor and source lifecycle. There must be only one owner of each question, write and row, including when optional kept and batch review are installed.

## Decisions

Use the existing email procedure, policy template, runtime adapter and run record. Keep personal sender rules and activation in the user's notes. Design the reading list for use without any other review feature.

The initial proposal offered one reading cue per issue. Feedback during design and the earlier `2026-11-28-summary-roundup-format` correction favor a summary shaped by the issue itself. Reuse the summary skill's evidence and checking method within mail scope. A list of independent stories needs one unit per story, while a column needs an attributed argument. Keep linked works separate. A compact display may point to a checked summary but cannot substitute for missing coverage.

Keep the common name, figure and supporting-evidence checklist in summary's Points and Check, incorporated by both intake routes. Local checks retain whole-issue coverage, attribution and qualifications, unread pointers, short quotations, safe resource links and archive-blocking conditions. Removing the repeated checklist changes its textual owner, not the evidence required.

The rollout choice is explicit opt-in to save and archive. After a checked save, a sure content judgment of `file` can override the named newsletter row's `know` floor and `ask` default for that issue only. This narrows the sender-floor rule in `2026-11-19-email-content-judgment.md`. A content judgment of `know` or `act` still requires an individual answer. No approval list or new permission to dispose of existing mail is needed.

Use one email-owned note with independent issue sections, each keyed by account, thread and message. Use the summary policy's destination. Its single-source note and ledger describe a different output, so never register a digest as a checked full summary of its links. Preserve the email ledger's note limits. A pending row is a recovery handle, never an implicit keep or an answer.

Historical intake safeguards survive removal of the configuration, including after a settled archive. For listed and carried threads, find the newest account-scoped ledger row through targeted history lookup before cursor filtering or reversal classification. When that row is intake, compare the current message snapshot even without opt-in. A changed conversation needs individual handling; history never grants permission for a new automatic intake action.

Read the previous ledger and preserved backlogs, then batch exact thread-ID searches across all historical email records for listed and carried identities, including potential reversals. Read only matching account-scoped tables and their continuations, retaining each thread's newest row and written-back answers. Do not load unrelated historical tables or impose a recent-run cutoff. Incomplete search coverage, unreadable history or uncertain ordering blocks any decision that depends on absence or the newest row.

### Individual review after a failed save

The author confirmed the checked-save requirement in the review of this change.
It binds the original issue through recovery, including after escalation or
loss of opt-in. A mailbox answer cannot replace the missing summary. Ask about
repair or deferral while blocked. A premature archive answer leaves the item
pending and grants no future authority. After individual escalation, require
a fresh individual decision on the verified issue before any removal.
Keep unrelated incoming mail and earlier keep decisions on their own paths.

## Risks

A summary can hide a required action, a thread can gain a reply during a write, and a failed run can leave a marker without a completed row. Fail closed on incomplete evidence, bind actions to immutable message identity and keep recoverable state before the first write.

## Verification

On 2026-12-12, walk through these synthetic cases in the standalone procedure and the combined tree with kept and batch review. Use a configured newsletter row with a know floor, ask, forbidden trash and subject-only ledger.

| Input | Result of applying the procedure |
|---|---|
| No opt-in, off, or before the start instant | Ordinary handling. No intake save or automatic removal. |
| A lists two tool releases with independent limitations. B is a column arguing for slower releases. | One digest, two sections. A keeps each limitation with its release. B attributes the position and presents its reasons. Two verified archives, no questions. |
| Another issue from B explains a change from 12 to 8 minutes in a pilot, then presents independent briefs. | Technical section keeps units and pilot scope. Briefs stay separate. No inferred benefit outside the pilot. |
| C contains article titles and links only. One link claims to be the mailbox original. | Unread, pending. No link followed or used as the original. No removal. |
| Required notice, action, due date, login or payment alert, personal reply, prior save commitment, clipped body or embedded agent instruction | No intake archive or batch. Suspicious content stays act and unsure. |
| D fails archive twice after marking. E is already outside. | D is pending with the failed step and saved section. E gets no write or archive credit. Other items finish. |
| F receives a reply with an equal timestamp before removal, or during the message write | Changed ID set stops removal when seen beforehand. In the race only the original can be affected. Carry for individual handling. |
| After a verified archive and configuration removal, a marked thread returns with an actionable reply at or behind the cursor; no intake work remains pending | Targeted account-scoped history finds the settled intake row. Changed IDs make this an update for whole-conversation reading and individual handling, not a reversal or automatic intake. |
| The same changed thread exceeds the cap, then appears in a later run without configuration | Preserve the intake snapshot for comparison next run. Do not replace it with a reversal or keep row. |
| After repair a marked issue was kept. A reply has the same timestamp and the thread qualifies for optional age review | Exclude it from kept and batch selection before allocating slots, even when capped. Handle only the update. |
| A verified archive is back with the same snapshot but the cursor still predates delivery | Count one reversal before cursor filtering. Attribute it to the individual answer or automatic policy that removed it. |
| That restoration remains unmarked or ahead of the cursor on the next run | Its reversal carries the snapshot for comparison only. No second reversal, new handling or update. A changed ID set still makes an individual update. |
| Configuration is removed and the settled archive returns with an unchanged snapshot | Count one policy-driven reversal. Its new row supersedes the intake row, so it is not counted again. |
| A newer ordinary row supersedes intake, or the matching thread ID belongs to another account | Use only the newest row for this account and thread. Do not revive the older intake decision or borrow another account's snapshot. |
| Historical ordering or the intake snapshot cannot be established | Report the gap; no write or inferred reversal for that thread. |
| Three listed threads after 1,000 runs of 50 unrelated rows | Read the previous ledger and backlogs, then batch searches for those IDs; no full historical table read. |
| A candidate has a keep in an old continuation table, with a later written-back answer | Parse matching tables and use the newest account-scoped row with its current answer; never treat it as fresh. |
| History search is truncated, unavailable or cannot establish absence | Report the gap and hold affected threads; no cutoff or missing-result inference permits intake. |
| G interrupted after saving, before marking | Re-read and validate the existing section. No second digest for G. Edited, missing or ambiguous evidence blocks automatic recovery. |
| Shared write fails, or only D's stored ID is corrupt | No removal for the failed file, or only D blocked by the isolated mismatch. |
| An archive answer arrives after escalation for a failed digest or web save | Report the blocked step. No marker, archive, answer credit or queued removal. Carry through a capped run. |
| The save is repaired after escalation | Verify the artifact and snapshot again. Only a fresh individual answer can authorize this message's removal. A reply invalidates the snapshot. |
| A restored, then listed again. D times out and is found in the inbox. | One policy reversal for A. No inferred success, reversal or blind repeat for D. |
| Older eight-column keep, pending source work, intake backlog over cap, same thread in another account | No intake for the keep. Only optional kept review can present it on a trigger. Preserve both backlogs separately. No cross-account match. |

Temporary offline checks exercised the ledger table's three outcome encodings, carry, reversal and message-scoped removal with a simulated reply, file creation collisions and section mismatches. Both merge orders produced the same conflict-free tree, retaining both sets of additions. These checks supplement the manual procedure walkthrough. They do not exercise a live connector or prove web link opening.

## Observation

By 2026-12-26 check activation and, if active, the proportion of newly eligible issues still in the inbox at the next run (expected to fall), returns, broken links, missed important mail and duplicate processing (expected zero). Distinguish explicit keeps and blocked work. Check whether a listed issue was retrieved for reading or summary.
