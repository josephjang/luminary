# Luminary

A scaffold and a practice for a personal agent whose context accumulates in your own notes and whose capabilities grow only from recorded need.

The name is the flight software of the Apollo Lunar Module: a program, not a role, that kept landing under overload by doing the important things first.

## The practice in five lines

1. Everything the agent knows about you lives in your notes. The repository is the same for everyone.
2. Only one note is read in full every session, `self.md`, so it stays small. What a task learns about your world is appended to a hub, a note about one subject; the next task lists the hubs, reads the ones it touches, and searches for the rest.
3. Every task leaves a run record and every correction leaves a feedback note, in a fixed format, from day one.
4. A mechanism is added only after a run record or a feedback note shows the need, with an expected effect and a date to observe it.
5. A principle is adopted only after the same choice repeats, written with the observation that would refute it. You decide; the agent proposes.

## Status

Started 2026-11-17. An `AGENTS.md`, templates, a configuration example, and five skills, `record`, `email`, `stylist`, `summary` and `weather`, whose procedures are prose. The only code is the script `weather` uses; it came from a recorded need, and so will the next. See `docs/changes/` for what has been decided and why.

## Setup

1. Clone the repository and copy `luminary.example.toml` to `luminary.local.toml`. Point `notes` at your markdown notes (an Obsidian vault or any folder) and `area` at the folder inside it that Luminary may write.
2. Create `<area>/self.md`: who you are, how you want to be worked with, what matters now. Keep it under 2 KB.
3. Open the repository in an agent runtime that reads `AGENTS.md`. Claude Code reads it through `CLAUDE.md`; Codex reads it directly. Ask for something.
4. To use a skill that has a policy, create its policy note under `<area>/policies/` from its template: `templates/email-policy.md` for `email`, `templates/record-policy.md` for `record`, `templates/stylist-policy.md` for `stylist`, `templates/summary-policy.md` for `summary`, `templates/weather-policy.md` for `weather`.
5. After the task, read the run record under `<area>/runs/`. Correct what is wrong; each correction becomes a feedback note.

## Layout

| Path | What |
|---|---|
| `AGENTS.md` | What the agent does every session and after every task; the adoption and principle rules |
| `CLAUDE.md` | Imports `AGENTS.md` for Claude Code |
| `templates/run.md` | The run record, one per task |
| `templates/feedback.md` | The feedback note, one per correction |
| `templates/hub.md` | A hub: a note about one subject, with the two frontmatter keys and the timeline |
| `templates/record-policy.md` | The record policy: subjects not recorded, details never written, where new hubs go |
| `skills/record/SKILL.md` | The record skill: how every run record and feedback note is written and checked, and how facts are filed into hubs |
| `skills/email/SKILL.md` | The email skill: its procedure, the same for every user; its policy template is `templates/email-policy.md` |
| `skills/stylist/SKILL.md` | The stylist skill: proposes an outfit from the user's own inventory by occasion and weather; its policy template is `templates/stylist-policy.md` |
| `skills/summary/SKILL.md` | The summary skill: summarizes one source in the user's own format, checks it against the source, and says separately what it means for the user; its policy template is `templates/summary-policy.md` |
| `skills/weather/SKILL.md` | The weather skill: gets a place's forecast from its national weather service, for a question or for another skill; its policy template is `templates/weather-policy.md` |
| `skills/weather/kma.py` | Its script for places in Korea: Python standard library, no key |
| `.claude/skills/` | Claude Code adapters that point at the procedures under `skills/` |
| `luminary.example.toml` | The configuration fields; copy to `luminary.local.toml` (git-ignored) |
| `docs/changes/` | This repository's change proposals |

Your notes hold the rest: `self.md`, `principles.md`, `decisions.md`, `runs/`, `feedback/` and `policies/` under the configured area, the hubs wherever you keep them, and any direction document you keep for yourself.
