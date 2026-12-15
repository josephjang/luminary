# Change Proposal: Reserve a web issue across concurrent saves

## Need and decision

The `2026-12-12-ainews-prompt-reference` run, cited by the [web newsletter proposal](2026-12-12-web-newsletter.md), requires one searchable note per issue while preserving existing writing. Review finding SWEEP-5 identifies a gap: two sessions can pass the identity search and create different configured filenames. A later duplicate check cannot prevent that outcome.

Reserve the canonical URL and every registered equivalent URL before the final search and hold them through creation, read-back, duplicate checking and checkpoint publication. Temporary ownership files point to the existing email checkpoint. Keep filenames and mailbox safeguards unchanged. Require mutual exclusion among concurrent writers of this issue. A single local writer uses a local reservation. Unrelated note edits on other devices need no coordination.

## Mechanism and recovery

`skills/email/issue_reservation.py` uses a shared directory under the existing runs root. An empty advisory mutex serializes reservation changes; exclusive-create ownership files exclude other saves by source identity. Each contains only the checkpoint path, attempt token and equivalent URLs. No account, profile, filename or date partitions the identity. Registered aliases are reserved together. The mutex is never removed, and ownership files are removed only on explicit release by the matching attempt.

The runtime must provide cross-session atomic creation and advisory locking on the same filesystem. Independently synchronized vault copies do not provide this guarantee. Missing support, incomplete alias discovery, busy or uncertain ownership keeps the save pending. A crash may leave partial reservations and never authorizes takeover. Ambiguous or malformed ownership needs individual resolution.

Normal release requires all ownership files. If even one is missing, preserve
the others and hold the issue. A separate recovery command may clean up a
proven interrupted attempt with matching survivors. The original owner
must establish that the previous writer cannot resume and reconcile the
checkpoint, intended note, identity search and mailbox attempts first.
Recovery never authorizes mailbox work. Reject redirected reservation
directories and guard files.

After opt-out, [reconcile reservations read-only](../../skills/email/web-issue.md#interrupted-reservations-after-opt-out).
Report surviving reservations and blocked saves, including across accounts.
Carry the cleanup question and owning checkpoint until resolved. Only the
proven original owner with separate approval may run `recover` under
the interruption checks above. Cleanup grants no save or mail authority.

## Verification and observation

Offline tests exercise competing saves with different filenames, aliases, release ownership, partial acquisition and interrupted writers. They validate the local filesystem mechanism, not a live connector or synchronization service. By 2026-12-26, inspect duplicate notes, blocked ownership and recoveries alongside the web newsletter proposal's observations; expect zero duplicate creation by cooperating saves.
