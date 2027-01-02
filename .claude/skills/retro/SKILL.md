---
name: retro
description: Review accumulated Luminary learning records on demand and close user decisions cleanly. Runs the local read-only scanner over decisions.md, feedback/, runs/, and earlier retro ledgers, drafts evidence-backed observations and recommendations, asks for user decisions, applies approved updates to vault learning records (including other skills' policy notes), hands off repository code work, and leaves a lossless ledger in the run record. Use when the user asks to run a retro, review accumulated learning records, check overdue decision observations, triage open feedback rules, or review candidate principles and mechanisms. Also use when the user answers or revises an item from an earlier retro.
---

Follow `skills/retro/SKILL.md` at the repository root. That file is the procedure; this one only maps what it needs to this runtime.

- Today and timestamp: run `date` with the Bash tool in every run and turn it into the user's time zone (`self.md` or machine zone when unset) to get the as-of date (unless the request names one) and `made YYYY-MM-DD HH:MM`.
- Scanner: run `python3 skills/retro/scan.py --area '<area-abs-path>' --as-of <YYYY-MM-DD> --policy '<area-abs-path>/policies/retro.md' --json` with the Bash tool (adding `--include-deferred` when the user asks for all deferred/queued items). Never put a path in double quotes or leave it bare; write each `'` inside a path as `'\''` so shell characters in folder names cannot expand. When Bash cannot run it, follow "Fallback without shell" in the procedure using Grep, Glob, and Read.
- Notes and learning records: Read, Edit, Write, Glob, and Grep on the paths the configuration gives (`notes`, `area`). Always Read a shared vault file again immediately before an Edit.
- Question tool: `AskUserQuestion`, asked as Stage 3 says. When this session does not have it, follow "Without a question tool".
- Later answers: find `skill: retro` run records under `<area>/runs/` with Grep (`^skill: *["']?retro["']? *$`). Edit in place only when this session created that record; in any later session, write a new carry-forward `skill: retro` run record as the procedure's "Later answers" says.
- Tool scope: during a run use only the file tools above, `AskUserQuestion`, and Bash solely for `skills/retro/scan.py`, `date`, linked-worktree config lookup (`git worktree list --porcelain`), and what `.claude/skills/record/SKILL.md` names for writing the record. No WebFetch, no WebSearch, no external connector, no subagent/session launcher, and no edits to repository files.
- Record writing: follow `.claude/skills/record/SKILL.md` and `skills/record/SKILL.md` for reserving the run record path, re-reading shared notes, checking absence claims, and ending `## Result` with `Record check:`.
