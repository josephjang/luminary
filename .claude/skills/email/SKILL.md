---
name: email
description: Read and handle the user's inbox on their behalf. Sorts each new thread (act, know, file, drop), archives or trashes what the user's policy allows, asks about the rest, and leaves a ledger in the run record. Use when the user asks to check, read, triage, sweep, clean up or process their email or inbox.
---

Follow `skills/email/SKILL.md` at the repository root. That file is the procedure; this one only maps what it needs to this runtime.

- Mail connector: the Gmail connector's tools. Load them with ToolSearch using the connector's name. They list and read threads, create and add a label, remove a thread from the inbox, and move a thread to the trash. Page the marked-inbox listing (`in:inbox label:<marker>`) to the last page without date-bound filtering for reversals and dated holds, and use date-bound unmarked queries (`in:inbox -label:<marker> before:<date>`, with search-clause exclusions where supported) for older-mail observation and adopted bulk rules. When the connector needs authorization, stop and tell the user; do not look for another way in.
- Connected account: the connector's profile, or the recipient address of the fetched threads when the connector has no profile call. Compare it with the policy's Accounts before fetching.
- Question tool: `AskUserQuestion`. When this session does not have it, follow "Without a question tool".
- Context list, search and facts: as the record skill's adapter (`.claude/skills/record/SKILL.md`) names them.
- Notes: the file tools, on the paths the configuration gives (`notes`, `area`). Write the run record and any other long file with the file-writing tool, not a shell heredoc: a long heredoc fails on the shell's command-length limit.
- Newsletter intake: construct `https://mail.google.com/mail/?authuser=<account>#all/<thread id>` from the verified account and connector thread ID, encoding each component. Say when untested. Use only message-ID-scoped marker and INBOX label operations on the reviewed message, with a fresh thread read for verification. If only whole-thread archive is available, leave removal pending. For `Save commitments` per-issue notes, write each create-only Markdown note in the configured writable folder under `notes` outside `read_only` with the file-writing tool.
- Registered web editions only: use the file tools and Bash to run the local reader exactly as `skills/email/web-issue.md` specifies, in a private scratch directory. Read the complete result in line ranges. A truncated read blocks archive. Never interpolate message data in shell commands.
- Web issue saves: Bash may also run the local `issue_reservation.py` helper exactly as that procedure specifies. Require atomic creation and advisory locking shared by concurrent writers of the same issue. Leave creation pending if exclusion is uncertain.
- Tool scope: during a run use nothing but the above, the lookups the policy names, and what the record skill's adapter names for writing the record. No WebFetch, no WebSearch, no other MCP server.
- The run record goes to `<area>/runs/YYYY/YYYY-MM-DD-<slug>.md` as `skills/record/SKILL.md` and `templates/run.md` say, with the fields the procedure adds.
