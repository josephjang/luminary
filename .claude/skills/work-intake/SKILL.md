---
name: work-intake
description: Find the task candidates that follow for the user from any material, such as a report, a note, meeting minutes, a thread or pasted text. Reads the material and the user's policy, accounts for every entry, forms a task candidate for each matter or batch of like requests the user would own with its kind, why now, basis and origin, asks which task candidates the user accepts, snoozes or declines, and leaves a ledger in the run record. Starts no work and sends nothing. Use when the user gives material, or names a material their policy registers, and asks what work follows from it, what they have to do, or what to hand to an agent. Also use when the user answers a task candidate of an earlier run, or changes such an answer.
---

Follow `skills/work-intake/SKILL.md` at the repository root. That file is the procedure; this one only maps what it needs to this runtime.

- Material: a note or a file is read with the Read tool, to the end of its scope; read on in parts when one read does not reach it. Text in the request, and an attachment the session shows, are the material as given. A material under a `read_only` folder is read like any other.
- Scope: when a Materials row or the user names a heading, the scope runs from that heading to the next heading of the same or a higher level.
- Today: `date` with the Bash tool, when neither the request nor the material gives the as-of date.
- Earlier runs: Grep the run records under `<area>/runs/` for `skill: work-intake`, then Read the Result of each record whose material line gives this run's as-of date or one within the policy's Look back days before it.
- Links between notes: a link that is relative to the material's folder is resolved against that folder, and written as the target's path from the notes root.
- Question tool: `AskUserQuestion`. Accepted work is not asked about and not counted here. With at most four task candidates, ask one question per task candidate in one call, in order, with the options `accept`, `snooze` and `decline`. With more than four task candidates, ask one question in one call that lists the numbered titles (with their kind and why now) and offers `snooze all` and `accept all`, so the user can name the numbers to `accept` and any to `decline` (with an optional reason) in their answer. When this session does not have it, follow "Without a question tool".
- Later answers: Grep as for the earlier runs, Read the record that holds the row, and Edit the answer cell of that row.
- Context list and facts: as the record skill's adapter (`.claude/skills/record/SKILL.md`) names them.
- Notes: the file tools, on the paths the configuration gives (`notes`, `area`).
- Tool scope: during a run use nothing but the above and what the record skill's adapter names for writing the record. No connector, no WebFetch, no WebSearch, no other MCP server, and no tool that starts a session, an agent or a task.
- The run record goes to `<area>/runs/YYYY/YYYY-MM-DD-<slug>.md` as `skills/record/SKILL.md` and `templates/run.md` say, with the fields the procedure adds.
