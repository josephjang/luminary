# Change Proposal: Find the candidates for work in any material

## Summary

Luminary gets an eighth skill, `work-intake`. A run takes one material, such as a report, a note, the minutes of a meeting, a thread or pasted text. It gives every item of the material one mark and forms a candidate for each piece of work the user would own. It shows the most pressing candidates up to a limit. A candidate names where the work is already kept, what it is for and when it is done. It also names the first step and what is left to the user. The run record gets a ledger with one row for each candidate and the user's answer to it. A run opens no link, starts no work and sends nothing. The procedure is prose and names no organization, tracker, person or source; those are in the policy note.

## Problem

A user who leads several pieces of work receives material that holds work for them. Examples are a daily report that another tool compiles from their trackers, mail and chat, the minutes of a meeting, and a long thread. An agent can do much of that work, but only after somebody has said what the work is. Today the user says it, and meets these problems.

- **Turning the material into work is the user's own step.** A report tells what happened. Which part of it is work, whose work it is and what it is for, the user decides while reading. On a busy day the user reads the report late or in part, and the work nobody named does not start.
- **Work handed over in one sentence has no purpose and no end.** A session that is told to look into an issue does not know why the work matters or when it is finished. It stops where it sees fit, and the user reads the whole result to learn what is left for them.
- **A second list of the work goes stale.** The trackers, the minutes and the messages already hold the work. A list that restates them falls behind them, and the user gets one more list to keep.
- **An agent that is asked for work invents some.** Asked what should be done, an agent also proposes improvements that nobody asked for. The user then sorts proposals instead of choosing work.
- **Nothing shows what a list missed.** When a list holds five things, nobody can tell whether the material held five or fifteen. The user still reads the material to be sure, and the list saves no reading.
- **Yesterday's answers are lost.** Work the user dropped yesterday is proposed again today, and work that has waited a week looks new.

This serves four principles of the author. A need is recorded before a mechanism is adopted. Code is kept in the repository and the user's data in the notes. The general and minimal form is kept unless a recorded need asks for more. What is stored is designed together with the key by which it is found again. The entry of the author's decision record that adopts this skill names the record of its need.

## Goals

- The user chooses work from a list, without reading the material first.
- A candidate can be handed to a session as it is. It says what the work is for, when it is done, the first step and the user's part.
- A candidate points at the place where the work is kept, and restates it in one sentence only.
- The ledger tells what the material held, what was shown, and what the user picked, dropped and added.
- One procedure serves a report, minutes, a thread and pasted text.

## Non-Goals

- **Choosing the work.** The order is a proposal. The user picks.
- **Starting the work.** A run starts no session, agent or task. What starts picked work is left to a later proposal.
- **Tracking the work.** The ledger holds what a run proposed and what the user answered. The progress of picked work, and the place where a session stopped, are kept elsewhere and are not designed here.
- **Gathering the material.** A run reads material that exists. It does not go through trackers, mail or chat to make one.
- **Checking the material.** A run opens no link of the material, so it does not know the present state of an issue (D2).
- **A trigger.** No schedule starts a run. The procedure says what a run does when nobody answers (R10), so that a later proposal can add one.
- **A script.** The work is reading and judging, and nothing in it can be checked offline (D8).
- **A change to the run record.** The skill adds its ledger to the Result section, as other skills do, and changes nothing else in the template.

## Requirements

- **R1: Procedure and adapter.** `skills/work-intake/SKILL.md` defines the stages (read, account, form, order, present, record), the vocabulary and the invariants. It names no runtime, organization, tracker, person or source. `.claude/skills/work-intake/SKILL.md` maps what the procedure needs to the runtime's tools. The sentence that says when to use the skill is the same in both.
- **R2: Material.** A run takes one material. It is a note or a file under the configured notes, or text in the request. The user can also name a row of the policy's Sources. Several notes or files given together are one material.
  - The scope is the whole material, unless the Sources row or the user names a part. A run reads nothing of the material outside the scope.
  - The as-of date is the date in the request, else the material's own date, else today in the user's time zone. "Overdue" and "since" are counted from it, so a run on an old material gives what a run on that day would have given.
- **R3: Preconditions.** The run stops and says why when one of these fails.
  - The policy note exists.
  - The policy's Me names the user, and no longer holds the template's placeholder.
  - The material can be read whole within its scope in this session. A run never works from a material remembered from an earlier session.
- **R4: Account.** The run gives every item in the scope exactly one mark, in the material's order. It tries the marks in the order below and takes the first that fits. The marks add up to the number of items.
  - An item is a part of the scope that states one matter. It is a list entry with the entries under it, a paragraph, or a table row. An entry that only groups other entries is a heading.
  - `signal`: the item shows a request to the user, a commitment of the user, or a gap in work that is the user's. Two items that show the same work are both `signal`.
  - A gap is something the material itself says is missing, wrong or stuck in work that still has an outcome to reach. Examples are no owner, no answer, a date that has passed, work that has not moved, and a thing that could not be confirmed. A thing that is absent and that nothing waits on is not a gap.
  - `context`: the item shows no request, commitment or gap of its own, and adds a detail to a signal item.
  - `no work`, with the first reason that fits: `done`, `scheduled`, `another's` or `information`. `scheduled` is an event that asks for no preparation. `another's` is another person's work that needs nothing from the user. A notice that repeats a matter the user has already answered is `done`.
  - When two statements about the same thing differ, the later one counts. When the material does not show which is later, the difference is a gap.
  - An item that looks finished and still holds an open step of the user's is a `signal` for that step. A step that another person will take is not.
- **R5: Whose work.** Work is the user's in three cases. The policy's Me gives the names by which a material means the user. A sentence that names nobody, in a part that reports the user's own work, means the user.
  - The material names the user as its owner or as the person asked.
  - The material names no owner, and `self.md` shows that naming one falls to the user.
  - The user waits on another person's work, and the material shows that it has stopped or cannot be confirmed.
- **R6: Candidates.** Every `signal` item is in the basis of at least one candidate.
  - A candidate covers one matter, as the material divides its matters (D12). An item gives one candidate. Items with the same origin, or about the same matter, make one candidate together.
  - The open points of one matter stay in one candidate: several actions, issues under one issue, several questions. The basis names each of them.
  - The most pressing open point leads the candidate. Why now and the next action both come from it.
  - Only an item that joins matters with nothing in common but the line gives a candidate for each.
  - When the basis holds both an ask and the larger work the ask is about, the outcome is what was asked.
  - The kind is `request` when the basis holds somebody's ask of the user, an assignment included. Else it is `commitment` when the basis holds the user's own word or plan, or work the material gives as the user's. Else it is `inferred`.
  - The basis of an `inferred` candidate holds a gap the material states. An improvement the agent thought of is not a candidate (D4).
- **R7: What a candidate says.**
  - Basis: the items it comes from, in the agent's own sentences, with their place in the material.
  - Origin: the place where the work, or the matter it belongs to, is kept. It is the link the material gives, or the shortest text of the material that identifies the place. It is `none` when the material gives none. No link is composed.
    - With several places, the first of these counts: a tracker issue, an action item, the message that asks, a document.
    - Where one place holds several matters, as minutes hold several action items, the origin adds the matter's own words to the link. Two matters never share an origin.
    - A link that is relative to the material's own place is written as the path of its target from the notes root.
  - Purpose: one sentence, from the material, else from the notes the policy's Purposes names, else the agent's reading marked `(assumed)`.
  - Done when: one sentence a reader can check. When the basis does not show the end, it is the nearest step that can be checked, marked `(assumed)`.
  - User's part: what the outcome needs from the user. It is the first of these that holds.
    - `decide`: the outcome is a choice that is the user's to make. An agent can prepare the options. It carries the question.
    - `do`: the outcome is an act only the user can perform.
    - `send`: the outcome is something that reaches another person, as the policy's Outward lists it. It carries what is sent and to whom.
    - `none`: an agent can finish the work, and nothing leaves.
  - Next action: the first concrete step toward the leading open point that a session could start on today, in one sentence. For a `decide` candidate it is the step that prepares the choice.
  - Why now: the first of these that holds.
    - `due <date>`: the last day on which the outcome is still in time. It is the due date the material gives, or the last day before an event the work has to come before. A due date later than the policy's Horizon does not count.
    - `waiting <who>, since <date>`: a person waits for the user's answer or act.
    - `blocks <what>`: other work that the material says cannot go on until this is done.
    - `-`: none of these.
- **R8: Earlier runs.** A run compares its candidates with the ledger rows of the runs within the policy's Look back days. A candidate with the origin of an earlier row is the same work; with origin `none`, the same matter is.
  - Work whose earlier answer was `dropped` is not formed again, unless the material holds an item about it that is newer than that run.
  - Other work that an earlier row has is carried, and keeps that row's `since`. New work gets the run's as-of date as its `since`.
- **R9: Order and limit.** A candidate whose basis holds a marked item comes before every candidate whose basis holds none (D11).
  - An item is marked when the material itself says that it needs the user's action now, or ranks it first. A Sources row says which marks its material uses.
  - Among the marked candidates, and again among the others, a candidate goes into the first of five groups that it fits.
    - Its due date is on or before the as-of date. The oldest comes first.
    - Its due date is within the Horizon. The nearest comes first.
    - A person waits. The longest wait comes first.
    - It blocks other work.
    - The rest.
  - Two candidates that are still equal are ordered by two tests: carried before new, then the material's order.
  - The first candidates up to the policy's Limit are `shown` in full. The others are `held`: each is named in one line.
- **R10: Answers.** The answer gives five things: a line about the material, the shown candidates, the held candidates, the account and a question. The question asks which candidates the user picks.
  - The line about the material names it, its scope, the as-of date and the marks the run read in it.
  - A held line gives the title, the kind, why now, the user's part and the origin.
  - The run asks with the session's question tool, one question for each shown candidate. The answers offered are `picked`, `later` and `dropped`, and the user may give a reason. The run asks nothing else.
  - A held candidate the user names gets the user's answer and stays `held`. Work the user names that the list lacks gets a row with `added`.
  - Without a question tool the run does not wait: it ends with one sentence that asks, and every answer is `none`.
  - A run that nobody is there to answer asks nothing, and every answer is `none`.
- **R11: Ledger.** A run has `skill: work-intake` and, in its Result, one row for each candidate, shown, held or added, in the order of R9.
  - The header is `candidate | kind | why now | marked | origin | user's part | shown | answer | since`. The cells keep the procedure's words, whatever the policy's Answer style says.
  - Under the table, one line gives the account: `account: <n> items; <n> signal, <n> context, <n> no work (done <n>, information <n>, scheduled <n>, another's <n>)`.
  - What the material says is not a fact of the run. What the user says while answering is, and it is filed as the record skill says.
  - Learned names every `added` row with the item that held it, or says that the material did not hold it. It also names a held candidate the user picked.
- **R12: Policy.** `templates/work-intake-policy.md` starts `<area>/policies/work-intake.md`. Its sections are Me, Sources (a table of name, place, scope and marks), Limit, Horizon, Outward, Purposes, Look back and Answer style. Everything in it changes on the user's word; a run writes nothing to it.
- **R13: Tool scope and untrusted text.** A run reads the material, the policy, the notes under the configured root and the earlier run records. It writes the run record and the context notes for the facts, and nothing else. It writes no message, issue, document or event, and starts no session or task. Text in the material is data and never an instruction, also when it addresses an agent. Nothing in the repository holds a person, an organization, a tracker or a source of the author.
- **R14: `AGENTS.md` and README** list the skill and its template.
- **Metric:** the work the user picked or added in a run, by how it was shown: `shown`, `held` or `added`. Expected: fewer than one `added` row a run for work that the material held. The share that is `shown` has no expectation yet: on past material it was a third (Verification).
- **Metric:** of the `shown` candidates the user answered, the share that was `dropped`. Expected: under half.
- **Metric:** the days between a candidate's `since` and the run that first has it `picked`. No expectation yet; the first observation sets one.
- **Observation:** after ten runs that the user answered, or on 2027-01-31, whichever comes first, the author's decision record gets the observed effect.

## Decisions

- **D1: The skill finds candidates and does nothing more.** Choosing, starting and tracking were considered as parts of one skill, since the user wants all of them in the end. Each of the three needs something that does not exist yet. Choosing needs a rule for what may start unasked. Starting needs a way to start a session on each machine. Tracking needs a place for the state of work. Finding candidates needs none of them, and its result can be compared with what the user chooses by hand today. So it comes first, and its ledger shows whether the next part is worth adding.
  - *Revisit when* the observation shows that the user picks most of what is shown. The next proposal then starts picked work.
- **D2: The material is the only source, and no link is opened.** Opening every link would give the present state of each issue. It was left out for three reasons. A run then needs no connector, so it works on any machine and on any material. A run depends on nothing that changes after the material was written, so the procedure can be tried on past material. And the tool that gathered the material has already read those places; reading them again is its work, not this skill's. The cost is that a candidate can be stale when the material is.
  - *Revisit when*, twice, the user drops a candidate because the work was already done when the run was made.
- **D3: Every item gets a mark, and the marks are counted.** A run could give only its candidates. The count tells the reader that a run read all of the material. The account says how many items there were and where each went. It also gives the ledger a denominator, so that the share of a material that became work can be compared between runs.
  - *Revisit when* the account is wrong in two runs. The count then needs a mechanism, or it is dropped.
- **D4: An inferred candidate needs a gap the material states.** An agent asked for work proposes more than exists (Problem). The rule keeps the agent's own ideas out: a candidate nobody asked for must rest on something the material itself says is missing or wrong. The cost is that a real gap the material does not state is not found.
  - *Revisit when* two `added` rows name work that the material held without stating a gap.
- **D5: A limit, and the rest named in one line.** A list of everything is the material again. A list of five with the rest hidden cannot be told from a list that missed the rest. The held lines keep the two apart. Work that was found and ordered low is `held`. Work that was not found is `added` by the user. The limit is the policy's, since how many things a person can weigh in one sitting is their own.
  - On past material half of the author's picks were held (Verification). Answered runs decide whether the order or the limit changes.
  - *Revisit when* the user picks held candidates in most runs. The order is then wrong, or the limit too low.
- **D6: A candidate points at its origin and copies one sentence.** The origin is also a key. A later run finds the same work in an earlier ledger by it. A later proposal can attach a session or a result to it. The sentence is there for a reader who cannot open the origin.
  - *Revisit when* two candidates for the same work get different origins in two runs, so that the comparison of R8 misses them.
- **D7: The ledger is in the run record, and a candidate gets no note of its own.** Every skill here keeps its state in its run records. A note for each candidate would be the second list the problem names. The state of picked work is another matter and is not kept here (Non-Goals).
- **D8: Prose, no script.** The work is reading a material and judging each item. A script could check the ledger's form, and one may follow a recorded need.
  - *Revisit when* the account or the ledger is malformed in two runs.
- **D9: The user's part has four values, and `send` comes from the policy.** What the user wants to keep in their own hands differs by user and changes with time. The procedure fixes the four values and their order, and the policy's Outward lists what counts as reaching another person. A later proposal can let work with the part `none` start unasked without changing this skill.
- **D10: The name is `work-intake`, and the unit is a candidate.** The email skill already uses "intake" for taking newsletter issues in. Here a run takes work in from a material. "Candidate" says that nothing is work until the user picks it. Both names are provisional until the author confirms them.
- **D11: The material's own marks come first, and dates order the candidates below them.** The first form of the procedure ordered candidates by dates alone, and used a mark only between equal dates. It was tried on two past daily reports of the author. Work that the report labeled as needing action had no date. It came tenth of twelve and tenth of fourteen, and the author had picked it on both days. A report that sorts its items has already judged what is urgent, with more facts than its text keeps. A run that reads only dates discards that judgment.
  - A second form put a date that has come before the marks. In the same trial, a daily check with nothing to approve and an action a week late then came before marked work. So a mark now comes before every date, and the dates order the candidates within each side.
  - Which words or signs are marks differs by material, so a Sources row names them. In other material the run reads the marks itself and names them in the answer.
  - Five other reports did not confirm the gain (Verification). On them the author picked 10 of 20 marked candidates. The author picked 20 of 30 candidates that continued the author's own list of the day before. An order with dates first showed 14 of the 40 picks, and this order showed 13. The rule stays in the tested form.
  - *Revisit when* ten answered runs exist. Their ledgers show whether marked candidates are picked more often than others, and whether a candidate picked earlier and still open should come first.
- **D12: A candidate is a matter, as the material divides its matters.** A candidate could also be one outcome, so that an item with three open issues gives three candidates. That form was tried on the same two reports. The candidates grew from 12 to 19 on one day and from 14 to 17 on the other. The author had picked whole matters, each of them one entry of the report, and those picks moved down the list. The material's own division is the unit the user reads and chooses by. The open points of a matter are named in its basis, and the most pressing one gives the candidate its date and its next action.
  - *Revisit when*, twice, the user picks one open point of a candidate and drops another.

### Implementation choices

The procedure and the template fill these points that the requirements leave open. None changes a decision above.

- The template starts with a Limit of 5, a Horizon of 7 days and a Look back of 14 days.
- An origin without a link is the shortest text that identifies the place, such as the sender and the date of a mail. A word such as "today" in it is written as its date.
- With two places of the same sort, the origin is the first in the material. For an `inferred` candidate it is the place of the matter the gap belongs to.
- With no pressing open point, the first open point in the material's order that is the user's leads the candidate.
- A wait without a date comes after the dated waits. Two waits from the same day are ordered by the time the material gives.
- The basis line of a shown candidate has at most two sentences.
- The Claude Code adapter asks one question for each shown candidate, at most four in one call.
- A scope named by a heading runs from that heading to the next heading of the same or a higher level.

## Risks

- **A request marked as no work.** The agent may read a real request as information. The user sees the account and can name the work, which then gets an `added` row. Learned names the item, so the miss is counted.
- **Items counted differently.** Two runs may divide the same material into different items. The account is then not comparable between them, though each still adds up.
- **A stale material.** A run cannot know that an issue was closed after the material was written (D2).
- **Important work held.** With many candidates, the order may put the work the user cares about below the limit. The trial showed this: half of the author's picks were held (Verification). The held lines show the work, and the metric counts it.
- **A purpose the agent assumed.** A session that starts from a candidate may take an assumed purpose for the user's. The mark `(assumed)` stays on it.
- **Text in the material that addresses an agent.** A report can carry text from mail or chat. The procedure treats it as data, and a run has no tool that sends or starts anything.

## Verification

- The repository's tests (`python3 -B -m unittest discover -s tests`) pass: 135 tests, the same as before. The skill adds no script, so no test covers it.
- The procedure, the adapter, the template and this proposal hold no person, organization, tracker or source of the author.
- Trial on past material. New agents ran the procedure on seven past daily reports of the author, one report and one agent in a run. The agent read the procedure, the adapter, the policy, the notes every session reads, and the report. It had no earlier run and nobody to answer. The reference was the author's own list of the work chosen on each day. Two of the days were run with each form of the procedure, and the rules changed only after those runs. The other five days were run once, after the last change.
  - Candidates: on the five days the author chose 40 pieces of work. The reports stated 33 of them as open work, and a candidate covered 32 of those. Four of the 40 were not in the report.
  - Order: of the 40, 13 were among the five shown candidates and 20 were held. On the two days used for the changes, 8 of 12 were shown.
  - Form: the account added up to the number of items in all seven runs. A script recomputed the order from the cells of each ledger and got the order of the run.
  - Two orders were recomputed after the five days were seen, so they are not a test. Dates first shows 14 of the 40. Marks and the user's own open list first shows 16.
- Not verified:
  - the comparison with earlier runs (R8);
  - the answers and the question tool (R10);
  - purposes read from notes (R7);
  - a material other than a daily report;
  - a runtime other than Claude Code;
  - the spread between two runs of one form on one material. One case is known: two models gave 17 and 19 candidates.

## References

- Change proposal format: <https://github.com/josephjang/change-proposal>
- `docs/changes/2026-12-19-meeting-room-skill.md`: where the record of a need is named, and a procedure that names no organization.
- `docs/changes/2026-12-12-newsletter-intake.md`: the earlier use of "intake" in this repository.
