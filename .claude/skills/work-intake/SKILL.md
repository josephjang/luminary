---
name: work-intake
description: Find the task candidates that follow for the user from any material, such as a report, a note, meeting minutes, a thread or pasted text, and keep them in one list until the user decides. Reads the material and the user's policy, accounts for every entry, compares it with the list, forms a task candidate for each new matter or batch of like requests the user would own, shows what is new or changed, asks which task candidates the user accepts, snoozes or declines, and leaves a ledger in the run record. Starts no work and sends nothing. Use when the user gives material, or names a material their policy registers, and asks what work follows from it, what they have to do, or what to hand to an agent. Also use when the user answers a task candidate, changes such an answer, or asks for the list of task candidates.
---

Follow `skills/work-intake/SKILL.md` at the repository root. That file is the procedure; this one only maps what it needs to this runtime.

- Material: a note or a file is read with the Read tool, to the end of its scope; read on in parts when one read does not reach it. Text in the request, and an attachment the session shows, are the material as given. A material under a `read_only` folder is read like any other.
- Scope: when a heading names the scope, find the headings with their line numbers first (a search for `^#` and for the lines of code fences, since a `#` line between two fences is not a heading). Then Read with `offset` and `limit` from that heading to the line before the heading that ends the scope. When the heading is not there, the scope cannot be read.
- Day of the run: run `date` with the Bash tool in every run, later answer and review, and turn it into the user's time zone, which the request or `self.md` gives; when neither does, the machine's zone counts as the user's. It gives the day and the time at which the run was made (`made YYYY-MM-DD HH:MM`). It also gives the as-of date when the request names no date and the place of a Materials row holds one, and when neither the request nor the material gives one.
- Candidate list: Read `<area>/task-candidates.md` to its end, on in parts when one read does not reach it. Change it with Edit, one entry at a time, and Read it again immediately before. Never replace the whole note with Write; Write only creates it when it does not exist.
- Question tool: `AskUserQuestion`, asked as the procedure's "5. Present" says. When this session does not have it, follow "Without a question tool".
- Later answers: only when a number has no list in this session, find the newest run record under `<area>/runs/` by its frontmatter line, with a pattern that takes the value with or without quotes: `^skill: *["']?work-intake["']? *$`. Read its numbered lines and nothing else.
- Context list, search and facts: as the record skill's adapter (`.claude/skills/record/SKILL.md`) names them.
- Notes: the file tools, on the paths the configuration gives (`notes`, `area`).
- Tool scope: during a run use nothing but the above and what the record skill's adapter names for writing the record. No connector, no WebFetch, no WebSearch, no other MCP server, and no tool that starts a session, an agent or a task.
- The run record goes to `<area>/runs/YYYY/YYYY-MM-DD-<slug>.md` as `skills/record/SKILL.md` and `templates/run.md` say, with the fields the procedure adds.
