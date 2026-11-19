# Change Proposal: Judge each thread by its content, and handle unmatched threads the agent is sure of

## Summary

Today the email procedure takes a thread's class from the sender row it matches. A thread that matches no row gets no class at all: the `other` row sends it to the user as unsure, and nothing may be trashed from it. This change makes the agent judge every thread's class from its content first, by four questions that restate the class definitions; the matched row's default stays a floor. A thread that matches no row can then be handled without a question when the agent is sure it is `file` or `drop`, if the user's policy sets its `other` row to `auto`. The change also fixes how a question's proposed answer is chosen, records that proposal and the content judgment in the ledger, adds a "Record value" section to the policy template, and lists every unmatched thread handled without a question in the report. Threads that the agent archived or trashed and the user moved back are counted as reversals.

## Problem

Four runs of the skill on one personal mailbox (126 threads, 48 questions) showed the following.

- Threads that matched no row were always asked about, even when their content settled the class: event invitations from organizations the user has no tie to, newsletters the user never subscribed to, notifications from the user's own CI. The user answered `trash` or asked for something stronger in nearly every such case.
- The procedure never says how to pick the proposed answer in a question. The agent picked it ad hoc. Across four runs the user's answer differed from the proposal on 14 of 48 questions (29%), mostly in one direction: things the agent proposed to archive, the user trashed.
- The ledger records the user's answer but not the proposal, so that rate could only be counted from memory, and a principle about proposals cannot be checked against the record.
- A row's default class is a floor, so content that is plainly less important than the row expects (a trivial weekly report from a `know` row) can only be marked unsure. The question then proposes what the row says, not what the content says.

Separately, the user adopted two principles in their notes: judge from content whether a message asks for action or for understanding, even when no rule names it; and keep a message that may be referred to later or has value as a record, delete the rest. The procedure has the vocabulary for both (the four classes) but applies it only through rows.

## Goals

- Every thread gets a class judged from its content, with a reason, whether or not a row matches.
- A thread that matches no row is handled without a question when the agent is sure, and the user's policy allows it.
- The proposed answer follows from the content judgment, the same way every run.
- The record lets anyone count how often the proposal and the answer differ, and how often an action without a question was reversed.

## Non-Goals

- Handling `act` or `know` threads without a question. They stay with the user.
- Lowering a matched row's default class. The floor stays; only the proposal may follow the content.
- New actions (`spam`, an auto `none` for rows the user always keeps). Each needs its own proposal.
- Policy rows. They are the user's.

## Requirements

- R1: The class table defines the classes as four questions asked in order (does the user have to do something; does the user need to understand it; may it be referred to later or does it have value as a record; otherwise), the first yes deciding. "Value as a record" reads the policy's Record value section when it has entries.
- R2: Sort judges each thread's class from its content first (`judged`), asking the four questions of the thread as a whole, so a thread whose messages fall into different classes is judged at the highest of them. The matched row's default class is then applied as a floor to give `class`. For the `other` row there is no floor: `class` is `judged`. A suspicious thread's `class` is `act` on any row, the `other` row included, while its `judged` stays the content judgment and its proposal follows that. A thread whose `judged` is below its row's floor keeps the row's class and action (it is no longer marked unsure for that alone, so auto rows do not start asking), and the record counts such threads per row as candidate row changes.
- R3: A thread matched by the `other` row is `sure` only when all of the following hold: `judged` is `file` or `drop`; nothing read is suspicious; all its messages fall in one class; it is not a message a person wrote to the user; no lookup is needed. Otherwise it is `unsure` and asked about.
- R4: Sort's action rule applies to the `other` row like any row: `auto` with `sure` acts by class (`file` archive, `drop` trash when the row allows trash, otherwise archive); `ask` or `unsure` asks. This holds only when the `other` row's default class reads `(judged)`. A policy whose `other` row still reads `(unsure)`, as policies started from the earlier template do, keeps every unmatched thread `unsure` and asked about, whatever its `auto or ask` and `trash` columns say: the user turns the change on by writing `(judged)` and `auto`.
- R5: The proposed answer of a question follows `judged`: `act` and `know` propose `keep`, `file` proposes `archive`, `drop` proposes `trash`, then the policy's Questions and reports exceptions apply. A question says in one line which of the four questions decided `judged` and, when the row's floor raised the class above it, that the row set the class.
- R6: The ledger gains two columns, `judged` after `sender class` and `proposed` after `sure`. The Result section counts proposals that differ from answers, per class. Only the deciding answers (`keep`, `archive`, `trash`) are compared; `later` and `pending` are left out, since the thread is asked again and compared when it gets a deciding answer.
- R7: Fetch also lists reversals, with one search: inbox threads that carry the marker label and have no message newer than the cursor. Such a thread is a reversal when its newest ledger row, in any earlier run record of the same account, says it left the inbox (archived or trashed without a question, or on the user's answer `archive` or `trash`), unless that row's reason starts with `not done:`. Reversals are not acted on again and are treated as `keep`. Each gets a ledger row whose reason starts with `reversed:`, so later runs do not count it again. The record counts them by sender class in two groups: actions taken without a question, and the user's own answers.
- R8: The report lists every thread of the `other` row handled without a question, one line each: sender, subject in quotes, class, reason.
- R9: The policy template gains a "Record value" section, and its `other` row explains `auto` and `trash` for unmatched threads.
- Metric: the share of deciding answers (`later` and `pending` left out) that differ from the proposal (four-run baseline 14/48), the number of questions per run, and reversals of actions taken without a question, from the ledger.
- Observation: three runs after the change, or 2026-12-03, whichever comes first.

## Decisions

- **D1: Turn it on through the `other` row, not a new switch.** The policy table already has `auto or ask` and `trash` for every row, including `other`. Giving `other` a real meaning keeps the procedure the same for every user and leaves the choice in the policy, where a user who does not want it keeps `ask`. A separate setting was rejected as a second way to say the same thing.
- **D2: Only `file` and `drop` go without a question.** Letting a sure `act` or `know` thread through was rejected: the invariant that a `know` thread leaves the inbox only on the user's answer exists because the user, not the agent, decides they have seen it.
- **D3: Sure is a list of conditions, not a feeling.** The list names what made threads unsure in the four runs (people writing, suspicious content, mixed threads, lookups). Revisit when a record shows a reversal of an action taken without a question.
- **D4: Keep the floor; let the proposal follow the content.** Lowering a row's class would let content override a rule the user wrote. Proposing what the content says, while the class stays, shows the user the disagreement in the question itself and gives the record the evidence to change the row.
- **D5: List unmatched threads handled without a question, one by one.** Counts alone would hide a wrong trash until the provider's retention runs out. The list can shrink to counts once the record shows few reversals; that is a later change.
- **D6: Trash on the `other` row is trash by judgment; this revises 2026-11-17 D4.** That decision made trash allowlist-only and rejected trash by judgment, because the predecessor's first automated run deleted a notice the user needed. A row's `trash` column is its allowlist entry, and R4 gives the `other` row's column effect, so allowing trash there lets the agent's content judgment choose trash for mail from any sender no row above names. This change accepts that for the `other` row only, because the template's default stays `ask` and `forbidden` (only a user who writes both `auto` and `allowed` gets it), R3's conditions bound when the agent is sure, R8 lists every such thread in the report, and R7 counts every reversal. The rows above `other` keep 2026-11-17 D4 as it was. Revisit, and forbid trash on the `other` row again, when a record shows a sure unmatched thread that was trashed and then reversed.

## Risks

- A wrongly sure `drop` is trashed without a question. Mitigated: R3's conditions, R8's list in the report, trash is recoverable for the provider's retention period, and R7 finds every reversal, whichever earlier run removed the thread.
- Proposals that follow content may differ from rows more often at first. Accepted: the difference is the evidence for changing a row, and it is now recorded.
- Reading more bodies to be sure costs more. Bounded: R3 does not require a body when sender, subject and snippet settle the class, as for any auto row.

## References

- `docs/changes/2026-11-17-email-skill.md` and `docs/changes/2026-11-18-email-first-run-fixes.md`.
- The run records and the user's principles are in the user's notes; the evidence above is restated without user data.
