# Luminary

A scaffold and a practice for a personal agent whose context accumulates in your own notes and whose capabilities grow only from recorded need.

The name is the flight software of the Apollo Lunar Module: a program, not a role, that kept landing under overload by doing the important things first.

## The practice in five lines

1. Everything the agent knows about you lives in your notes. The repository is the same for everyone.
2. Only `self.md` and `principles.md` are read in full every session, so both stay small. What a task learns about your world is appended under `## Timeline` in your own project and area notes under `context` (or under `reference` when configured for one-off research pointers); the next task lists those paths, reads the ones it touches, and searches for the rest. Periodically, `context-prune` consolidates long timelines into user-approved summaries, splits mixed topics, and archives older entries into separate archive files.
3. Every task leaves a run record and every correction leaves a feedback note, in a fixed format, from day one.
4. A mechanism is added only after a run record or a feedback note shows the need, with an expected effect and a date to observe it.
5. A principle is adopted only after the same choice repeats, written with the observation that would refute it. You decide; the agent proposes. On demand, `retro` scans overdue decision observations, open prose feedback, and recorded candidates so you can close decisions and resume deferred deliberations cleanly.

## Status

Started 2026-11-17. An `AGENTS.md`, templates, a configuration example, and the skills listed under Layout, whose procedures are prose. The weather and public X readers came from recorded needs. See `docs/changes/` for what has been decided and why.

## Setup

1. Clone the repository and copy `luminary.example.toml` to `luminary.local.toml`. Point `notes` at your markdown notes (an Obsidian vault or any folder), `area` at the folder inside it that Luminary may write, and `context` at the folders holding your active projects and ongoing areas (with `context_exclude` for any folders inside them to skip, such as daily notes).
2. Create `<area>/self.md`: who you are, how you want to be worked with, what matters now. Keep it under 2 KB.
3. Open the repository in an agent runtime that reads `AGENTS.md`. Claude Code reads it through `CLAUDE.md`; Codex and the Antigravity CLI read it directly. Ask for something.
4. To use a skill that has a policy, create its policy note under `<area>/policies/` from its template, `templates/<skill>-policy.md`.
5. After the task, read the run record under `<area>/runs/`. Correct what is wrong; each correction becomes a feedback note.

## Layout

| Path | What |
|---|---|
| `AGENTS.md` | What the agent does every session and after every task; the adoption and principle rules |
| `CLAUDE.md` | Imports `AGENTS.md` for Claude Code |
| `templates/run.md` | The run record, one per task |
| `templates/feedback.md` | The feedback note, one per correction |
| `templates/record-policy.md` | The record policy: subjects not recorded and details never written |
| `skills/record/SKILL.md` | The record skill: how every run record and feedback note is written and checked, and how facts are filed into context notes |
| `skills/email/SKILL.md` | The email skill: its procedure, the same for every user; its policy template is `templates/email-policy.md` |
| `skills/stylist/SKILL.md` | The stylist skill: proposes an outfit from the user's own inventory by occasion and weather; its policy template is `templates/stylist-policy.md` |
| `skills/summary/SKILL.md` | The summary skill: summarizes one source in the user's own format, checks it against the source, and says separately what it means for the user; its policy template is `templates/summary-policy.md` |
| `skills/weather/SKILL.md` | The weather skill: gets a place's forecast from its national weather service, for a question or for another skill, and answers a general question about a place in Korea with a card; its policy template is `templates/weather-policy.md` |
| `skills/email/web_issue.py` | Optional public newsletter reader for registered profiles. Requires Python 3.10 or later, lxml and curl. See [Web editions](skills/email/web-issue.md). |
| `skills/summary/x_lookup.py` | Its optional fixed-route public X Post Lookup reader with OS keyring authentication |
| `skills/weather/kma.py` | Its script for places in Korea: Python standard library, no key |
| `skills/weather/card.py` | Its script that draws the card, one SVG picture of the forecast: Python 3.10 or later, standard library. The PNG for a chat needs `rsvg-convert`. |
| `skills/bookmark-actions/SKILL.md` | The bookmark-actions skill: takes a bounded batch of recent and older bookmarks, summarizes or reviews each, keeps the result and the ledger in the notes, and marks the outcome and keeps verified summaries’ bookmarks in place by default. A separately authorized policy may move a newly verified item to a private archive or Trash; its policy template is `templates/bookmark-actions-policy.md` |
| `skills/meeting-room/SKILL.md` | The meeting-room skill: books a free room from the user's list on an event the user organizes, without notifying anyone, checks that the room accepted, replaces a room that declines, and appends the rooms it looks up to the list; its policy template is `templates/meeting-room-policy.md` |
| `skills/work-intake/SKILL.md` | The work-intake skill: finds the task candidates in any material the user gives, such as a report, minutes or a thread, accounts for every entry, keeps the task candidates in one list until the user decides, shows what is new or changed, asks which ones the user accepts, snoozes or declines, and starts nothing; its policy template is `templates/work-intake-policy.md` |
| `skills/context-prune/SKILL.md` | The context-prune skill: consolidates, splits, and archives context notes after user approval, keeping user-authored prose untouched and moving older timeline lines to mirrored external archive files; its optional policy template is `templates/context-prune-policy.md` |
| `skills/context-prune/move_lines.py` | Its script that moves timeline lines between notes and checks that they arrived: Python 3.10 or later, standard library |
| `skills/retro/SKILL.md` | The retro skill: reviews overdue decision observations, open prose feedback, candidate principles and mechanisms, and deferred deliberations on demand, closing approved vault learning records and handing off repository code work; its policy template is `templates/retro-policy.md` |
| `skills/retro/scan.py` | Its read-only Python 3 standard-library scanner for `decisions.md`, `feedback/`, `runs/`, and retro ledgers |
| `.claude/skills/` | Claude Code adapters that point at the procedures under `skills/` |
| `.agents/skills` | A link to `skills/`, for runtimes that look for skills there, such as Codex and the Antigravity CLI |
| `luminary.example.toml` | The configuration fields; copy to `luminary.local.toml` (git-ignored) |
| `docs/2027-01-01-work-automation-vision.md` | The vision note for work automation: the process that work goes through, its concepts and the design principles |
| `docs/changes/` | This repository's change proposals |

Your notes hold the rest: `self.md`, `principles.md`, `decisions.md`, `task-candidates.md`, `runs/`, `feedback/` and `policies/` under the configured area, your own project and area notes under `context`, and any direction document you keep for yourself.
