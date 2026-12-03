# Change Proposal: List the skills in runtimes that read `.agents/skills`

## Summary

A link, `.agents/skills`, points at `skills/`. Codex and the Antigravity CLI look for a repository's skills in that folder, so they list Luminary's skills by name and description, as Claude Code does through `.claude/skills/`. Each procedure's description gains the sentence that says when to use it. No adapter is added for either runtime.

## Problem

- **Two runtimes do not list the skills.** On 2026-12-03 run records noted it once for Codex CLI 0.172.0 and once for Antigravity CLI 1.5.19. Neither reads `.claude/skills/`, the only folder in the repository where a runtime found them.
- **A skill is found only by following `AGENTS.md`.** That has worked: both runtimes ran `stylist` and `record` by opening the procedure files themselves, and no recorded run failed for want of a listing. But the choice of a skill rests on the agent reading the Skills section and matching the request to a file name. The section gives no sentence on when each skill applies.
- **The descriptions that say when to use a skill are in the Claude Code adapters.** The procedures' own descriptions say what the skill does, not when to use it.

## Goals

- Codex and the Antigravity CLI list every skill of the repository, with a description that says when to use it.
- A new skill is listed there without another file.
- Claude Code works as it does now.

## Non-Goals

- **Speed.** A listing saves little. In the measured runs the agents opened the right procedure in their first steps; the cost was in reasoning effort and in the notes they read.
- **Adapters for Codex or the Antigravity CLI.** No run has recorded a need that the procedure and the runtime's own tools did not meet (D2).
- **A mail connector** for either runtime. Without one, `email` stops, as its procedure says.
- **Sandbox and permission settings** of a runtime. They belong to the user's machine.

## Requirements

- **R1: The link.** `.agents/skills` is a symbolic link committed to the repository, with the relative target `../skills`.
- **R2: Descriptions.** The `description` in each `skills/<name>/SKILL.md` ends with the "Use when" sentence, or for `record` the "Use at the end" sentence, of that skill's Claude Code adapter. `stylist` also takes the adapter's sentence about adding and removing items. The rest of each procedure does not change.
- **R3: Two copies agree.** The sentence is then in two files, the procedure and the adapter. `AGENTS.md` says that a change to one is made to the other in the same commit.
- **R4: `AGENTS.md` and `README.md`.** The Skills section says that runtimes which read `.agents/skills` get the procedures directly through the link, and that Claude Code gets them through its adapters. The README layout lists the link, and its setup step names the Antigravity CLI beside Codex.
- **R5: Checked before merge**, in the repository with the link:
  - `codex debug prompt-input` lists all the skills, with the new descriptions;
  - `agy -p "/skills"` lists them;
  - a new Claude Code session lists each skill once, with the adapter's description.
- **Principle:** the general and smallest form first, with a special one only from a recorded need. One link serves every runtime that reads the folder; an adapter waits for its record (D2).
- **Metric:** runs by Codex or the Antigravity CLI where a skill applied and was not used. Expected: 0.
- **Metric:** `summary` runs by either runtime, and how each got the source's text (see Risks).
- **Observation:** after five runs by either runtime or on 2027-01-15, whichever comes first, the author's decision record gets the observed effect. If there were no such runs, the record says so.

## Decisions

- **D1: A link to `skills/`, not to `.claude/skills/`.** The Claude Code adapters name tools the other runtimes do not have, such as `AskUserQuestion` and `ToolSearch`. The procedures name no runtime and say in `requires` what they need.
- **D2: No thin adapter per skill under `.agents/skills/`.** An adapter exists to map what a procedure needs to a runtime's tools. With nothing recorded to map, it would be one more file per skill that can drift.
  - *Revisit when* a run in either runtime records that the procedure alone was not enough. The link is then replaced by a folder that holds an adapter for that skill and links for the others.
- **D3: All the skills, not only those that ran there.** One link lists new skills by itself, and `AGENTS.md` already offers every skill to these runtimes. The alternative is a link per skill, leaving out `summary` until its source reader is settled for other runtimes. It is the answer to the second risk if the author prefers it.

## Risks

- **A clone on Windows may not get a link.** Where Git has symbolic links turned off, `.agents/skills` is checked out as a small text file. The runtimes then list nothing, and `AGENTS.md` leads to the procedures as it does today.
- **`summary` is listed without its safety lines for shell commands.** How to quote a source's address and a file name taken from its title, and how to read a page word for word, is written only in the Claude Code adapter. `AGENTS.md` already lets these runtimes run `summary`; a listing makes it more likely. The first such run is read for this, and the parts that hold for every runtime move into the procedure if it shows the need.
- **Claude Code starts to read `.agents/skills`.** Each skill would then be listed twice. On 2026-12-03 a new Claude Code session in the repository with the link listed each skill once, with the adapter's description. A later version may differ.
- **The runtime's shell may have no network.** The `weather` script then fails, and the procedure's fallback, a web search, is used. That is a setting of the runtime, not of the link.
- **A runtime resolves a path in a procedure against the skill's folder.** The procedures name `templates/…` and `docs/…` from the repository root. The runs so far opened them from the root.

## References

- Change proposal format: <https://github.com/josephjang/change-proposal>
- `docs/changes/2026-11-17-minimal-start.md`: one `AGENTS.md` for every runtime.
- `docs/changes/2026-11-17-email-skill.md`: the procedure and adapter split.
- Checks on 2026-12-03, in scratch repositories with a copy of the five procedures and no model call for Codex: with the link `.agents/skills -> ../skills`, Codex CLI 0.172.0 (`codex debug prompt-input`) and Antigravity CLI 1.5.19 (`agy -p "/skills"`) listed all five. With no `.agents` folder, and with `.claude/skills/` alone, the Antigravity CLI listed none of them.
- R5 on 2026-12-03, in the repository with the link and the new descriptions: Codex and the Antigravity CLI listed all five skills with their "Use" sentences, and Claude Code listed each once. Asked for the next day's weather in Seoul, with no note to be written, both opened the `weather` procedure and ran its script. Codex's sandbox had no network, so it fell back to the web search; the Antigravity CLI's first calls failed the same way and its calls with network permission succeeded.
