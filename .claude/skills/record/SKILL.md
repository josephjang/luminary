---
name: record
description: Write the run record of a task and the feedback note of a correction, with the write-time checks (path reserved, shared notes re-read, absence searched, check line), and file the facts the task learned into context notes. Use at the end of every task in this repository, and whenever the user corrects you, before writing anything under the configured area's runs or feedback folders.
---

Follow `skills/record/SKILL.md` at the repository root. That file is the procedure; this one only maps what it needs to this runtime.

- Search: the Grep and Glob tools, or `grep -rnE` and `find` in the shell when the session does not have them, on the paths the configuration gives (`notes`, `area`, `context`). Count the results for the `Searched:` line.
- Create-only operation: in the shell, `(set -C; : > '<path>')`, with the path in single quotes and each `'` in it written as `'\''`, so that nothing in a file name expands. For a record, it fails when the file exists; then try the next suffix. For a new context note, if it fails because another session created the path first, re-read that note and append under its `## Timeline` instead of taking a suffix. When it succeeds it leaves an empty file; read that file once with the Read tool, then write the content with the Write tool.
- The Write tool refuses to overwrite a file this session has not read. That is a second guard, not the check: it does not cover a path chosen earlier that another session has since taken and this session then reads.
- Context list: list `*.md` paths under each folder in `context` with Glob (or `find`), excluding `<area>`, `read_only`, `context_exclude`, hidden folders (names starting with `.`), and when set `<archive>` and `<reference>`. When filing one-off user-world research pointers and `reference` is configured and valid, also list `*.md` paths under `<reference>` with Glob (or `find`). Use Grep (or `rg`) inside `context` or `notes` when paths alone do not settle a subject or name.
- Question tool: `AskUserQuestion`, used only for `ask-first` facts and undecided sensitive details. When this session does not have it, those facts stay `pending`.
- Shared notes: Read the note again immediately before an Edit. An Edit that fails because the file changed means another writer was there; read it again and apply the change to the new content.
- Session id: the id in the session's scratchpad or transcript path. When none is visible, the session's start time.
- Write records with the file-writing tool, not a shell heredoc: a long heredoc fails on the shell's command-length limit.
