# Change Proposal: Keep what a task learns in hubs, and read them back

## Summary

A task often learns something about the user's own world: a subscription renewed, an order placed, a contract changed. Today that knowledge stays in its source, and the next task cannot find it. This change adds one structure with a write side and a read side. A **hub** is a note about one subject, marked by two frontmatter keys: a one-line description and the names the subject goes by. When a task ends, each fact it learned is appended to the timeline of its subject's hub. When a task starts, the agent lists every hub with one search, reads the ones the request touches, and only then searches the rest of the notes. The names are the single key for both sides, so what was filed under a name is found under it. The `email` skill is the first source of facts and the first skill to look hubs up while it works.

## Problem

Luminary is meant to accumulate the user's whole context in the user's notes and to do each task better for it. The author's run records show the context being lost on the way in and missed on the way out.

**Lost on the way in.** The `email` skill reads every new thread in the inbox and keeps nothing of what it reads.

- A run met a monthly payment to a service the notes did not mention. It could not tell a known subscription from an unknown one, and had to ask. The receipts that would have answered had been archived by earlier runs.
- A run met a sign-up confirmation from a brand the notes did not mention, and could not tell whether the user had signed up.
- Three runs on one day (two recommendations and a question about a car) recorded that the notes held no basic facts about the things and people involved. One recommendation was followed by an order whose confirmation reached the inbox two days later, and was archived.
- The author corrected the frame: the skill should not only act on mail but extract what the mail tells, and have it organized through Luminary's own pipeline.

**Missed on the way out.** Recall is one prose rule: search the notes for what is already known. It works only when the agent guesses what exists and under which word.

- The first run designed a system without looking for the project notes the user already had on it.
- The author adopted a profile note for one subject, to be read before questions on that subject. Nothing but the agent's guess connects a later request to that note.
- A merchant appears on a receipt under its legal name, in a newsletter under its brand, and in the user's words under a nickname. A search for one finds none of the others.

Collecting facts without fixing recall would only move the loss: the facts would sit in notes no task reads. The author asked for both, in a structure that is minimal and general.

## Goals

- A fact a task learned is in the user's notes, under its subject, with its date and its source.
- A task starts knowing which subjects the notes cover, without guessing search words.
- One key serves both sides: the names a subject goes by.
- An existing note can become a hub without being moved or restructured.
- The user decides which subjects are kept and where; the agent asks once per subject.
- The records show whether a miss was a fact never collected or a fact collected and not found.

## Non-Goals

- **An index, a database or a program.** The list of hubs is the result of a search, made when it is needed. Nothing is stored that can go stale.
- **Kinds, schemas and levels.** A hub has no kind, no required sections but one, and no sensitivity level. Each is added when a record shows the need.
- **Maintained summaries.** The text above the timeline is the user's. The agent proposes changes to it and writes them only on an answer.
- **Time-triggered surfacing.** Nothing reminds the user when a date arrives. Dates are written so that a search by date finds them (R2), which is as far as this change goes.
- **Backfill.** Mail and tasks handled before this change are not read again.
- **General knowledge.** What a newsletter or an article says is not a fact about the user's world.
- **Sources other than `email`.** Any task may file a fact; only `email` is changed to extract them.

## Requirements

- **R1: Hub.** A hub is a note, anywhere under the notes root, whose frontmatter has both keys, each on one line:
  - `hub`: one sentence saying what the subject is and what the note holds;
  - `aliases`: a list of every name the subject is found under (other spellings, a brand and its legal name, a sender's name).
  
  Its body has a `## Timeline` heading; lines under it are written only by the agent and only by appending. Everything else in the note is the user's. `templates/hub.md` shows the shape. An existing note becomes a hub when the two keys and the heading are added to it.
- **R2: Fact.** A fact is one statement about the user's world, learned in a task, in the agent's own words. It names its subject and is written as one timeline line: `- <date> <statement> (<run record>, <source id>)`.
  - The date is when it became true or was observed. Every date inside the statement is an ISO date.
  - The statement may carry names, dates and amounts from the source. It never quotes a passage.
  - A detail is kept when a later task would plausibly use it: who, what, when, how much, until when. A detail that grants access or identifies an instrument is never written: passwords, codes, full account and card numbers, approval and transaction numbers. When neither rule decides, the fact is asked about with the detail named.
- **R3: Hub list.** The hub list is the result of one search over the notes' frontmatter for the `hub` key: each hub's path, its `hub` line and its `aliases` line. `AGENTS.md` gives it in words any runtime can follow.
- **R4: Recall.** `AGENTS.md` "Every session" replaces "search the notes for what is already known" with three steps, done before acting on a request:
  1. make the hub list;
  2. read the hubs the request touches, by name, alias or description; a long timeline is read from its end;
  3. search the notes for what the hubs do not cover.
  
  A skill does the same when its procedure says to look a subject up. The run record's Recall names the hubs read, and lists under "did not find" each subject of the request that had no hub.
- **R5: Filing.** `skills/record/SKILL.md` gains a step, before the run record is written. `templates/run.md` gains a `Facts` section between Result and Corrections that lists each fact with its hub and its outcome: `filed`, `pending`, `not recorded`, or `skipped` with the reason. "none" is a value. The step also takes up the facts that earlier records left `pending`, found by one search. For each fact:
  1. Make the hub list now, and match the fact's subject against names and aliases.
  2. One hub matches: re-read it and append the line. A line with the same source id and the same statement is not appended again.
  3. No hub matches, or several do: ask, grouping the facts of one subject. The answers offered are an existing hub the agent proposes (the subject's name is then added to its aliases), a new hub at a path the agent proposes, `not recorded`, and `later`, which leaves the fact `pending`. A new hub and a new alias are written only on the answer. A fact that its task marked ask-first is asked about even when a hub matches.
  4. `not recorded` is remembered: the subject goes to the policy's Not recorded list and is not asked about again.
  5. Without a question tool the fact is `pending`, and the next task that has one asks.
  6. A hub under a `read_only` path is never written; the fact is `skipped`.
- **R6: Policy.** `templates/record-policy.md` starts `<area>/policies/record.md`, with three sections: Not recorded (subjects), Never written (the user's additions to the details of R2), and New hubs (where a new hub is proposed by default; empty means the agent proposes by the notes' own layout).
- **R7: Email.** `skills/email/SKILL.md` changes in four places.
  - Sort, lookup: before judging a thread, the hubs matching its sender and its subject matter are looked up (R4), and what they say is used. A recurring charge that a hub already records is what it appears to be; one that a hub should record and does not is a reason to judge `know`. While no hub covers that kind of thing, its absence means nothing, so the first runs do not ask about everything.
  - Sort, extraction: the facts of each thread whose class is `act`, `know` or `file` are extracted. A `drop` thread yields none. A thread whose row's "into notes" is `none` yields facts only as questions, never filed without an answer.
  - Fetch: the text of a thread is also read when its subject and snippet do not give its facts.
  - Record and report: the facts go to the Facts section and are filed by the record skill. The "into notes" column keeps governing the ledger only. The report ends with each fact filed and its hub, and the number pending. The questions about facts are bounded by the policy's questions per call.
- **R8: Misses.** `templates/run.md` Corrections: a correction marked "recall miss" says where the information was: in a hub, or elsewhere in the notes. A correction that is not a recall miss supplied something the notes did not hold.
- **R9: AGENTS.md.** Besides R4: "After every task" says the facts a task learned are filed by the record skill; "Skills" says `record` has a policy note; a short "Hubs" section gives R1.
- **Metric:** facts filed per run, and hubs created, from the Facts sections.
- **Metric:** questions about where a fact goes, per run. Expected to fall as hubs and aliases grow.
- **Metric:** runs whose Recall read a hub. This is the effect the change is for.
- **Metric:** recall misses by place (R8). "In a hub" means the read side failed; "elsewhere" means a hub is missing; a correction that is no recall miss means the write side has a gap.
- **Metric:** corrections of filed facts: wrong, unwanted, or too detailed.
- **Observation:** two weeks after adoption, or after ten runs with a Facts section, whichever comes first, the author's decision record gets the observed effect.

## Decisions

- **D1: One structure, two keys.** The same names route a fact to its hub and a request to it. A routing table by kind of fact was the first draft; it was dropped because it was a second key that recall could not use.
  - *Revisit when* facts of one kind keep being asked about although they should go to one place.
- **D2: The hub list is a search, not a file.** A maintained index note was rejected: several sessions write the notes at once, and an index is one more shared file to go stale or collide. Reading every hub's two lines costs little at tens of hubs.
  - *Revisit when* the list is too long to read at the start of a task, or its cost is recorded as a friction. Then the list is filtered or indexed.
- **D3: List, then match; do not search by guessed words.** The recorded misses are of the kind "did not know it existed". Seeing every subject's names removes the guess.
  - *Revisit when* recall misses "in a hub" are recorded twice.
- **D4: Its own keys, not a note type.** The first design marked a hub with a `type` value. The author's notes already use that key for other purposes, so an existing note could not have become a hub. `aliases` is a key that common note tools already read.
- **D5: A step of `record` and a rule of every session, not new skills.** Every task already ends in `record` and begins with recall. An `email`-only design was rejected by the author.
  - *Revisit when* filing or recall becomes a recorded friction of its own.
- **D6: Need, not sensitivity, decides what is written.** The author decided this on 2026-11-23. Who may read what is written is a separate question and is not answered here.
  - *Revisit when* a correction says a filed detail was too much, or that a hub was shown where it should not have been.
- **D7: Append-only timeline; the rest is the user's.** An append cannot lose another session's line, and the history is useful by itself (renewals, price changes).
  - *Revisit when* a task misreads the current state from a timeline, or a timeline is too long to read from its end. That is the need for a maintained state section.
- **D8: Extraction follows the class.** A `drop` thread has no value by definition. A subject answered `not recorded` is silent from then on.

## Risks

- **Noise in the user's notes.** The first fact of every subject is asked about, and `not recorded` is remembered. Observed by the corrections metric.
- **Many questions in the first runs.** Bounded by the email policy's questions per call; the rest are `pending`. One hub can take a whole group (all subscriptions) through its aliases.
- **A wrong alias misroutes facts.** An alias is added only on the user's answer, and each line carries its source, so a misfiled line can be found and moved.
- **A wrong fact is worse than none.** A fact is one statement with its source; a correction becomes a feedback note.
- **Recall reads more at the start of every task.** Two lines per hub. D2 names when that stops being cheap.
- **Access-granting details reach the notes.** R2 forbids them; the user's list extends it.

## References

- Change proposal format: <https://github.com/josephjang/change-proposal>
- `docs/changes/2026-11-17-minimal-start.md`: the recall rule this change replaces.
- `docs/changes/2026-11-17-email-skill.md`: the first skill and its ledger.
- `docs/changes/2026-11-19-email-content-judgment.md`: judging by content, and the record value that decides `file`.
- `docs/changes/2026-11-23-record-skill.md`: the record skill this change extends.
