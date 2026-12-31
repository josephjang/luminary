---
name: work-intake
description: Find the candidates for work that follow for the user from any material, such as a report, a note, meeting minutes, a thread or pasted text. Reads the material and the user's policy, accounts for every item, forms a candidate for each piece of work the user would own with its basis, origin, purpose, done condition, next action and the user's part, shows the most pressing up to the policy's limit, and leaves a ledger in the run record. Starts no work and sends nothing. Use when the user gives material, or names a source their policy registers, and asks what work follows from it, what they have to do, or what to hand to an agent.
---

Follow `skills/work-intake/SKILL.md` at the repository root. That file is the procedure; this one only maps what it needs to this runtime.

- Material: a note or a file is read with the Read tool, to the end of its scope; read on in parts when one read does not reach it. Text in the request, and an attachment the session shows, are the material as given. A material under a `read_only` folder is read like any other.
- Scope: when a Sources row or the user names a heading, the scope runs from that heading to the next heading of the same or a higher level.
- Today: `date` with the Bash tool, when neither the request nor the material gives the as-of date.
- Earlier runs: Grep the run records under `<area>/runs/` for `skill: work-intake`, then Read the Result of each record whose material line gives an as-of date within the policy's Look back days.
- Purposes: Grep the places the policy names for the origin's identifier or the matter's name, and Read only the part of a note the policy names.
- Links between notes: a link that is relative to the material's folder is resolved against that folder, and written as the target's path from the notes root.
- Question tool: `AskUserQuestion`, one question for each shown candidate, at most four in one call, in order, with the options `picked`, `later` and `dropped`. When this session does not have it, follow "Without a question tool".
- Context list and facts: as the record skill's adapter (`.claude/skills/record/SKILL.md`) names them.
- Notes: the file tools, on the paths the configuration gives (`notes`, `area`).
- Tool scope: during a run use nothing but the above and what the record skill's adapter names for writing the record. No connector, no WebFetch, no WebSearch, no other MCP server, and no tool that starts a session, an agent or a task.
- The run record goes to `<area>/runs/YYYY/YYYY-MM-DD-<slug>.md` as `skills/record/SKILL.md` and `templates/run.md` say, with the fields the procedure adds.
