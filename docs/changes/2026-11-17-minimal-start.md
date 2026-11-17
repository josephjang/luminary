# Change Proposal: Start with documents and templates only

## Problem

A personal agent that learns from its user usually learns like this: the user notices a mistake, the agent writes a rule in its instruction file, and the file grows. The author ran such a system for seven months. Its log shows where that stops working: the same corrections come back because a rule in prose is enforced by attention; the resident memory needs a new size-control device every few weeks and never stabilizes; the set of tasks the agent can do equals the set of procedures someone wrote by hand; and the only detector of mistakes is the user.

The usual response, a richer memory structure, changes where the rules are stored, not how they are enforced or who closes the loop. This repository starts from the other end: record first, add mechanisms only from recorded need, and let the rules that can be checked become checks.

An earlier draft of this repository was a specification: a memory model, a six-step method, ten checks, an autonomy ledger, a five-phase migration. It also carried the author's own direction document, decisions, name, paths and language. That is the wrong starting point twice over: a specification written before any run has nothing to be derived from, and a repository that knows one user cannot be used by another.

## Goals

- An agent runtime that opens this repository knows, from one file, what to read every session, what it must never write, and what to write after every task.
- Every task and every correction is recorded in the same format from the first day, so that mechanisms and principles have something to be derived from.
- The repository is the same for every user. Everything about a particular user, including the direction they are steering toward, lives in that user's notes.

## Non-Goals

- Code, checks, hooks or tools. The first one comes from the first recorded need.
- A memory architecture, a task method, or a migration plan. Those are candidates a user may keep in their notes; none is adopted here.
- Support for a particular notes application. The notes are a folder of markdown files; Obsidian is one way to keep such a folder.

## Requirements

- R1: `AGENTS.md` exists and `CLAUDE.md` imports it, so Claude Code and Codex read the same instructions.
- R2: `templates/run.md` has five sections: request, recall, result, corrections, learned. `templates/feedback.md` has the rule in one sentence, its origin, and a place for later violations.
- R3: `luminary.example.toml` names every configuration field, and `luminary.local.toml` is git-ignored.
- R4: No file in the repository names a user, a machine, a notes path, or a language other than English for the repository itself.
- R5: `AGENTS.md` states the adoption rule (need recorded first, then expected effect and observation date) and the principle rule (a choice recorded twice becomes a candidate, written with what would refute it).

## Decisions

- **D1: One `AGENTS.md`, imported by `CLAUDE.md`.** A file per runtime was rejected: two files drift. When Claude Code reads `AGENTS.md` directly, `CLAUDE.md` can go.
- **D2: The user's direction document, decisions and principles live in the user's notes, not here.** Keeping a dated vision note in the repository, as the author's other projects do, was rejected: that note is about one user's goals and one user's predecessor system, and a second user would have to delete it before writing their own. The area under the user's notes holds `self.md`, `principles.md`, `decisions.md`, `runs/` and `feedback/`; the repository only says that it does. Revisit when a second repository-level direction, one about Luminary itself rather than about a user, is needed; it would be a change proposal, not a vision note.
- **D3: English, for everything in the repository.** Writing in the author's language with an English edition was rejected: a scaffold meant to be used by others is written in the language most of them read, and the user's own notes are written in whatever language the configuration says.
- **D4: No code in the first version.** A small script to help write run records was rejected: a tool built before any friction is recorded has no requirement, and the first friction recorded is that requirement. Revisit when the same friction appears twice within the first few runs.
- **D5: The repository is ready to be public but is published by its author, not by this change.** Making it public was left out of scope: visibility is the author's decision, and nothing in the change depends on it.

## Risks

- Risk: with no code, every rule is prose, and an agent may skip the run record. Accepted; a skipped record is itself the first evidence for a mechanism that checks for one, and the user who notices writes the feedback note.
- Risk: the practice has not been used by anyone but the author. Accepted; the first external setup is the test of whether `AGENTS.md` and the templates are enough on their own.
- Risk: a user's `read_only` rule is prose, and an agent can break it. Accepted; the first recorded break is the evidence for the first hook.
