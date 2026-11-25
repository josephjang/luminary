---
name: stylist
description: Propose what to wear from the clothes the user owns. Reads the user's wardrobe inventory and styling policy, checks the weather and the occasion, composes an outfit only from inventory items, and leaves a ledger in the run record. Also adds items to the inventory or removes them when the user asks. Use when the user asks what to wear, for an outfit or a look for a day, a meeting, a trip or the weather, asks about their wardrobe, their clothes or their styling rules, or asks to add clothes to their wardrobe or inventory.
---

Follow `skills/stylist/SKILL.md` at the repository root. That file is the procedure; this one only maps what it needs to this runtime.

- Inventory source: what the policy's Inventory section names. A note under `notes` is read with the Read tool. A Google Drive document is read with the Google Drive connector's `read_file_content`, with the file id taken from the policy's link; load the connector's tools with ToolSearch using its name. When the connector needs authorization, stop and tell the user; do not look for another way in, and do not fall back to a copy in the notes unless the policy names it.
- Weather source: `WebSearch`, loaded with ToolSearch. Search for the forecast of the policy's Place for the day, prefer a national weather service's page, and state the source and the time in the proposal. Use it for the weather only.
- Question tool: `AskUserQuestion`. When this session does not have it, follow "Without a question tool".
- Hub list and facts: as the record skill's adapter (`.claude/skills/record/SKILL.md`) names them.
- Notes: the file tools, on the paths the configuration gives (`notes`, `area`).
- Inventory change: when the inventory is a note, Read it immediately before the change, then Edit only the entries asked about. A Google Drive document is never written: the connector's `update_file` changes metadata, not the body.
- Tool scope: during an outfit run use nothing but the above and what the record skill's adapter names for writing the record. No other connector, no other MCP server.
- The run record goes to `<area>/runs/YYYY/YYYY-MM-DD-<slug>.md` as `skills/record/SKILL.md` and `templates/run.md` say, with the fields the procedure adds.
