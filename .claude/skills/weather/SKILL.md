---
name: weather
description: Get the forecast of a place from its national weather service, with the area, the issue time and the source. Use when the user asks about the weather, the temperature, rain, snow or wind of a place or a day, and whenever another skill or task needs a forecast, before any web search for one.
---

Follow `skills/weather/SKILL.md` at the repository root. That file is the procedure; this one only maps what it needs to this runtime.

- Script: the Bash tool, from the repository root. Put the name and the full name in single quotes.
- Web search: `WebSearch`, loaded with ToolSearch; a page it finds is downloaded and read in its own words, as the page lines of the summary skill's adapter (`.claude/skills/summary/SKILL.md`) describe, with their handling of redirects, charset and untrusted data. `WebFetch` or the `web-fetch` agent is used only when the download gives no text; the figure is then confirmed on a retelling only, and the answer says so.
- Question tool: `AskUserQuestion`. When this session does not have it, follow the procedure's line for that.
- Notes and the run record: the file tools, as the record skill's adapter (`.claude/skills/record/SKILL.md`) names them.
