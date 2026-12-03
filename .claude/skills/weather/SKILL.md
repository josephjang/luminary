---
name: weather
description: Get the forecast of a place from its national weather service, with the area, the issue time and the source. Use when the user asks about the weather, the temperature, rain, snow or wind of a place or a day, and whenever another skill or task needs a forecast, before any web search for one.
---

Follow `skills/weather/SKILL.md` at the repository root. That file is the procedure; this one only maps what it needs to this runtime.

- Script: the Bash tool, from the repository root. Put the name and the full name in single quotes.
- Web search: `WebSearch`, loaded with ToolSearch; a page is opened with `WebFetch` or the `web-fetch` agent.
- Question tool: `AskUserQuestion`. When this session does not have it, follow the procedure's line for that.
- Notes and the run record: the file tools, as the record skill's adapter (`.claude/skills/record/SKILL.md`) names them.
