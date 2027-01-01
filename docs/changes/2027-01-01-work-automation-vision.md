# Change Proposal: Keep a vision note for work automation in the repository

## Summary

The repository gets its first vision note, `docs/2027-01-01-work-automation-vision.md`. It states what Luminary aims for when it automates the user's work, the process that the work goes through, the concepts of that process, and nine design principles. It names no user and no feature to build. This changes a decision of `docs/changes/2026-11-17-minimal-start.md` (D2), which kept vision notes out of the repository. `AGENTS.md` says to compare a proposal that automates the user's work with the latest note.

## Problem

`work-intake` is the first skill that handles the user's work as a whole, and not one service such as mail or a bookmark list. More steps follow it: a form for a task, a way to start and resume work, and a way to collect questions. Three things are missing for them.

- **Each proposal would define the process again.** The proposal of `work-intake` leaves the task, the start of work and the tracking to later proposals. Nothing says how these parts fit together.
- **The words would drift.** The terms of `work-intake` are settled in its own procedure. A later step needs the same words, and also words for the holder of a task, a question and the boundary to other people.
- **A design can take a person's role for granted.** Without a shared principle, a design gives each decision to the user because the user makes it today.

The decision of 2026-11-17 does not cover this case. It rejected a note about one user's goals and one user's earlier system, which a second user would have to delete. It foresaw a direction about Luminary itself, and said that this would be a change proposal and not a vision note.

## Goals

- A later proposal on work automation can name the stage, the concept and the principle it is about, and does not define them again.
- A second user can keep the note as it is.
- A reader can tell what comes from an established method and what this repository adds.

## Non-Goals

- **Features, components and their order.** Each comes from a recorded need, with its own proposal.
- **Forms, places and state values**, such as those of a task.
- **A change to `work-intake`.** Its procedure, terms and ledger stay as they are.
- **The direction of a particular user.** It stays in that user's notes.

## Requirements

- R1: `docs/2027-01-01-work-automation-vision.md` has the vision, the problem and the premise, the process, the concepts, the principles and the open questions. It names no person, organization, notes path or personal rule.
- R2: The note names the source of each stage of the process, and gives a reason for each difference from the sources.
- R3: The note says that it is not a decision to build anything, and that a later note with its own date replaces it.
- R4: `AGENTS.md` keeps a user's direction document out of the repository, and says to compare a proposal that automates the user's work with the latest vision note. `README.md` lists the note.
- **Observation:** after two designs or proposals on work automation, or on 2027-02-28, whichever comes first, the author's decision record gets the observed effect. Expected: each of them names the stage it is about, and none defines a stage of its own.

## Decisions

- **D1: A vision note, not only a change proposal.** This replaces the last sentence of D2 in `docs/changes/2026-11-17-minimal-start.md`. A change proposal describes one change and is finished when the change is merged. The process, the concepts and the principles serve many changes, so they need a place that later proposals can cite. The rest of D2 stays: a user's direction document, decisions and principles live in the user's notes.
  - *Revisit when* a second user has to change or delete the note before they can use the repository.
- **D2: The process comes from established methods.** GTD gives the frame, Intake Work gives the way to take work in, and the Kanban Guide gives the way to bring accepted work to its end. Using these methods only as a comparison, beside stages of our own, was rejected: a reader would have to learn new stages for a known process.
- **D3: Check is a stage of its own.** None of the three sources has it as a stage. When a person and an agent share work, somebody has to decide whether to take the other side's result. Making it a part of Engage was rejected, because the one who does the work would then also be the one who takes the result.
- **D4: The note's `answer` is wider than that of `work-intake`.** In the note, an answer also decides a question that comes up during the work. In `work-intake` it decides only a task candidate. The three values for a task candidate are the same, so the skill does not change.
- **D5: English only.** D3 of `docs/changes/2026-11-17-minimal-start.md` stays. An edition in another language belongs in the notes of the user who wants it.

## Risks

- **The note is read as a plan.** Its status says that it is not a decision to build, and the rule of a recorded need stays in `AGENTS.md`.
- **The principles were written before the process has run.** Most of them have not been tested on real work. The note is dated, and a later one replaces it when a record shows that a principle is wrong.
- **The sources change.** The note restates what it takes from them and links to them, so it stays readable when a link breaks.

## Verification

- The note and this proposal hold no person, organization, notes path or personal rule of the author.
- The sources were read on 2027-01-01: the five steps of GTD, the Intake Work page of PMI (January 2023) and the Kanban Guide (v2025.5).
- The figure was rendered with the Mermaid CLI and looked at.
- The change adds no code, and the repository's tests pass.
- Not verified: whether a later proposal can use the note without defining more terms.

## References

- Change proposal format: <https://github.com/josephjang/change-proposal>
- `docs/changes/2026-11-17-minimal-start.md`: the decision that this proposal changes.
- `docs/changes/2026-12-31-work-intake-skill.md`: the first skill that the process covers.
- GTD: <https://gettingthingsdone.com/five-steps/>
- PMI, Intake Work: <https://www.pmi.org/disciplined-agile/ongoing-goals/intake-work>
- Kanban Guide: <https://kanbanguides.org/english/>
