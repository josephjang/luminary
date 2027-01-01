---
name: context-prune
description: Consolidate, split, and archive context notes after user approval, with pre-flight and pre-edit re-reads, mirrored external archive files, optional policy-configured visuals, and a run-record ledger. Use when the user asks to prune, clean up, split, summarize, or organize context notes, or asks which context notes need pruning.
---

Follow `skills/context-prune/SKILL.md` at the repository root. That file is the procedure; this one only maps what it needs to this runtime.

- Configuration and paths: read `luminary.local.toml` (or the main checkout's in a linked worktree, never copying or rewriting it unasked) and validate `context`, `archive`, optional `reference`, and optional `## Visuals` attachment folder before writing.
- Context scan (Stage 1): list `*.md` paths under each folder in `context` with Glob (or `find` in Bash), excluding `<area>`, `read_only`, `context_exclude`, `<archive>`, `<reference>`, and hidden folders (names starting with `.`). Inspect file sizes and `## Timeline` line counts with Read or a read-only shell command.
- Full-note read and re-read: Read the entire target note with Read (continuing with `offset` and `limit` if truncated) for the Stage 2 snapshot, the Stage 4 Step 0 pre-flight re-read, and the Stage 4 Step 3 pre-edit re-read.
- Create-only operation: in Bash, create parent folders (`mkdir -p`) as needed and reserve new notes or archive files with `(set -C; : > "<path>")`. Read the newly reserved empty file once with Read, then write its contents with Write. Never overwrite an existing file with a blind Write.
- Editing existing notes: re-read immediately before Edit. If Edit fails because the file changed, re-read and run the full-note divergence check before proceeding.
- Approval gate (Stage 3): use `AskUserQuestion` when present (supporting selective approval per note or action). When this session has no interactive question tool, present the complete draft in chat, write the `outcome: partial` (`awaiting-approval`) run record, and stop without writing target files.
- Optional visuals (`## Visuals`): when configured in `<area>/policies/context-prune.md` and approved in Stage 3, invoke the visual skill named in the policy, write the output to a create-only versioned path under the validated attachment folder, and visually verify it before embedding. If unavailable or verification fails, fall back cleanly without aborting approved text edits.
- Run record (Stage 5): follow `.claude/skills/record/SKILL.md` and `skills/record/SKILL.md` to write `<area>/runs/YYYY/YYYY-MM-DD-<slug>.md` with `skill: context-prune`, the 7-column ledger table, and `Record check:`.
