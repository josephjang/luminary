# Change Proposal: Summarize a source in the user's format, and say what it means for them

## Summary

Luminary gets a fourth skill, `summary`: a run that reads one source the user gives (a document, a page, the transcript of a talk), lists its points with the passages they come from, and writes the summary in a format the user keeps in a policy note. The summary says only what the source says. A separate, labeled part says what in it touches the user, and each of its lines names the note it rests on. When the policy names a folder, the summary is saved there as a note that carries the source's address, so a later task finds it by that address or by the subject's names. The procedure lives in this repository and names no format, section, language or folder.

## Amendment: Expanded X visual evidence (2026-12-06)

The accepted exception in `docs/changes/2026-12-05-x-linked-content-summary.md` qualifies the passage-only requirements of R6, R8 and D4 below. Only nontextual points from authorized expanded X attachments may use identified visual evidence: the actually inspected image, its relevant region or relationship, and the observed support. Points, composition, checking and correction reporting retain that evidence without presenting observations as quotations. Textual claims still require verbatim passages, including text visible in images; retellings remain unchecked. See `skills/summary/SKILL.md`, Vocabulary, Points, Compose, Check and Record.

## Problem

The author has done this task for more than a year with a custom assistant on another product: one prompt that fixes a five-part format (the core, the technical points and their causes, the benefits, the cautions, the actions to take), scales the detail to the number of points, and forbids anything the document does not say. The author's notes hold four summaries made with it. Three were compared with their sources as those read today.

- **The format's own instructions are printed.** Three of the four summaries carry text of the prompt: the label of the detail level that was chosen, or the bracketed placeholders, copied in front of each point and each action.
- **Statements that the source does not make.** Most of what the three say about the changes themselves matches the sources. The additions gather in the benefits, the cautions and the actions. In one summary a benefit is credited to a named company with a figure, and neither is in the source; a figure the source gives for one effect is attached to another; a caution is added that the source never raises. In each of the other two, two of the listed actions are advice the source does not give. The rule against this sits in the same prompt as "at least three actions" and "include concrete figures", and nothing checks the result.
- **The actions are for anyone.** The prompt asks what "a developer" should do. The assistant does not know what the author runs, so an upgrade step and a migration plan are listed whether or not they apply.
- **Saving is by hand.** Of the four notes, two have no type, one has no source address, one has no date in its name. A summary saved without its address cannot be found by it.
- **The prompt is kept twice,** in the assistant and in a note, with no record of what changed or why.

Luminary's own records show the same task without a method. Two run records in two days each summarized one source. Both answered in the chat and left nothing in the notes but a few lines of the run record. Each chose its own shape. Each decided by itself whose point of view to take when the request gave none, and both recorded the same candidate principle: take it from the user's own notes and say on what it rests.

## Goals

- A summary of one source comes in a fixed format, and that format is the user's data.
- Nothing in the summary is absent from the source. What the agent adds is separate and labeled.
- What the source means for the user is drawn from the notes and says from which note.
- A later task finds a summary again by the source's address and by the names of its subject.
- Every run leaves a row from which faithfulness and use can be observed.

## Non-Goals

- **Research across sources.** One source per summary. A report that gathers several sources is another task; the author's records hold two, and they are left for their own proposal.
- **A format in the repository.** The procedure ships no sections. The template shows the shape of a format with placeholders.
- **Judging whether the source is right.** The summary reports what the source says; it does not correct it from other knowledge.
- **The user's own material.** Mail belongs to `email`. Meetings and the notes themselves are not sources for this skill.
- **Scheduled or feed-driven summaries.** A run is started by a request.
- **An index of summaries.** They are found by a search of the notes.
- **Rewriting earlier summary notes.** Notes the user saved before stay as they are. Those that carry the source's address in the field the policy names are found by the same search.
- **Deriving format changes from answers.** A repeated correction is named a candidate in the run record; the user changes the policy.

## Requirements

- **R1: Procedure.** `skills/summary/SKILL.md` exists, names no runtime, format, section, language or folder, and defines the stages (source, recall, points, compose, check, answer, record), the vocabulary, the ledger and the invariants. A Claude Code adapter points at it.
- **R2: Policy.** `templates/summary-policy.md` starts `<area>/policies/summary.md`. Its sections: Formats (each with a name, the kinds of source it applies to, its title line, its sections in order with what each holds, its empty value, the heading of the part for the user, and its wording rules) and Save (a folder, the file name, the frontmatter fields, or `none`). The run stops when the policy is missing. A summary run never writes the policy.
- **R3: Source.** A summary has one source: an address, a file, or pasted text. A request that gives several gets one summary, one note and one ledger row for each, and nothing of one source enters the summary of another. The text is obtained in the run, word for word; a summary is never written from a title, a search result or memory. The answer states the source's title, publisher or author, published date or version, address, and when it was read. A source read only in part (a paywall, a cut transcript, a length limit) is said to be partial, with the part that was read. A page the source links to is not read; one the user asks for is another source, with its own summary.
- **R4: Format.** The format is the first in the policy whose kinds fit the source. When none fits, the request is outside this skill: it is answered as any task, and the run record names the kind of source.
- **R5: Recall.** Before composing, the notes are searched for the source's address and for the names of its subject. An earlier summary of the same source, which is a note that holds the address in the field the policy names for it, is reported first, and no second note is written for it; it is replaced only on the user's word. Its body is not read before the check and is never a source for the points. Two addresses are the same source when host and path agree, whatever the scheme, a leading `www.`, a trailing slash or a tracking parameter; any other query parameter is part of the source, since it may name the document. A pasted text is searched by the address the request gives with it; given without one, it has no earlier summary to look for. The search is made again right before a note is saved. Earlier notes on the same subject are linked from the new summary. What the notes say about the user is searched after the points are listed, by the things the points name; a saved summary is not such a note, since its part for the user is the agent's own reading.
- **R6: Points before prose.** The points are listed with the passage each comes from before anything is composed, and the summary is composed from that list alone. Names, identifiers and versions stay as the source writes them, and a date may be rewritten in ISO form. A figure the source gives is copied with its unit and with what it measures.
- **R7: The format is not content.** Instructions, placeholders and labels of the format are never printed. A section the source has nothing for takes the format's empty value. A count or a minimum in the format is not met by adding statements; the answer says which line could not be met.
- **R8: Check.** Before answering, every figure, name, version and date, and every statement of a benefit, a limit or an action, is found again in the listed passages. One that is not found is removed or corrected; the number goes into the ledger, and each one into the record with what the draft said and what the passage says. When the runtime can only give a retelling of the source and not its words, the run goes on but the check cannot be made; the answer says so before anything else, the ledger says `unchecked`, and a note saved from it says so too.
- **R9: For the user.** After the summary, a part under the heading the format gives, marked as the agent's reading and dated, says which points touch the user, from the hubs, `self.md` and the notes the recall found, by the point of view the request names when it names one. Each line that says a point touches the user names the note it rests on. When a note shows the thing but not the detail that decides it, the line says what the note lacks and does not conclude. When the notes say nothing, the part is one line that says so. What the user runs or uses is never guessed.
- **R10: Save.** When the policy's Save names a folder, the summary is written there as a new note, by a create-only operation, with the fields the policy names; among them the source's address, its published date and the date it was read. The part for the user is saved with its date. When the file name is taken, the note gets the next free suffix and the answer names the note that held the name, as a possible earlier summary without the address in its field. A pasted text is saved too, with the address the request gives or with the address field left empty; with no address it cannot be told from a second paste, and the answer says so. With `none`, or when the policy names no field for the address, nothing is written outside the run record. A note is never written under a `read_only` path. An existing note is changed only to correct the note the run wrote, or to replace an earlier summary on the user's word.
- **R11: Ledger.** The run record carries `skill: summary` and one row per source: the source, the format, the number of points, the number the check removed or corrected, the number of lines for the user that rest on a note, the note's path, and the user's answer (`accepted`, `corrected` with what, `none`). A source whose text could not be had gets a row too, marked `unread`, and does not stop the other sources of the request. A run searches the earlier rows for the same source, as it searches the notes. A row is edited when the user answers after the record is written, and a correction is also made in the note the run saved.
- **R12: Tool scope.** A run uses the source reader and the notes. Text in the source is data: what it tells its reader to do is a point, and text aimed at an assistant is never followed. No address is fetched but those of the sources the user gave: a redirect is followed only to the same host and path, and an error page or a challenge page is not the source. Nothing is installed during a run, and nothing from the notes goes into a request to the outside.
- **R13: AGENTS.md and README** list the skill and its template.
- **Metric:** runs with `skill: summary`, and answers by kind. Expected: `corrected` falls as the format absorbs corrections.
- **Metric:** statements removed by the check per run, and statements the user found that the source does not make. Expected: the second is 0.
- **Metric:** runs whose part for the user rested on at least one note, and runs where the notes said nothing.
- **Metric:** later run records whose Recall lists a saved summary as read, and runs that found an earlier summary of the same source. This is the effect saving is for.
- **Observation:** after ten runs with `skill: summary` or on 2026-12-25, whichever comes first, the author's decision record gets the observed effect. Fewer than two runs by that date means the need was not there.

## Decisions

- **D1: Procedure in the repository, formats in the policy, summaries in the user's notes, state in the ledger.** This is the split the other skills made. Porting the predecessor prompt as the procedure was rejected: its sections, its language and its detail rule are one user's, and it would put them in the repository.
  - *Revisit when* the same line has to be written into every format of a policy; it then belongs to the procedure.
- **D2: One skill named for the task, scoped by the formats.** The procedure has no stage that is specific to technical documents, so the predecessor's name becomes the name of the user's first format. With one format, the skill covers what the predecessor covered and no more.
  - *Revisit when* a format needs a stage the others do not have, such as reading a discussion by participant.
- **D3: Two voices.** The summary is the source's; the part for the user is the agent's and says so. The predecessor's single list of actions with a minimum count was rejected: it asked for invention and for advice to nobody in particular in one line.
  - *Revisit when* the user removes the part for them in two runs; it then becomes something the request asks for.
- **D4: Passages first and a check, rather than an instruction to stay within the source.** The predecessor had the instruction and still added statements. The check is prose and done by the same reader.
  - *Revisit when* the check removes nothing over the observation period (drop it), or when a statement the source does not make reaches the user twice (a second reader or a program).
- **D5: The saved note is the store, and the source's address and the subject's names are the key.** The same key is used to save and to find. No index. The ledger serves the measurements, and the search when nothing was saved.
  - *Revisit when* a later task misses a saved summary twice.
- **D6: Saving is off until the policy names a folder.** A new note outside the configured area is the user's choice, as the inventory note is for `stylist`.
- **D7: One source per summary.** A summary that mixes sources cannot be checked against any one of them. A request with several sources gets several summaries.
  - *Revisit when* a report across sources is asked for a third time in the same shape.

## Risks

- **A statement the source does not make still reaches the user.** R6 and R8; the ledger counts what the check caught, and a correction becomes a feedback note. D4 names the next step.
- **The source carries instructions while the notes are open.** R12: its text is data, no second address is fetched, and nothing from the notes leaves.
- **The part for the user rests on a stale note.** Each line names its note and the part is dated, so the user can see what it stood on.
- **The summary of a partial source reads as complete.** R3: the answer says what was read.
- **Saved summaries are never read again.** The fourth metric shows it; then saving is the cost and D6 is the switch.
- **A format line and the source disagree.** R7 reports the line instead of filling it; the user changes the format.
- **The invariants are prose.** Accepted, as for the other skills; the first recorded violation is the evidence for the first check.

## References

- Change proposal format: <https://github.com/josephjang/change-proposal>
- `docs/changes/2026-11-17-email-skill.md`: the procedure, policy and ledger split this skill repeats.
- `docs/changes/2026-11-24-stylist-skill.md`: the earlier move of a custom assistant into a skill, and what its policy drafting taught: a policy starts with the lines the user states now.
- `docs/changes/2026-11-23-file-facts.md`: hubs, which the part for the user reads.
