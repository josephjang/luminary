---
name: record
description: Write the run record of a task and the feedback note of a correction, with the write-time checks (path reserved, shared notes re-read, absence searched, check line), and file the facts the task learned into their hubs. Use at the end of every task in this repository, and whenever the user corrects you, before writing anything under the configured area's runs or feedback folders.
---

Follow `skills/record/SKILL.md` at the repository root. That file is the procedure; this one only maps what it needs to this runtime.

- Search: the Grep and Glob tools on the paths the configuration gives (`notes`, `area`). Count the results for the `Searched:` line.
- Create-only operation: in the shell, `(set -C; : > "<path>")`. It fails when the file exists; then try the next suffix. It leaves an empty file. Read that file once with the Read tool, then write the record with the Write tool.
- The Write tool refuses to overwrite a file this session has not read. That is a second guard, not the check: it does not cover a path chosen earlier that another session has since taken and this session then reads.
- Hub list: one Grep over `notes` for `^(hub|aliases): ` in `*.md`, with the matching lines; keep the files that have a `hub` line.
- Question tool: `AskUserQuestion`. When this session does not have it, the facts stay `pending`.
- Shared notes: Read the note again immediately before an Edit. An Edit that fails because the file changed means another writer was there; read it again and apply the change to the new content.
- Session id: the id in the session's scratchpad or transcript path. When none is visible, the session's start time.
- Write records with the file-writing tool, not a shell heredoc: a long heredoc fails on the shell's command-length limit.
