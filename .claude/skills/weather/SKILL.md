---
name: weather
description: Get the forecast of a place from its national weather service, with the area, the issue time and the source. Use when the user asks about the weather, the temperature, rain, snow or wind of a place or a day, and whenever another skill or task needs a forecast, before any web search for one.
---

Follow `skills/weather/SKILL.md` at the repository root. That file is the procedure; this one only maps what it needs to this runtime.

- Script: the Bash tool, from the repository root. Put the name and the full name in single quotes.
- Web search: `WebSearch`, loaded with ToolSearch; a page it finds is downloaded and read in its own words, as the page lines of the summary skill's adapter (`.claude/skills/summary/SKILL.md`) describe, with their handling of redirects, charset and untrusted data. `WebFetch` or the `web-fetch` agent is used only when the download gives no text; the figure is then confirmed on a retelling only, and the answer says so.
- Question tool: `AskUserQuestion`. When this session does not have it, follow the procedure's line for that.
- Card: see "The chat and its card" below. It gives the shape, the directory, and how the reply shows the card.
- Notes and the run record: the file tools, as the record skill's adapter (`.claude/skills/record/SKILL.md`) names them.

## The chat and its card

Take the first row that fits. When no row fits, as in a terminal tab, or when both the second and the third fit, the chat cannot show a card.

| The chat | How to recognize it | Shape | Directory for the files |
|---|---|---|---|
| Discord | The question arrived in a `<channel>` tag whose `source` is `discord` or `plugin:discord:discord`. It is answered in Discord, whatever app the session runs in. | portrait | `mktemp -d` |
| An agent tab of LeapMux | `printenv LEAPMUX_CONTROL_TAB_TYPE` prints `agent`. A terminal tab has another value. | landscape | `mkdir -p "${LEAPMUX_DIR:?}/tmp" && mktemp -d "$LEAPMUX_DIR/tmp/weather-XXXXXX"` |
| An Orca chat | `printenv ORCA_CHAT_SCRATCH_DIR` prints a folder. Orca sets it only for a chat that can show visuals. | landscape | that folder itself, with a new file name each time |

An agent that another agent started can have the same variables. No person asked it, so the first condition of the procedure already excludes it.

Render the PNG next to the SVG, at twice its size: `rsvg-convert --zoom=2 -o <file>.png <file>.svg`. When the command is missing or fails, LeapMux and Orca show the SVG in its place. Discord shows an SVG as a file and not as a picture, so there is no card: check `command -v rsvg-convert` before drawing for Discord.

Write the paths in the reply in full, without a variable.

- **Discord:** one call of the plugin's `reply` tool, with the `chat_id` of the tag. The text goes in `text` and the path of the PNG in `files`. Do not attach the SVG.
- **LeapMux:** `![<place and headline>](<path>.png)`, then a link that opens the drawing, `[<words for it>](<path>.svg)`, then the text. A path with a space goes between `<` and `>`.
- **Orca:** write this page into the same folder. Its name is new, ends in `.html`, and has only letters, digits, `.`, `_` and `-`.

  `<!doctype html><html lang="ko"><meta charset="utf-8"><title>TITLE</title><body style="margin:0;padding:16px;background:var(--background,#fff)"><img src="FILE.png" alt="TITLE" style="display:block;width:100%;height:auto"></body></html>`

  Then put `::orca-visual{file="PAGE.html" title="TITLE"}` on a line of its own in the reply, outside a code block, before the text. TITLE is the place and the headline.
