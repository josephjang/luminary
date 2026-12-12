# Change Proposal: Reserve a web issue across concurrent saves

## Need and decision

The `2026-12-12-ainews-prompt-reference` run, cited by the [web newsletter proposal](2026-12-12-web-newsletter.md), requires one searchable note per issue while preserving existing writing. Review finding SWEEP-5 identifies a gap: two sessions can pass the identity search and create different configured filenames. A later duplicate check cannot prevent that outcome.

Reserve the canonical URL and every registered equivalent URL before the final search and hold them through creation, read-back, duplicate checking and checkpoint publication. Use temporary filesystem reservations pointing to the existing email checkpoint, not a second outcome ledger. Keep filenames and mailbox safeguards unchanged. Other source-writing routes must use the same reservation protocol for these registered issues; when that cannot be established, hold creation.

## Mechanism and recovery

`skills/email/issue_reservation.py` uses a shared directory under the existing runs root. An empty advisory mutex serializes reservation changes; exclusive-create ownership files exclude other saves by source identity. Each contains only the checkpoint path, attempt token and equivalent URLs. No account, profile, filename or date partitions the identity. Registered aliases are reserved together. The mutex is never removed, and ownership files are removed only on explicit release by the matching attempt.

The runtime must provide cross-session atomic creation and advisory locking on the same filesystem. Independently synchronized vault copies do not provide this guarantee. Missing support, incomplete alias discovery, busy or uncertain ownership keeps the save pending. A crash may leave partial reservations; it never authorizes takeover. After proving the old writer stopped, reconcile its checkpoint and intended note, then explicitly release its matching reservations. Ambiguous or malformed ownership needs individual resolution.

## Verification and observation

Offline tests exercise competing saves with different filenames, aliases, release ownership, partial acquisition and interrupted writers. They validate the local filesystem mechanism, not a live connector or synchronization service. By 2026-12-26, inspect duplicate notes, blocked ownership and recoveries alongside the web newsletter proposal's observations; expect zero duplicate creation by cooperating saves.
