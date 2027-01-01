# Change Proposal: Keep task candidates in one list until the user decides

## Summary

`work-intake` gets one note, `<area>/task-candidates.md`, that holds every task candidate the user has not decided, every one they accepted or declined, and every one that needs no decision any more. We call this note the candidate list. A run reads the candidate list instead of searching earlier run records, and compares the material with it. New work is shown in full, earlier work only when something changed, and the rest as a count. A task candidate stays undecided until the user accepts or declines it, or until the material shows that nothing is left to decide. The run record still says what each run proposed and what the user answered, but it no longer holds the current state.

This change does not design the task. It does not decide the form, the place or the states of accepted work.

## Problem

Today a run writes its task candidates and the user's answers into a table in its run record. The next run searches the run records of the last 14 days (`Look back` in the policy) and takes the newest row for each piece of work. A run record says what happened on one day. The skill also uses it to find what is true now, and that causes these problems.

- **Undecided work disappears.** A snoozed task candidate comes back only when the next material mentions it. In two runs on consecutive real reports, the user snoozed 11 task candidates on the first day. The second report held 8 of them as open work, and it said that 1 was resolved. The other 2 were not in it, so the run did not show them.
- **The 14 days are shorter than the gaps in real material.** We counted the tracker issues in 45 daily reports of two months. 118 issues appeared in more than one report. 64 of them were missing from at least one report in between, and 11 came back after more than 14 days. Not every issue is the user's work, so these numbers only show the tendency.
- **What the user says has no place.** The user accepted work and gave it a new due date. The table had no cell for that date, so the next run showed the old one.
- **Nobody can see the current state.** It exists only as the result of reading several tables. The user cannot open it, and each run has to work it out again.
- **One link is too little to find the work again.** A row keeps one origin. In the two real runs and an earlier trial, 16 pieces of work came back on the next day. 5 of them had another origin or none. For one of these, the first report already named the links that the second report used, but the row did not keep them.
- **The same work is asked about in full every day.** On the second day, 8 of the 12 questions were about work that the user had snoozed the day before.

## Goals

- Undecided work stays visible until the user decides or nothing is left to decide, also when no later material mentions it.
- The user can open one note and see what is undecided, accepted, declined and closed.
- A run spends the user's attention on what is new or changed.
- What the user says about a task candidate, such as a due date or a reason, is used by every later run.
- No run needs an earlier run record to know the state of a task candidate.

## Non-Goals

- **The task.** Its form, place, states and the way it is finished are left to a later proposal. An accepted task candidate becomes a task, and no form for a task exists yet. Until then `## Accepted` is a temporary place: it keeps the work from being asked about again and keeps the user's due date. The proposal that designs the task moves these entries and removes the section.
- **An ID for a task candidate.** The decision in `docs/changes/2026-12-31-work-intake-skill.md` (D13) stays. The list finds work by its links and its matter.
- **Reading the origin.** A run still opens no link (D2 of that proposal). The list can therefore hold work that was finished elsewhere.
- **A date for `snooze`.** No need for it is recorded.
- **A schedule or a script.** A review of the list starts when the user asks for it.
- **Rewriting earlier run records.** They stay as they are.

## How it works

![Today a run searches the run records of 14 days for the state and adds its own rows to them. With the candidate list it reads and updates one note, and the run record only keeps the history.](2027-01-01-task-candidate-list/storage.svg)

Figure 1. Where a run finds the state. Today the run records hold the history and the state together. With this change, the candidate list holds the state.

### The candidate list

The note has four sections, `## Undecided`, `## Accepted`, `## Declined` and `## Closed`. The section gives the state of the entry. Closed means that nothing is left to decide: the work is finished or cancelled, or another person has taken it over. It does not mean that the user decided something. Each task candidate is one entry: a level-3 heading with its title, and one line for each field. The headings and the field names are in English, because the procedure reads them. The values are in the configured language.

This example is invented.

```markdown
## Undecided

### Name an owner for the two login defects
- kind: gap
- why now: the release manager waits, since 2027-02-27
- waiting: the release manager, since 2027-02-27
- links: https://tracker.example/APP-46; https://tracker.example/APP-47; https://tracker.example/APP-32
- seen: 2027-03-01 to 2027-03-02
- shown: 2027-03-01
- latest: 2027-03-01 Neither defect has an owner, and the release manager has no reply on who takes them.

## Accepted

### Share the team's goals for the year
- kind: commitment
- why now: due 2027-02-23
- user due: 2027-03-05
- links: `Minutes/2027-02-21 Planning.md` (team goals)
- seen: 2027-03-01 to 2027-03-02
- shown: 2027-03-02
- latest: 2027-03-02 Two questions are still open.
- answered: 2027-03-01

## Declined

### Join the vendor's product survey
- kind: request
- links: Survey mail (2027-02-26)
- seen: 2027-02-26 to 2027-02-26
- shown: 2027-02-26
- latest: 2027-02-26 The vendor asks for answers by 2027-03-12.
- answered: 2027-02-26
- said: We do not take part in vendor surveys.

## Closed

### Write a plan for the missed alerts
- kind: request
- why now: due 2027-03-02
- links: https://tracker.example/APP-22
- seen: 2027-03-01 to 2027-03-02
- shown: 2027-03-02
- latest: 2027-03-02 The issue was set to Done at 08:40.
- closed: 2027-03-02 finished, by the run ("Alerts")
```

Each field is there because a step reads it.

| Field | What it holds | What reads it |
|---|---|---|
| title | The outcome to reach | Matching, and every list the user sees |
| `kind` | `request`, `commitment` or `gap` | The line that shows the work, and the ledger |
| `why now` | The most pressing value among the open points, from the material. A due date stays until the material gives another one for the same point or shows that the point is closed | The order, and the check for a due date that has arrived |
| `waiting` | Every person who waits for the user, and since when. A person stays until the material or the user says that they have the answer. `why now` can hold a due date instead, so the person has a field of their own | The check for a long wait, and the check for old work |
| `user due` | The due date the user gave | The same as `why now`, and it counts over it |
| `links` | The origin first, then every other link or place name in the basis that is about this work | Matching |
| `seen` | The first and the last as-of date of material that held the work | The age, and the check for news |
| `shown` | The day on which a run or a review last showed the entry to the user. An entry without it holds something the user has not seen | The check for what to show |
| `latest` | The date, and each open point with its due date and what the material last said about it. At most two sentences, or one short sentence for each point when there are more | The checks for news and for a due date that has arrived |
| `looks closed` | The date and the reason why the entry seems closed, when the run may not close it (R6) | The count of unchanged work, and a review |
| `closed` | The date, the reason (`finished`, `cancelled` or `handed over`), who closed it, and the place in the material | The line that shows the work, and the return of a closed entry (R6) |
| `answered` | The date of the user's `accept`, `decline` or `close` | The line that shows the work, and the choice between two entries for the same work |
| `said` | What the user added in their own words | The line that shows the work, and a rule proposed for the policy |

A field without a value is left out. Only the title is required, so the user can write or change an entry by hand. A run shows such an entry once, and then it has `seen` and `shown` like any other. When an accepted, declined or closed entry has neither `answered` nor `closed`, the user moved it by hand: it counts as the user's answer, with an unknown date.

Two dates are kept apart. The as-of date is the day that the material describes, and it dates what the material says: `seen`, `latest` and words such as "today". The day of the run is the day on which the run is made. `shown` holds it, and the checks for due dates, waits and old work count from it, as do the order and the lengths of waits. For a report of the same morning, the two are the same day.

![An entry starts as undecided. The user's answers move it to accepted, declined or closed. The run only closes undecided work that the material states is closed, and takes such a close back.](2027-01-01-task-candidate-list/states.svg)

Figure 2. How an entry moves between the sections. The figure shows the usual moves. Requirement R2 gives every answer, and R6 gives the two moves of the run. The run takes back only its own close, never a close by the user.

### A run

1. **Read** the material, the policy and the whole candidate list. When the note does not exist, the run creates it with the four sections, and says so in the answer.
2. **Account** for every entry of the material, as today.
3. **Match, then form.** The run first compares every entry of the material, whatever its class, with the list. A reply, a new owner or a finished issue is often not a `signal`, but it can be news about work in the list. Then it takes each request, commitment or gap of the user's in the `signal` entries. What no entry of the list covers becomes a new task candidate, by the grouping rules of today. Work in the list therefore keeps its unit, whatever grouping the next material uses.
4. **Save** the new task candidates under `## Undecided`, and the new values of the matched entries. An entry that has news, or that the run closed, merged or marked with `looks closed`, loses its `shown` line. An entry that is shown only because of the time that has passed keeps it, since the next run finds it again by the same check. This happens before the user is asked, so a run that is interrupted while it waits for an answer loses nothing: the next run shows every entry without `shown`.
5. **Present** the result and ask.
6. **Apply** the answers to the list, set `shown` for every entry that was shown, and write the run record. An entry whose section or `latest` changed after the list was shown does not get `shown`, because the user has not seen that change. A run that nobody is there to read does not set `shown`.

### What the user sees

![Four questions in order decide whether work is shown as new, closed, changed or old. Work that matches none of them is only counted.](2027-01-01-task-candidate-list/shown.svg)

Figure 3. What a run shows for new work and for undecided entries. The numbers on the right are our reading of the second real report. Accepted, declined and closed entries, and entries that only look closed, are not in the figure. The list below covers them.

- **New**: three lines each, as today (title with kind and why now, basis, origin).
- **Changed**: one line for each undecided entry that has news, whose due date has arrived, or in which a person has waited without news for 7 days. The line gives the title, why now and what changed.
- **Accepted**: one line for each accepted entry that has news or whose due date has arrived.
- **Declined or closed, with news**: one line each, with the earlier answer, its date and the reason.
- **Closed in this run**: one line for each undecided entry that the run closed, with the reason and the place in the material.
- **Looks closed**: one line for each entry that seems closed and that only the user can close.
- **Old**: the numbered titles of all undecided entries that nothing has mentioned for 30 days, with one question for all of them (R14).
- **Unchanged**: a count only, with the number that are past their due date, the number that were told earlier as `looks closed`, and the oldest first `seen` date among them.
- The account of the entries, as today.

An entry without `shown` was saved by a run that was interrupted or that nobody attended. Undecided work without `shown` is shown in full and counts as new. Other work without `shown` is shown in the group where it belongs, so the user also learns of a close or a merge that they have not seen.

The numbers run through all lines, so that the user can name any of them in the answer.

## Requirements

- **R1: One list.** `<area>/task-candidates.md` holds the current state of every task candidate, in the form given above. `work-intake` is the only skill that writes it. A run, a later answer and a review read the state only from it, never from a run record.
- **R2: What moves an entry.** An answer of the user moves an entry. A run moves an entry only when it closes undecided work, or when it takes that back (R6). No entry is deleted or expires, except that two entries for the same work are merged (R5). The policy's `Look back` is removed from the template, and the procedure does not read it.

  | Answer | What happens to the entry |
  |---|---|
  | `accept` | It moves to `## Accepted`, and `answered` gets the day of the answer. A due date the user gives goes to `user due` |
  | `decline`, with or without a reason | It moves to `## Declined`, and `answered` gets the day of the answer. The reason goes to `said` |
  | `close`, with or without a reason | It moves to `## Closed`, and `answered` and `closed` get the day of the answer |
  | `snooze`, when the user names the entry | It moves to `## Undecided`, or stays there, and `answered` and `closed` are removed. This is how the user takes back an earlier answer, or a close by the run |
  | `snooze all`, `keep`, or no answer | It stays in its section. A declined entry that was shown because of news stays declined |
  | `added` | A new entry goes to `## Accepted`, with what the user said. `seen`, `shown` and `answered` get the day of the answer |

  Every answer sets `shown`, except for an entry that changed after its list was shown. With any answer, a due date goes to `user due`, and other words of the user about the work go to `said`. When the user says that a person has the reply, that person leaves `waiting`. An entry that leaves `## Closed` loses `closed`. An answer, or news that shows the work open, removes `looks closed`.

- **R3: The same work.** A shared link leads the run to an entry, and the entry covers the work when its outcome does. Without a shared link, the entry covers the work when the matter and the outcome are the same.
  - A new open point in the matter of an undecided entry joins that entry as news. This also holds when the same matter has an accepted, declined or closed entry. The run may then change the title, and the line shows the earlier title too.
  - When the matter has only accepted, declined or closed entries, a request, commitment or gap for an outcome that they do not cover becomes a new task candidate. Its basis names the earlier entry.
  - When the run is not sure that an entry covers the work, it shows the work as a new task candidate. The basis names the entry it may belong to. The run never counts such work as unchanged.
  - Every link of the basis that is about the work is added to `links`. No link is removed by a run.
- **R4: News.** An entry has news when the material says something about the work that `latest` does not. Examples are a reply, a new owner, a new date, a new request and a changed status. A person who asks again is also news, for declined work too: nobody told them about the decline, so they may still need a reply. The same content in other words is not news. A statement has the date of its own line or message, else the as-of date of the material, and `latest` keeps that date. A mention that is not news leaves `latest` as it is. A statement that is older than `latest` cannot change a status or a date that the entry has. It can add links, an earlier first `seen` date, an open point or a due date that the entry lacks. An added open point or due date is news. When two statements of the same date conflict and nothing shows which is later, the state stays, and the conflict is news.
  - A due date has arrived when it is on or before the day of the run, and `shown` is before it. The due date is `user due`, else each date in `why now` and `latest`. An overdue entry is therefore shown once for its date, and after that it is counted as past its due date.
  - Someone who waits is not forgotten. An undecided entry with `waiting` is shown again when 7 days have passed since `shown`, also without news. The line gives the length of the wait.
  - Both checks cover entries that the material does not mention. The check for a due date covers undecided and accepted entries.
  - When the material gives a due date other than `user due`, the line gives both and says which one is the user's. The user's date counts until the user changes or drops it.
- **R5: Splitting and merging.** When the user answers the parts of an entry differently, each part becomes its own entry with its own title. It gets the links, the kind, the why now and the open points that are about it, as far as the entry shows them, else a copy. It keeps `seen` and `shown`. A `user due` goes only to the part for which the user gave it. When a run finds two entries for the same work, it merges them: all links, the earliest and the latest `seen` date, the newest `latest`, and everything in `said`. Between two entries with an answer, the later `answered` counts, with its `user due`. An entry with an answer counts over one that a run closed. The merged entry loses its `shown` line, and the answer names each merge. When exactly one of the two is undecided, the run does not merge them, because that would decide the work without the user. It names the other entry in `latest` of the undecided one and shows that as news, so the user can answer it once.
- **R6: Closed work.** When the material states that the work of an undecided entry is finished or cancelled, or that another person has taken it over, the run moves the entry to `## Closed`. It tells the user in one line, with the place in the material.
  - The material has to state it for every open point of the entry. A person in `waiting` whose question is not answered by it is an open point too. When only some points are closed, that is news, and the entry stays undecided.
  - When a date has passed and the work seems pointless now, the run does not close the entry. It writes `looks closed` and asks about it in one line.
  - An accepted entry is the user's work, and what finishes it is decided with the task. The run writes `looks closed` and tells the user once. The entry moves when the user answers `close`.
  - When a later statement shows closed work as open, an entry that a run closed goes back to `## Undecided` as news. An entry that the user closed stays, and is asked about like declined work with news.
- **R7: Questions.** With at most four numbered lines that can be answered and no old work, the run asks one question for each. Otherwise it asks one question that offers `snooze all` and `accept all`, and the user can name numbers for `accept`, `decline` and `close`. When something looks closed, the question also offers to snooze all and close these. Old work gets a second question in the same call. `accept all` covers only the new and the changed undecided work. Declined or closed work with news is asked about, as today. Accepted work is not asked about, except whether it is closed. A question about one accepted, declined or closed entry offers `keep`, which changes nothing, and not `snooze`, which would take the earlier answer back. Work that this run closed is not asked about. The user can still name its number, for example to take the close back.
- **R8: Later answers.** The user can answer at any time and in any session, in conversation. The note is for reading. A run accepts an entry that the user changed by hand, but the form is not designed for answers in the note. An answer changes the entry in the list. It changes the ledger of a run only in the session of that run. In another session, that session's own record gives each changed entry with its old and its new answer.
  - A number means the list of the run the user names, else the list that this session showed last, in a run or a review. Without either, it means the list in the newest run record of the skill. That record is then read only to learn which title the number had.
  - In that last case, the user may mean a review or a run of another session. The agent therefore confirms the titles before it changes anything.
  - The agent always names the changed entries by their titles. An answer to the list of an unattended run sets `shown` for the entries of that list whose section and `latest` are still what the list says.
- **R9: Review.** When the user asks for the list, the agent shows it with numbers and without reading any material: first what looks closed, then the undecided entries with the earliest last `seen` date first, then the accepted entries. Declined and closed entries are shown only when the user asks for them. The answers are taken as in R8. A review is not a run.
- **R10: Run record.** The ledger keeps its five columns and has one row for each numbered line. It says what the run proposed and what the user answered then. A line of work with an earlier answer that the user did not change has `accepted <date>`, `declined <date>` or `closed <date>`. Work that the run closed has `closed: <reason>`. Under it, next to the account line, one line gives the list: `list: <n> undecided (<n> new, <n> looks closed, <n> changed, <n> old, <n> unchanged), <n> accepted, <n> declined, <n> closed (<n> by this run)`. An undecided entry counts once, in the first of these groups that fits it, and it is shown in that group. Work that an earlier run told as `looks closed` counts as unchanged when nothing else applies. The numbers in the first brackets therefore add up to the number before them. All are counted before the answers are applied. Each `signal` entry that was matched to an entry without a line of its own, in any section, is named with the title of that entry, so that a wrong match can be found.
- **R11: Coverage.** Every request, commitment or gap of the user's in a `signal` entry is covered by a new task candidate or by an entry of the list. This replaces the present exception for declined work.
- **R12: Shared note.** The list is read again immediately before each write. A write changes only the lines of the entries it is about. Before new entries are added, they are compared with the entries that another session added in the meantime. When an entry has moved in the meantime, the move stands unless the user's present answer is about that entry.
- **R13: Other documents.** `AGENTS.md` names the note in the description of `area`, and says where a skill keeps its state: in the ledger when it ends with the run, and in one note of the user when it changes over many runs. `README.md`, `luminary.example.toml`, the Claude Code adapter and the policy template follow. These rules of the present procedure change with the list:
  - A run and a later answer may write the candidate list. An answer in another session changes no ledger, and work that the user adds there gets an entry in the list only.
  - The date in `accepted <date>` is the day of the answer, not the as-of date of a run.
  - The lines come in the order of "What the user sees", and the present order applies inside each group. `user due` counts over the date of the material.
  - A due date or a reason that the user gives for a task candidate is kept in the list and is not filed into a context note as well. Other facts are filed as today.
- **R14: Old work.** An undecided entry is old when its last `seen` date and its `shown` date are both 30 days or more before the day of the run, no due date is still to come, and it has no `waiting`. A run puts all old entries into one question, which offers to decline them all. Nothing moves without an answer. Because `shown` is then set, the same entries are not asked about again for 30 days.
- **Metric:** closes by a run that the user took back. Expected: zero in the first ten.
- **Metric:** entries that disappeared, or moved for a reason not named in R2. Expected: zero.
- **Metric:** work that was counted as unchanged although it was new or changed, found by the user or by a later run. Expected: zero.
- **Metric:** two entries for the same work, found by a later run or by the user. Expected: fewer than one in five runs.
- **Metric:** the number of undecided entries, and the oldest first `seen` date among them, in each run. There is no target yet. The observation says whether the list only grows.
- **Observation:** after ten runs that the user answered, or on 2027-01-31, whichever comes first.

## Decisions

- **D1: One note for all task candidates.** Three ways were compared, and the user chose the first.

  | | One list | One note for each task candidate | Each run copies all open rows into its record |
  |---|---|---|---|
  | Finding the state | Read one note | Read the properties of every note in a folder | Read the newest run record |
  | Seeing it without an agent | Open the note | Needs a database view | Find the newest record |
  | Two writers at the same time | They change the same file | Mostly safe | Two runs on the same day give two states |
  | Splitting and merging | Change entries | Create and close notes, and repair links | Change rows in the next copy |
  | Cost | The note grows with what the user does not decide | Most notes are for work that is never accepted, and the note name becomes an ID | The record of one day still holds the current state |

  The list fits the decision against IDs (D13 of the earlier proposal). `stylist` already works this way: the inventory is a document of its own, and the run record has one line for each change.
  - *Revisit when* an edit to the list is lost or doubled twice, or when the undecided entries stay above 100.
- **D2: The list holds the undecided work, not only the answers.** The user decided this. Remembering only the answers would be simpler and would leave no old entries, but work that the material stops mentioning would still disappear. The cost is that the list needs care (D7, Risks).
- **D3: Only new and changed work is shown.** The user decided this. Showing everything in full each day hides nothing, but the answer grows with every undecided entry. Showing only new work and collecting the rest once a week is the shortest, but news and due dates would be missed in between. By our reading of the second real report, this rule gives 4 new lines, 7 changed lines, 1 closed line and 3 unchanged. Today's rule asked about 12 task candidates in full. It shortens what the user reads more than it lowers the number of questions.
- **D4: The state moves out of the run record.** In this repository, the next run of a skill reads its state from the ledger (`AGENTS.md`, "Skills"). That fits skills whose next run needs only what the last run did. A task candidate stays open over many runs and changes between them, and the user also changes it. The ledger stays as the history.
- **D5: One list for all parts of the user's life.** A field or a note for each part, such as the job and private life, would keep them apart. No need is recorded, and the vision note leaves the question open.
  - *Revisit when* the user says that work of another part is in the way.
- **D6: The run closes undecided work, and the user closes accepted work.** Asking the user each time was considered. The move is inside the note and easy to take back, and each close is told in one line. The vision note asks for a check where work is hard to undo (principle 8), and this is not such a place. Accepted work is different: an issue can be done while the user's own part is open, and no completion condition exists before the task is designed.
  - *Revisit when* the user has taken back two closes of a run, or when the task is designed.
- **D7: Old work is asked about in one question after 30 days.** The user decided this. Only counting it gives a busy user no reason to start a review. Closing it without an answer would be against D2. In the 45 reports, an issue came back 280 times, and 3 of these were after more than 30 days. The reports cover only two months, so later returns are not counted.
- **D8: All links are kept, and a link alone does not decide.** Keeping only the origin missed work whose tracker issue changed. Broad links, such as the issue of a whole project, are shared by different pieces of work. So a link finds the entry, and the outcome decides.
- **D9: In doubt, the work is shown.** Today a wrong match with a snoozed row does no harm, because the work is asked about anyway. With this change, a wrong match with an unchanged entry would hide new work. One line too many costs less than that.
- **D10: Accepted work follows the same rule for what is shown.** Showing every accepted entry each day was considered. Until tasks exist, accepted entries leave their section only with `close`, so that list would also grow. The user can see all of them in the note or in a review.
- **D11: The user answers in conversation, not in the note.** A line for the answer in each entry would let the user answer on a phone, and would suit a run that nobody attends. The note would then hold two states until the next run reads the answer. No need for it is recorded.
  - *Revisit when* a run starts on a schedule.
- **D12: A wait without news comes back after 7 days.** The user decided this. Only counting it is simpler, but a person could wait for weeks without the user seeing it. Showing it in every run repeats the same line each day.
- **D13: The due date the user gives is a field of the entry.** An open change, [luminary#35](https://github.com/josephjang/luminary/pull/35), writes it into the answer cell of the ledger and carries it from run to run. This proposal replaces that change.
- **D14: Closed entries stay in the note.** Deleting them would keep the note shorter. Older material, or a report that repeats a line with an old date, would then bring the same work back as new. A closed entry is recognized, like a declined one, and only news brings it back.

## Comparison with the vision note

This change is in the stages Clarify and Reflect of `docs/2027-01-01-work-automation-vision.md`. In that note, Reflect sends snoozed work back to Clarify. Today only new material does that. With this change, a due date or a review does it too.

The note gives a task candidate three answers: `accept`, `snooze` and `decline`. They keep their meaning here. This change adds `close`, for work on which nothing is left to decide, and `keep`, which changes nothing. Neither decides whether to take work on. `close` is needed because accepted work has no completion condition before the task is designed (D6), and because a run may not close work that only seems finished (R6).

- Principle 2 (found work is not accepted work): undecided and accepted work are in separate sections, and only the user accepts work.
- Principle 3 (no role is assumed to belong to a person): the run closes undecided work. The user accepts and declines, because there is no record yet that the agent's judgment matches the user's. The user closes accepted work, because its completion condition is not designed yet (D6).
- Principle 5 (the same question is not asked twice): unchanged work is not asked about again, and an answer has no time limit.
- Principle 8 (free inside, careful at the boundary): a close stays inside the note and can be taken back, so it needs no permission.
- Principle 9 (connect the origins, do not replace them): the list adds the answer, the user's due date and the dates on which the work was seen. It departs from the principle in one point: `latest` repeats in one or two sentences what the material said. Without them, a run cannot tell news from repetition. They have a date and are not kept up to date as a status.

## Risks

- **The list only grows.** In the two real runs, 4 task candidates were new on the second day and 1 was resolved. If the user decided nothing, the list would grow by about 3 each working day. Another list of the user's open actions grew from 78 to 124 in one month. The count and the oldest date in every answer keep this visible. The question about old work (R14) and a review shorten the list.
- **A wrong close can be missed.** The user has to read one line to notice it. R6 therefore closes only what the material states, and the entry stays in the note.
- **Finished work can stay undecided.** A run does not open links, so it learns that work is finished only from the material.
- **Two devices change the note at the same time.** Obsidian Sync merges such changes into one file by default and can double text. One field on each line and small edits make this less likely. One user seldom runs the skill on two devices at once.
- **The user's hand edits can break the form.** The run reads what it can, leaves the rest as it is, and names what it could not read.
- **The run reads more.** The note also keeps declined and closed entries, which are shorter. In the two real runs, an entry with one link takes about 250 characters, so 100 entries with more links take about 30,000. The material of one such run has 7,000 to 9,000. When this gets too long, a later change can move old declined and closed entries out of the note.

## Moving to the list

The state in the existing run records is moved once, by an agent, when this change is adopted. The newest row of each piece of work becomes an entry, with the links of its basis and with what the user said. The user checks the result. This comes before the first run with the new procedure, because a run with an empty list asks about everything again. The procedure has no rule for this step, because it happens once for each user.

The user decided when this happens. When the trial in "Verification" passes, the change is adopted before 2027-01-04. Otherwise the run of that day uses the present procedure. The user sees the results of the trial before the merge.

These steps follow the merge, in the user's notes and on GitHub:

- Move the state, as described above.
- Change the adopted principle that the ledger of the run record is the state. The user decided the new scope: state that ends with one run is in the ledger of the run record, and state that changes over many runs is in one note of the user.
- Write the adoption into `<area>/decisions.md`, with its expected effect and observation date.
- Remove `Look back` from the user's policy note.
- Close [luminary#35](https://github.com/josephjang/luminary/pull/35), which this change replaces (D13).

## Verification

Seven trials ran before the merge, each in a fresh session of an agent that saw only the procedure and a copy of the notes. None wrote to the real notes.

- **Two consecutive real reports, with the answer the user gave.** The second run gave 4 new lines, 7 changed lines, 1 closed line and 3 unchanged, as D3 expected. It counted the two pieces of work that the second report does not mention, and it showed the user's due date. It matched the work whose tracker issue changed to its entry by a link.
- **An invented report and an invented list.** The list held a declined entry with and one without news, a new request in an accepted matter, a due date of a second open point that arrived without a mention, an entry written by hand, two entries for the same work, a wait of 7 days and old work. The report finished one piece of work, handed one over, showed a closed one as open, and repeated an old line about another closed one. All of them came out as the requirements say, and the counts added up.
- **An answer in another session.** An answer by title was applied. An answer by number was confirmed first. An entry whose two parts got different answers became two entries.
- **An interruption after the save.** The next run showed all 12 entries that the first one had saved, 11 in full and 1 as closed.
- **An older real report after newer ones.** No status and no date changed. Links, earlier dates and three open points were added.

The trials read twelve sentences of the procedure in two ways. They are corrected, and only some of the corrections were in place for the last trial. The repository's 135 tests pass. The skill has no script, so they do not cover this change.

Not tried: answers through a question tool, a run that nobody attends followed by an answer, a pair of entries of which one is undecided, news about work that the user closed, a review, and two sessions that write at the same time.

The procedure did not become shorter, as this proposal first expected. It grew from about 5,100 to about 6,400 words. The search of earlier runs is gone, but the form of the list, the groups of lines, the answers and the review are new.
