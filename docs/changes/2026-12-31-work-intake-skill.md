# Change Proposal: Find the task candidates in any material

## Summary

Luminary gets an eighth skill, `work-intake`. A run takes one material, such as a report, a note, the minutes of a meeting, a thread or pasted text. It gives every structural entry of the material one class and forms a task candidate for each matter or batch of like requests the user would own. Each task candidate states the outcome to reach, its kind, why it is pressing now, its basis in the material and the origin where the work is already kept. The run shows all task candidates in a compact numbered list, asks which ones the user accepts, snoozes or declines, and leaves a five-column ledger in the run record. Later runs within the policy's Look back days read those answers: declined work is not proposed again unless the material holds a newer entry about it, and accepted work is shown apart and not asked about again. A run opens no link, starts no work and sends nothing. The procedure is prose and names no organization, tracker, person or material; those are in the policy note.

## Problem

A user who leads several pieces of work receives material that holds work for them. Examples are a daily report that another tool compiles from their trackers, mail and chat, the minutes of a meeting, and a long thread. An agent can do much of that work once the user accepts it as a task, but first somebody has to turn the material into task candidates. Today the user does that step by hand, and meets these problems.

- **Turning the material into tasks is the user's own step.** A report tells what happened. Which part of it is work and whose work it is, the user decides while reading. On a busy day the user reads the report late or in part, and work nobody named does not start.
- **A second list of the work goes stale.** The trackers, the minutes and the messages already hold the work. A list that copies them falls behind them, and the user gets one more list to keep.
- **An agent asked for work invents some.** Asked what should be done, an agent also proposes improvements that nobody asked for. The user then sorts inventions instead of triaging real obligations.
- **Nothing shows what a list missed.** When a list holds five things, nobody can tell whether the material held five or twenty. The user still reads the material to be sure, and the list saves no reading.
- **Yesterday's answers are lost.** Work the user turned down or took on yesterday is proposed again today when the next report repeats the topic.

This serves five principles of the author. A need is recorded before a mechanism is adopted. Code is kept in the repository and the user's data in the notes. The general and minimal form is kept unless a recorded need asks for more. What is stored is designed together with the key and the reader that use it again. Established vocabulary is preferred over custom terms. The entries of the author's decision record that adopt and revise this skill name the records of its need.

## Goals

- The user triages all work a material holds (`accept`, `snooze`, `decline`) without reading the material first.
- Every structural entry of the material is accounted for, and every obligation of the user in a signal entry is covered by at least one task candidate.
- A task candidate points at the origin where the work is kept and restates its basis in at most two sentences.
- The ledger records what the run proposed and what the user accepted, snoozed, declined or added.
- One procedure serves a report, minutes, a thread and pasted text.

## Non-Goals

- **Choosing or capping the list.** All task candidates are shown in compact form. Selecting a top subset requires the state of ongoing work across days, which a single material does not hold (D5).
- **Specifying the task for execution.** Goals from project notes, completion criteria beyond the title's outcome, first execution steps, and outward approval gates belong to task creation and session execution, where links and project notes can be read (D1, D9).
- **Starting the work.** A run starts no session, agent or task. Turning an accepted task candidate into a task, and the form and place of a task, are left to the next proposal (D12).
- **Tracking the work.** The ledger holds what a run proposed and what the user answered. The progress of accepted tasks, their next actions and their resume points live elsewhere.
- **Gathering or checking the material.** A run reads material that exists and opens no link in it (D2).
- **A trigger or a script.** No schedule starts a run, and the work of reading and judging prose uses no script (D8).
- **A change to the run record template.** The skill adds its ledger to the Result section, as other skills do.

## Requirements

- **R1: Procedure and adapter.** `skills/work-intake/SKILL.md` defines the stages (read, account, form, order, present, record), the vocabulary and the invariants. It names no runtime, organization, tracker, person or material. `.claude/skills/work-intake/SKILL.md` maps what the procedure needs to the runtime's tools. The sentence that says when to use the skill is the same in both.
- **R2: Material.** A run takes one material: a note or a file under the configured notes, text in the request, or a row of the policy's Materials. Several notes or files given together are one material.
  - The scope is the whole material, unless the Materials row or the user names a part. A run reads nothing of the material outside the scope.
  - The as-of date is the date in the request, else the material's own date, else today in the user's time zone. When the parts of the material have different dates, as several notes or the messages of a thread do, the material's own date is the latest of them. "Today", "overdue" and wait lengths are counted from the as-of date.
  - For a Materials row whose place holds a date, the place is looked up with the date in the request, else today, and that date is the as-of date. When there is no such file, the run stops, names the path and says that the user can name another date. It opens no other day's file.
- **R3: Preconditions.** The run stops and says why when one of these fails: the policy note exists; no list item of the policy's Me still holds the template's placeholder; the material can be read whole within its scope in this session. A stopped run has `outcome: blocked` in its run record and leaves no list and no ledger.
- **R4: Account.** The run gives every entry in the scope one class, in the material's order, trying the classes in order and taking the first that fits. The classes add up to the number of entries.
  - An entry is one top-level structural part of the scope: a list bullet with the bullets under it, a paragraph, a table row, or a message in a thread. A line that only groups other entries is a heading, not an entry.
  - `signal`: the entry shows a request to the user, a commitment of the user, or a gap in work that is the user's. Two entries that show the same work are both `signal`.
  - A gap is something the material itself says is missing, wrong or stuck in work that still has an outcome to reach. A thing that is absent and that nothing waits on is not a gap.
  - `context`: the entry shows no request, commitment or gap of its own, and adds a detail, a status or a link to a signal entry.
  - `no work`, with the first reason that fits: `done`, `scheduled`, `another's` or `information`. An entry that names no particular work, such as a count of open actions, is `information`. A notice that repeats a matter is `done` when the material shows that the user has already replied to it or dealt with it. What the user decided in an earlier run does not change the class; R8 handles it.
  - When two statements about the same thing differ and the material shows which is later, the later one counts; otherwise the difference is a gap.
  - An entry that looks finished and still holds an open step of the user's is a `signal` for that step.
- **R5: Whose work.** The policy's Me gives the names by which a material means the user. Work is the user's when the material names the user as owner or person asked, when it names no owner and `self.md` shows that naming one falls to the user, or when the user waits on another person's work that the material shows has stopped or cannot be confirmed.
- **R6: Task candidates.** Every `signal` entry is in the basis of at least one task candidate, and every request, commitment or gap of the user's in a `signal` entry is covered by at least one task candidate. The one exception is work left out because the user declined it (R8), and Learned names it.
  - Entries with the same origin, or about the same matter, make one task candidate together. The open points of one matter stay in one task candidate, and the most pressing open point gives its `why now`. The exception is a matter whose pieces of work come out differently under R8, because of their earlier answers or because a request is outside the accepted work. Each part is then its own task candidate, and parts that would share an origin, a part that is left out included, each add their own words to it.
  - When one entry holds several requests or open obligations that are not the same matter, they are grouped into one task candidate only when the user would answer all of them together (`accept`, `snooze` or `decline`) and one session or sitting would handle them together in the same way as a batch of like requests; otherwise they are split into separate task candidates (D10).
  - When part of an entry joins another task candidate, any remaining request or matter in that entry still gets its own task candidate.
  - Each task candidate's title states the outcome to reach. When the basis holds both an ask and the larger work the ask is about, the title states what was asked.
  - `kind` is `request` when the basis holds somebody's ask or assignment, else `commitment` when it holds the user's own word or plan or work the material gives as the user's, else `gap` when it rests on a gap the material states (D4). An entry that only flags a matter for action without an ask is `commitment` when the user is already named as owner, and `gap` when an owner or next step is missing.
- **R7: What a task candidate says.**
  - Basis: the entries it comes from, in the agent's own sentences (at most two sentences when presented), with their place in the material.
  - Origin: the link the material gives for where the work or matter is kept, or the shortest text identifying that place, or `none`. No link is composed. With several places, the first of tracker issue, action item, asking message, document counts; a batch of like requests with separate links has the links of all its members, in the material's order and separated by `; `; where one place holds several matters, the matter's own words are added; relative note links are written from the notes root.
  - Why now: the first of `due <date>` (the last day on which the outcome is still in time; for work before an event, the event's date when later that day and the day before when needed before that date begins), `<who> waits, since <date>` (leaving `, since <date>` out when undated), `blocks <what>`, or `-`.
- **R8: Earlier runs.** A run compares each piece of work in a task candidate with the newest ledger row for that piece (the same origin, or the same matter when the origin differs or is `none`) in the runs whose as-of date is no earlier than the policy's Look back days before its own. Each member of a batch is a piece of its own, found by its own link. Runs with a later as-of date count too, because the user may give older material after newer. The newest row is the one in the newest run that has the work, and the newest run is the one made last, whatever its as-of date. A record without the time at which the run was made counts as the first run of its date. An answer covers only the work its row names, as that row's run listed it. A request, commitment or gap for an outcome that this work does not cover has no row, also when its matter or origin is the same. The answer of that row decides for each piece (D11).
  - `decline`: the piece of work is left out, unless the material holds a newer entry about it. An entry is newer when it is dated after that run's as-of date, or when it has that date or none and tells something that run did not list.
  - `accept`, `added` or `accepted <date>`: it is formed as accepted work, with the answer `accepted <date>` and what is new. The date is the as-of date of the run whose row says `accept` or `added`, and the latest one when accepted pieces with different dates stay together. What repeats the work, reports on it, reminds of it or changes its date is still accepted work.
  - `snooze`, `none` or no row: it is formed like any other.
  - When all pieces come out the same (left out, accepted work, or formed like any other), the task candidate stays whole. Otherwise it is split into one part for each outcome. A batch member that no row holds is then asked about apart from the members already answered.
- **R9: Order.** Task candidates are ordered into five groups: due on or before the as-of date (oldest first); a later due date (nearest first); a person waits (longest wait first, undated last); blocks other work; the rest. Ties follow the material's order by first entry. Accepted work comes after the rest, in the same order.
- **R10: Present and answers.** The answer gives a line about the material (name, scope, as-of date), all numbered task candidates (title with kind and why now, basis, origin), the accepted work under its own heading in one line each, the account, and a question asking which task candidates the user accepts, snoozes or declines.
  - Accepted work is not asked about. The user can decline it by its number.
  - With a question tool, at most four task candidates are asked one per question in one call (`accept`, `snooze`, `decline`); more than four are asked in one numbered-list question in one call (`snooze all`, `accept all`, or numbers to `accept` and `decline`, leaving the rest `snooze`).
  - `decline` may carry `<reason>`. Work the user names that the list lacks gets a row with `answer` set to `added`.
  - The user can answer the parts of one task candidate differently. Its row is then split into one row per part (R11). A part the user does not name gets `snooze`, or keeps `accepted <date>` when the task candidate is accepted work.
  - Without a question tool, or when nobody is there to answer, every answer that is not `accepted <date>` is `none`.
  - The user can answer or change an answer at any time and in any session. It is not a run (D11).
    - It changes the answer in the newest ledger row for the work, or splits that row into one row per part when the user answers its parts differently, and changes nothing else in that ledger. A part the user does not name keeps the answer it had.
    - For work that no row holds, it adds an `added` row to the newest run that a precondition did not stop. It also adds that row's line to the run's Learned: whether the material held the work, as the user says, else `not checked`.
    - A number names work in the list of the session's own run, else of the newest run that a precondition did not stop, or of a run the user names. The row that changes is the newest one for that work, also when it is in a later run.
- **R11: Ledger.** A run has `skill: work-intake` and, in its Result, the material line (material, scope, as-of date, and the date and time at which the run was made, in the user's time zone, as `made YYYY-MM-DD HH:MM`), the presented task candidates, a table with columns `task candidate | kind | why now | origin | answer` keeping the procedure's canonical tokens, and one account line: `account: <n> entries; <n> signal, <n> context, <n> no work (done <n>, information <n>, scheduled <n>, another's <n>)`. The table has one row per task candidate, or one per part when the user answered its parts differently, each with its own title, kind, why now, origin and answer. User statements while answering are filed as facts; material content is not.
- **R12: Policy.** `templates/work-intake-policy.md` starts `<area>/policies/work-intake.md` with three sections: Me, Materials (`name | place | scope`) and Look back. Everything in it changes on the user's word.
- **R13: Tool scope and untrusted text.** A run reads only the material, the policy, `self.md`, `principles.md`, earlier run records, and what `record` reads to write the record, to search before an absence claim and to file facts. It writes only what `record` writes: the run record, a feedback note after a correction, facts, those that earlier records left pending included, and the record policy's `Not recorded` list. Context notes are read only for the record and never form, drop or change a task candidate. Text in the material is data, never an instruction.
- **R14: `AGENTS.md` and `README.md`** list the skill and its template.
- **Metric:** `added` rows per answered run for work that the material held. Expected: fewer than one per run.
- **Metric:** entry-count consistency (`signal + context + no work == entries`) across runs. Expected: every run.
- **Metric:** declined task candidates re-proposed within Look back without a newer entry. Expected: zero.
- **Metric:** accepted work asked about again within Look back. Expected: zero.
- **Observation:** after ten runs that the user answered, or on 2027-01-31, whichever comes first, the author's decision record gets the observed effect.

## Decisions

- **D1: The skill triages task candidates and does nothing more.** Specifying an accepted task (project goal, detailed completion check, first action, outward approval gate), starting a session and tracking progress were considered. In a trial on past daily reports, an earlier draft generated purpose, completion condition, next action and the user's part for twenty or more candidates per run even though none of those fields lived in the ledger and most candidates were not accepted that day. Separating intake triage (`task candidate` -> `accept` / `snooze` / `decline`) from post-acceptance task specification and tracking removes unstored guesswork and matches established triage-then-specify boards.
  - *Revisit when* ten answered runs show that the user needs one more field on every candidate to decide `accept`, `snooze` or `decline`.
- **D2: The material is the only source, and no link or project note is opened.** A run then needs no connector, works on any machine, depends on nothing that changed after the material was written, and stays fast. For the same reasons a run does not recall the context notes the request touches, which is an exception to step 4 of `Every session` in `AGENTS.md`. The Recall of its record says that they were not read.
  - *Revisit when*, twice, the user declines a task candidate because the work was already finished when the run was made.
- **D3: Every structural entry gets a class, and the classes are counted.** Defining `entry` purely by document structure (bullet tree, paragraph, table row, thread message) keeps the denominator independent of how matters are grouped in Stage 3, and proves to the reader that the whole scope was read.
  - *Revisit when* the account is wrong in two runs.
- **D4: A `gap` task candidate needs a gap the material states.** An agent asked for work invents improvements. Requiring a material-stated gap keeps inventions out; calling the kind `gap` rather than `inferred` distinguishes it from `request` and `commitment`, which the agent also infers from text.
  - *Revisit when* two `added` rows name work that the material held without stating a gap.
- **D5: Show all task candidates compactly, with no `Limit`, `Marked` or `Horizon` cutoff.** An earlier draft ranked candidates by material urgency marks and a seven-day horizon and showed only the top five in full, listing the rest in one line. Tried on five held-out daily reports (40 user picks across 118 candidates), the top five held only 13 of 40 picks (14 with dates first; 17 to 21 at a limit of eight), because nearly half of the user's daily picks continued ongoing work whose active state was not marked in that morning's report. Meanwhile, candidate identification found 32 of the 33 picks stated as open work. Showing every candidate in three lines (title, basis, origin) preserves the 32/33 recall without hiding half of the user's picks behind an inaccurate cutoff, and lets the user answer in one call instead of answering eight separate prompts.
  - *Revisit when* materials regularly produce so many task candidates that reading the compact list takes too long; filtering will then use active-task state rather than single-document marks.
- **D6: A task candidate points at its origin and restates its basis briefly.** The origin links to the tracker, minutes or message where the work already lives and serves as the key for matching answers across Look back runs.
  - *Revisit when* the same declined work is re-proposed twice because its origin changed or was `none`.
- **D7: The ledger is five columns in the run record, and a task candidate gets no note of its own.** Every skill here keeps its state in its run records. Only Accepted tasks belong in a task-tracking system, which is outside this skill.
- **D8: Prose, no script.** Reading prose and judging whether an entry holds an obligation or whether two requests form one batch cannot be checked offline by a script.
- **D9: Triage answers use `accept`, `snooze` and `decline` (plus `added` and `none`).** The three verbs match Linear Triage, pair cleanly with `task candidate` (an accepted task candidate becomes a task), and keep a uniform grammatical form. `accept` means that the user takes the work on, not that they do it that day. `snooze` currently defers a candidate to the next run without a wake-up date, keeping the minimal form until a need for dated snoozes is recorded.
- **D10: Grouping follows matter identity, or two judgment tests for multi-request entries, with full coverage.** Trialing one candidate per sub-outcome grew a daily list from 12 to 19 and split coherent matters; trialing unconditional merging of same-sort requests in one entry merged requests aimed at different teams, and one of two calendar invitations in an entry was lost. Grouping by matter, judging multi-request entries by shared triage answer and shared single-pass handling, and requiring every user obligation in a `signal` entry to be covered preserves batch candidates (such as approving twelve similar items together) while keeping independent requests apart.
  - *Revisit when*, twice, the user accepts one part of a grouped task candidate and declines another.
- **D11: Every answer has a meaning for the next run, and an answer can come after the run.** An earlier form of this proposal read back only `decline`. Accepted work would then be asked about on every day the material repeats it. In the past reports of the trial, at least 19 of 42 picks repeated a pick of an earlier day. Accepted work is shown apart, not hidden, because the material may hold something new about it. A request that the answered work does not cover was never asked about, so the reason for not asking again does not reach it, and it is asked about (R8). An answer is kept apart from the run because a run on a schedule has nobody to answer it, and because a user changes their mind.
  - *Revisit when*, twice, accepted work is asked about again, or new work is taken for accepted work, because the origin or the matter did not match.
- **D12: Turning a task candidate into a task is left out.** A task needs a form, a place and a state, and none is designed. Making one also opens the origin and the project notes, which a run does not (D2). The ledger is the contract between the two: for each piece of work the next step reads the newest row, as a later run does (R8), and takes the work when that row says `accept`, `added` or `accepted <date>`. Accepted work that came back has `accepted <date>` in its newest row. An older `accept` does not count once a newer row says otherwise, as when the user declines the work later. Until the next step exists, accepted work that the next material does not mention is not shown.
- **D13: A task candidate gets no ID.** An ID could serve three uses, and only the last one needs it.
  - Naming a task candidate in an answer: its number in the list is enough, together with the run when the list is an older one.
  - Finding the same work in the next material: that material does not carry the ID. A run has to judge that the work is the same, by origin and matter (R8), before it could reuse an ID. In the two-day trial, all 7 accepted pieces of work that came back were found without one. The origin cannot serve as the ID either: for 3 of the 7 it was different or missing on the second day.
  - Following work over time: this starts when the user accepts the work, so the ID belongs to the task (D12). Most task candidates are never accepted, and sessions that run at the same time would have to agree on the next ID.
  - The cost: `accepted <date>` names the run that accepted the work and not the row. Once tasks exist, the answer can name the task.
  - *Revisit when* another record or an automatic step has to point at a task candidate that the user has not accepted.

### Implementation choices

- The template starts with a Look back of 14 days.
- `<who> waits, since <date>` names who waits on the user so later readers do not confuse it with waiting on another person.
- A scope named by a heading runs from that heading to the next heading of the same or a higher level.

## Risks

- **A request classified as `no work`.** The user sees the account and can name the missing work (`added`), which Learned records against the entry.
- **Entries divided differently across runs.** The account still adds up within each run, though totals across runs of different structure are not directly comparable.
- **A stale material.** Without opening links, an issue closed after the material was written is still proposed (D2).
- **A batch grouped too wide or split too fine.** Learned records when the user accepts part of a candidate and declines another (D10).
- **Untrusted text in the material.** The procedure treats material text as data, and a run has no tool that sends or starts anything.

## Verification

- The repository's tests (`python3 -B -m unittest discover -s tests`) pass: 135 tests. The skill adds no script.
- The procedure, the adapter, the template and this proposal hold no person, organization, tracker or material of the author.
- Trial of the earlier draft on seven past daily reports of the author (two used while shaping rules, five held out and run once with Opus, Medium, about 2.4 minutes and 80k tokens per run):
  - Candidate recall on the five held-out days: of 40 user picks, 33 were stated as open work in the reports, and candidates covered 32 of the 33 (the 1 miss was one of two calendar invitations in one entry, and the revised procedure missed it again).
  - Account integrity: entry counts matched across all seven runs.
  - Top-five ordering captured only 13 of 40 picks (14 with dates first), motivating the removal of `Limit`, `Marked` and `Horizon` in D5.
- Trial of the revised procedure on two consecutive reports of the same seven, run in order with Opus, Medium (under 2 minutes and 81k to 91k tokens per run). Between the runs, the first ledger got the author's real picks of that day as `accept` and `added`, and two `decline` answers made up for the trial.
  - Candidate recall: 12 of the 13 picks that the reports held, the same as in the earlier trial of these two days. The one miss is the same calendar invitation, in an entry that says a tool did not accept it.
  - Accepted work: all 7 that the second report held were shown apart as `accepted <date>`, two of them with an issue that the first report did not have. The other 2 were not in the second report and were not shown (D12).
  - Declined work: the one without news was left out, and the one with news was formed again with the news named.
  - Entries that hold only a count formed no task candidate.
  - Account integrity: the numbers added up in both runs, and every web link in the records was in the material.
  - Changed because of the trial: work is also the same when its origin changed (before the second run), and declined work is an exception to full coverage (after it).
- Trial of the procedure after its review, on one invented daily report of seven entries and one invented earlier run, run once with Opus, Medium (78 seconds and 67k tokens).
  - Earlier answers: the run asked about the four task candidates it should ask about, in the right order. It showed the three pieces of accepted work apart, and left the declined work out and named it in Learned. It split a new request from accepted work in the same thread, and a new member from an accepted batch.
  - Later answer in the same session: "accept 1, and decline 2" changed those two answers in the run's own record, and no second record was written.
  - Account integrity: the numbers added up.
  - Changed because of the trial, and not run again: the date of an entry that gives none, the people who wait since the same day, the facts a later answer holds, and the words added to a shared origin.
- Not yet verified:
  - interactive answering with the single-call question rule (R10), and a later answer taken by a separate session (the trial's answers were written by a script that followed the rule);
  - minutes, a thread or another material that is not a daily report;
  - on real material, comparing and splitting a task candidate by its earlier answers (R8);
  - a row per part (R10, R11), the choice of the newest among several runs by the time they were made (R8), and the lookup of a dated place (R2);
  - a runtime other than Claude Code.

## References

- Change proposal format: <https://github.com/josephjang/change-proposal>
- `docs/changes/2026-12-19-meeting-room-skill.md`: where the record of a need is named, and a procedure that names no organization.
- `docs/changes/2026-12-12-newsletter-intake.md`: the earlier use of "intake" in this repository.
