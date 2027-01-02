---
name: context-prune
description: Consolidate, split, and archive context notes after user approval, with pre-flight and pre-edit re-reads, mirrored external archive files, optional policy-configured visuals, and a run-record ledger. Use when the user asks to prune, clean up, split, summarize, or organize context notes, or asks which context notes need pruning.
---

Follow `skills/context-prune/SKILL.md` at the repository root. That file is the procedure; this one only maps what it needs to this runtime.

- Configuration and paths: read `luminary.local.toml` (or the main checkout's in a linked worktree, never copying or rewriting it unasked) and validate `context`, `archive`, optional `reference`, and optional `## Visuals` attachment folder before writing.
- Context scan (Stage 1): list `*.md` paths under each folder in `context` with Glob (or `find` in Bash), excluding `<area>`, `read_only`, `context_exclude`, `<archive>`, `<reference>`, and hidden folders (names starting with `.`). Inspect file sizes and `## Timeline` line counts with Read or a read-only shell command.
- Full-note read and re-read: Read the entire target note with Read (continuing with `offset` and `limit` if truncated) for the Stage 2 snapshot and for every divergence check of Stage 4.
- Paths in the shell: put every path in single quotes, with each `'` in it written as `'\''`. A note's name may hold `$(...)`, a backtick or `"`, and nothing in a single-quoted string expands. Never put a path in double quotes or leave it bare.
- Final path: `realpath -- '<path>'`, or the same on the nearest parent folder that exists.
- Create-only operation: in Bash, create parent folders with `mkdir -p -- '<folder>'` as needed and reserve new notes or archive files with `(set -C; : > '<path>')`. Read the newly reserved empty file once with Read, then write its contents with Write. When the run then stops before writing it, remove the empty file this run created with `rm -- '<path>'`, and no other file.
- Editing existing notes: Read immediately before Edit, and never use Write on them. If Edit fails because the file changed, re-read and repeat the check that the procedure gives for that file.
- Arrival check: give the line numbers about to be removed, from the source as just read, to `sed`, and every destination file of those lines after it:
  `awk '{sub(/\r$/, "")} FILENAME==ARGV[1] {want[$0]++; n++; next} {have[$0]++} END {if (!n) bad=1; for (l in want) if (have[l] < want[l]) {print "MISSING " want[l]-have[l] ": " l; bad=1} print n+0 " lines checked"; exit bad}' <(sed -n '<from>,<to>p;<line>p' '<source>') '<destination>' '<its archive file>'`
  It passes when it exits 0 and the number of lines checked is the approved count for those destinations.
- Approval gate (Stage 3): use `AskUserQuestion` when present (supporting selective approval per note or action). When this session has no interactive question tool, present the complete draft in chat, write the `outcome: partial` (`awaiting-approval`) run record, and stop without writing target files.
- Optional visuals (`## Visuals`): when configured in `<area>/policies/context-prune.md` and approved in Stage 3, invoke the visual skill named in the policy, write the output to a create-only versioned path under the validated attachment folder, and visually verify it before embedding. If unavailable or verification fails, fall back cleanly without aborting approved text edits.
- Run record (Stage 5): follow `.claude/skills/record/SKILL.md` and `skills/record/SKILL.md` to write `<area>/runs/YYYY/YYYY-MM-DD-<slug>.md` with `skill: context-prune`, the 7-column ledger table, and `Record check:`.
