# Change Proposal: Add the `retro` skill, read-only scanner, and write-side key alignment to close the learning loop

## Summary

Luminary gets a tenth skill, `retro`, paired with a read-only Python 3 standard-library scanner (`skills/retro/scan.py`), a policy template (`templates/retro-policy.md`), a Claude Code adapter (`.claude/skills/retro/SKILL.md`), and a small backward-compatible alignment on the write side (`skills/record/SKILL.md`, `templates/run.md`, `templates/feedback.md`). Invoked on demand when the user chooses to review accumulated learning records, a `retro` run gathers a bounded agenda of overdue decision observations in `<area>/decisions.md`, open `status: prose` rules in `<area>/feedback/`, and candidate principles or mechanisms in `<area>/runs/`, together with any deferred items carried forward from prior retro ledgers. The agent drafts evidence-backed observations and recommendations, asks for user decisions, closes approved vault learning records directly (including user-approved updates to other skills' `<area>/policies/<skill>.md` notes), hands off approved repository implementation work as a follow-up list without editing repository code during the retro, and records lossless continuity watermarks and outcomes in the `skill: retro` run ledger.

## Problem

Luminary's recording half (`record`) captures every task in `<area>/runs/`, every user correction in `<area>/feedback/`, and every adoption or reversal in `<area>/decisions.md`. No closing procedure or reader exists for those records. As records accumulate across hundreds of runs and corrections, four concrete failures appear:

- **Adopted mechanisms and principles are never evaluated.** Observation dates in `decisions.md` pass with empty observed-effect sections because no workflow gathers overdue entries and checks the run records behind them.
- **Unabsorbed feedback silently recurs.** Sessions load only `self.md` and `principles.md` at startup. Corrections sitting in `feedback/` as `status: prose` are missed in later sessions and reappear as repeated corrections, while `feedback/` itself has no status distinguishing an absorbed prose rule (folded into `principles.md`, `AGENTS.md`, a skill, or a policy) from a discarded one (`retired`).
- **Candidates are buried in free-form prose.** Candidate principles and mechanisms recorded in `runs/` under `## Learned` use varied prose phrasing and mix Luminary-level improvements with project-specific ideas, making ad-hoc scanning noisy and token-expensive once run records number in the hundreds or thousands.
- **Interrupted deliberations lose continuity.** When a user reviews only a few items and pauses, there is no durable record of what was deferred, why it was deferred, or which historical records were already inspected, forcing the next review to start over.

### Principles and Vision Alignment

This change serves six principles: a need is recorded before a mechanism is adopted; adopted decisions carry an expected effect and observation date that are actually checked; code stays in the repository in general-purpose English while user rules and localized labels live in the vault; minimal forms come first; what is stored is designed together with the key and reader that consume it; and shared vault notes are re-read immediately before editing without introducing single-file write hotspots. The record of the user's need is named in the `<area>/decisions.md` entry that adopts this skill.

Compared with `docs/2027-01-01-work-automation-vision.md`, `retro` implements the **process-and-rules half of the `Reflect` stage** ("corrects the rules and the delegation on the basis of the record"). It honors:

- **Principle 4 & 5 (Record-driven change; answers serve later work):** Proposals rest on recorded runs and feedback, and user answers persist in the retro ledger and updated learning files so settled or deferred matters are not asked from scratch.
- **Principle 6 (Work outlives the session):** Deferred deliberations and watermarks persist in append-only retro run records so a paused review resumes in any later session.
- **Principle 7 (Context-bearing questions):** Each agenda item presents its situation, evidence, options, and recommendation, and informational digests stay outside the questions.
- **Principle 9 (Connect origins, do not replace them):** `decisions.md`, `principles.md`, `feedback/`, and `runs/` remain the single sources of truth; no standalone mutable queue file is created.
- **Scope boundary and cadence departure:** The other half of `Reflect` (restarting stopped operational tasks) belongs to task tracking, not `retro`. Unlike the vision note's "at set times" `Reflect` cadence, `retro` starts as on-demand only to keep upkeep minimal while day-to-day pain is low; a scheduled trigger may be added later once a recorded need justifies it. Accepted implementation work is emitted as follow-up items rather than starting repository edits mid-retro.

## Goals

- Provide an on-demand `retro` skill invoked only when the user asks, with zero background interruptions in normal sessions.
- Scan `<area>/decisions.md`, `<area>/feedback/`, and `<area>/runs/` deterministically and fast across Linux, macOS, and Windows via a zero-dependency Python 3 script, with a file-search fallback when shell execution is unavailable.
- Review both recent increments since the last retro and a bounded catch-up batch of older backlog items without overwhelming a single session or orphaning soft-capped items.
- Carry forward deferred (`defer`) items and unshipped queued implementation items (`queued-check`, `queued-mechanism`) across retro runs through the `skill: retro` run ledger so the user can resume thinking right where they left off.
- Close user-approved decisions directly inside vault learning records (`decisions.md`, `principles.md`, `feedback/<id>.md`, and `<area>/policies/<skill>.md`) after re-reading each file immediately before editing, while separating repository implementation work into a follow-up list.
- Align the write side (`record` candidate bullet prefixes and `feedback` `status: applied`) with the read side in a minimal, backward-compatible way.

## Non-Goals

- Implementing repository code, scripts, checks, hooks, or skill procedures during a retro session.
- Consolidating, splitting, or archiving user context notes under `context` (governed by `skills/context-prune/SKILL.md`).
- Scheduled/background triggers, automatic edits without user approval, or interrupting regular task sessions.
- Tracking operational tasks or replacing `work-intake` / `<area>/task-candidates.md`.
- External databases, embeddings, or a standalone mutable retro-queue or index file in the vault.
- Migrating historical run records or historical feedback notes.

## Requirements

- **R1: Procedure and runtime adapter (`skills/retro/SKILL.md`, `.claude/skills/retro/SKILL.md`).**
  - `skills/retro/SKILL.md` defines the vocabulary, preconditions, six stages (preconditions, scan, synthesize and filter, present and decide, close learning records, record and ledger), later-answer handling, fallback without shell, and invariants. It is general-purpose English and names no runtime, person, language-specific vault label, or personal rule.
  - `.claude/skills/retro/SKILL.md` maps what the procedure needs to Claude Code tools and declares its tool scope (file tools on `notes`/`area`, `AskUserQuestion`, and shell only for `skills/retro/scan.py`, `date`, linked-worktree config lookup via `git worktree list --porcelain`, and what `.claude/skills/record/SKILL.md` names for writing the record; no web tools, connectors, or subagent/session launchers).
  - The "when to use" sentence in `description` matches identically in both files.

- **R2: Policy template (`templates/retro-policy.md`).**
  - Policy lives at `<area>/policies/retro.md`, with English headings and user values in the configured language:
    - `## Decision fields`: entry heading prefix (default `### `), due-date label (default `Observation date:`), observed-effect label (default `Observed:`), empty/none markers (default `(empty)`, `-`, `none`, `pending`).
    - `## Legacy candidate terms`: optional localized candidate keywords and negation phrases used when scanning older free-form `## Learned` prose (merged with built-in English defaults).
    - `## Batch limits`: `initial_recent_days` (default `7`), `overdue_decisions` (default `5`), `older_feedback` (default `5`), `older_runs` (default `20`), `agenda_soft_cap` (default `10`), `queued_revisit_days` (default `14`).
    - `## Project candidates`: `separate` (default; show non-Luminary project candidates briefly outside decision questions) or `omit`.
    - `## Health digest`: `on` (default) or `off`.

- **R3: Read-only cross-platform scanner (`skills/retro/scan.py`).**
  - Uses Python 3 standard library only (compatible with Python 3.10+), explicit UTF-8 file reads (`encoding="utf-8", errors="replace"` for resilience), `pathlib`, and zero POSIX-only APIs (such as `os.getuid`). Performs zero writes on disk.
  - CLI interface: `python3 skills/retro/scan.py --area <path> --as-of YYYY-MM-DD [--policy <path>] [--include-deferred] [--json]`. When `--policy` is omitted, defaults to `<area>/policies/retro.md` if that file exists, otherwise uses built-in English defaults.
  - Validates `--as-of` as an ISO date and reports clear errors on missing `--area`. Missing optional files (`decisions.md`, `feedback/`, `runs/`, or `--policy`) are handled gracefully as empty/defaults rather than crashing. A `--policy` path that does not exist gives the built-in defaults, `policy_used: null`, and a warning that names the path.
  - Emits deterministic JSON (with `--json`) or a compact plain-text summary.

- **R4: Lossless retro state machine and watermarks.**
  - `scan.py` finds all completed `skill: retro` run records under `<area>/runs/` (matching `skill: retro`, `skill: "retro"`, or `skill: 'retro'`, excluding `outcome: blocked` or `outcome: cancelled`) and orders them by `made YYYY-MM-DD HH:MM` in the `retro:` metadata line (falling back to frontmatter `date` and filename).
  - Extracts watermarks from the newest non-blocked/non-cancelled retro record that carries a valid `retro:` metadata line (skipping any interrupted `outcome: partial` record lacking one so watermarks never reset to `none`):
    - `cutoff`: ISO date anchoring the boundary between recent and older runs. On the first retro run (no prior retro with a `cutoff`), `cutoff` is set to `as_of - initial_recent_days` (inclusive) and persisted verbatim in every subsequent `retro:` metadata line so the boundary never drifts across runs.
    - `recent_up_to`: exact run key (`YYYY/YYYY-MM-DD-<slug>.md` relative to `runs/`) of the newest recent run dated more than 3 days before `as_of` that was actually inspected (`none` if none). Runs of the last 3 days (`as_of` and the 3 days before it) are never sealed behind `recent_up_to`, because a session that ends after midnight or a machine that syncs late adds records for earlier days, and one with an earlier key would be skipped. Open runs reappear on the next retro, and any already-ledgered `cand:<run-stem>#<n>` items are deduplicated by `item_id`. The watermark never moves back; when no newer run may be sealed, it keeps its previous value. A record that arrives later than these days, with a key before the watermark, is not picked up: listing every inspected record in each ledger would catch it, but only by a long hand-copied list.
    - `older_down_to`: exact run key of the oldest historical run (`date < cutoff`) inspected so far (`none` when no older runs have been inspected yet, or `exhausted` when all runs before `cutoff` have been inspected). Older runs drain newest-first backward from `cutoff` so more recent history is reviewed before ancient records.
  - Recent scan order and soft-cap overflow protection: recent runs (`date >= cutoff`, after `recent_up_to`, which includes the open runs of the last 3 days) are processed oldest-first (`(date, key)` ascending). At `agenda_soft_cap`, runs are included atomically (whole run or deferred to the next retro—never splitting a single run's candidates across watermarks), and `recent_up_to` and `older_down_to` advance only across runs actually inspected before truncation. The agent copies these values and computes none: each entry of `recent_runs_with_candidates` and `older_runs_with_candidates` carries `watermark_if_last`, the watermark to record when that run is the last one inspected (for a recent run, the newest run up to it that may be sealed, else the previous `recent_up_to`; for an older run, its own key, or `exhausted` when it is the last and none remain; runs without candidates in between count as inspected). `suggested_recent_up_to` and `suggested_older_down_to` are for the case where every returned run was inspected, and `previous_recent_up_to` and `previous_older_down_to` for the case where none was. Legacy prose noise discarded by the agent inside inspected runs needs no individual ledger rows because the watermark advances past inspected runs. Any `cand:<run-stem>#<n>` item already present with a terminal or actively suppressed ledger row is suppressed by `scan.py`.
  - Builds a latest-row map keyed by `item_id` across all completed retro ledgers (newest retro wins per `item_id`). Surfaces:
    - `defer` items whose underlying item is still unclosed (a `decisions.md` entry still has an empty observation; a `feedback/` file still has `status: prose`; a `cand:` item has no newer terminal row) and whose revisit date `<= as_of`, revisit condition is non-date, or `--include-deferred` is passed;
    - `queued-check` items (while the feedback file remains `status: prose` and `check: none`) and `queued-mechanism` items (until a later retro ledger row transitions that `item_id` to `adopted`, `rejected`, or `retired`) whose age `(current_as_of - latest_row_as_of).days >= queued_revisit_days`.

- **R5: `decisions.md` parsing and classification.**
  - Splits `<area>/decisions.md` by the configured entry heading prefix (ignoring fenced code blocks). Extracts entry date, title, due text, and single-line or multiline bulleted observed-effect blocks.
  - Determines whether observed-effect is empty: a missing observed-effect field line, a blank value, or a value matching any configured empty marker (case-insensitively, stripped of trailing punctuation) counts as empty. Non-empty observed entries are treated as closed.
  - Determines the effective due date and classifies empty-observation entries in this exact order:
    1. `no_due`: due text is missing, blank, or matches any configured empty/none marker from the policy (excluded from the retro agenda).
    2. Extract the **effective ISO date** as the first ISO date (`YYYY-MM-DD`) in the primary due clause (before any parenthetical extension note or semicolon note).
    3. `overdue_date`: effective ISO date exists and `<= as_of` (including mixed event-and-date deadlines whose effective date has passed).
    4. `upcoming`: effective ISO date exists and `> as_of`, and removing that date plus any parenthetical note and punctuation leaves no remaining event-trigger text (evaluated before `event_due`).
    5. `event_due`: all remaining non-empty due text (pure event triggers without an ISO date, or mixed event-and-date deadlines whose effective date is still in the future).
  - Canonical `item_id`: `dec:<YYYY-MM-DD>-<unicode-slug>`, where `<unicode-slug>` applies Unicode NFKC normalization, lowercases, retains Unicode alphanumeric characters (`isalnum`), collapses runs of punctuation/whitespace to `-`, and strips leading/trailing `-` (capped at 64 characters). When a heading has no leading ISO date, `<YYYY-MM-DD>` is `undated`; when the slug is empty, fall back to the first 8 hex characters of SHA-256 of the normalized heading text. Two entries sharing the exact same date and slug are disambiguated with `#<n>`.
  - Excludes entries actively `defer` with a future revisit date (unless `--include-deferred`). Returns up to `overdue_decisions` entries from `overdue_date` (oldest effective due date first), the separate `event_due` list (so pure event-triggered entries do not consume the `overdue_date` batch cap), and remaining counts.

- **R6: `feedback/` parsing, state resolution, and bucketing.**
  - Parses YAML frontmatter using a minimal stdlib parser (handling scalars, quoted strings, inline `[...]` lists, and block `- item` lists; resilient to malformed files by recording a parse warning without crashing).
  - Canonical `item_id`: `fb:<id>` (from frontmatter `id`, falling back to filename stem).
  - Resolves open state directly from file `status` plus latest retro ledger row (no separate feedback cursor needed; file `status` takes precedence when closed):
    - `check`, `retired`: closed; never surfaced.
    - `applied`: closed, unless current `len(violations)` is strictly greater than the `violations=<n>` count recorded in its latest `applied` ledger row. Nothing enforces an absorbed rule, so one that is broken again is routed into `recent_prose` as `kept` is, or stays a continuity item when a later row defers or queues it. Without a recorded count, as for a note absorbed outside a retro, there is no baseline and it stays closed.
    - `prose` with latest closed ledger outcome (`applied`, `retired`, `check`): emit a reconciliation warning in scanner output (indicating a ledger/file status mismatch) and surface for reconciliation rather than silently dropping it.
    - `prose` with latest outcome `kept`: suppressed unless current `len(violations)` is strictly greater than the `violations=<n>` count recorded in the ledger note (or if no count was recorded, resurfaces when `len(violations) >= 2`), in which case it is routed into `recent_prose` as a priority resurfaced item rather than trapped in `older_prose_batch`.
    - `prose` with latest outcome `queued-check`: suppressed while `check` is still `none` until `queued_revisit_days` elapses, then surfaced in the `revisit_queued` / deferred-reminder list.
    - `prose` with latest outcome `defer`: suppressed until revisit date `<= as_of` (or non-date condition / `--include-deferred`).
  - Buckets remaining open `prose` items into:
    - `repeated_prose`: `len(violations) >= 2` (highest priority, never hidden behind batch caps).
    - `recent_prose`: file `date` on or after the last retro's `as_of` date (excluding items already ledgered in that retro) or within `initial_recent_days` on the first run.
    - `older_prose_batch`: up to `older_feedback` remaining older unreviewed `prose` items (`len(violations) == 1` first, then oldest `date` first).

- **R7: `runs/` candidate extraction and health digest.**
  - Excludes `skill: retro` run records from candidate extraction and health digest counts.
  - Parses `## Learned` (up to the next `## ` heading or EOF):
    - Structured bullets matching `- candidate principle: [project: <name>] <text>` or `- candidate mechanism: [project: <name>] <text>` (case-insensitive prefix, optional `[project: <name>]` tag immediately after the colon) are extracted directly with `structured: true`, `kind` (`candidate-principle` or `candidate-mechanism`), and `project` (`<name>` or `null`).
    - For runs with no structured candidate bullets, runs legacy fallback matching over `## Learned` bullets using default English terms (`candidate principle`, `candidate mechanism`, `candidate`) plus any policy-configured localized terms, excluding bullets matching default or policy-configured negation phrases (e.g., `not a candidate`, `no candidate`).
  - Canonical `item_id`: `cand:<run-stem>#<n>` (1-indexed among extracted candidates in that run).
  - Separates recent runs (`date >= cutoff` after `recent_up_to`, including the open runs of the last 3 days, ordered oldest-first `(date, key)` ascending, suppressing already-ledgered `cand:` items) and older catch-up runs (`date < cutoff`, up to `older_runs` newest-first before `older_down_to`).
  - Computes health digest counts over the recent increment: total non-retro runs, runs missing a `Record check:` line (matching `Record check:` or `- Record check:` inside `## Result`), and runs with a positive `recall miss` mention in `## Corrections` (filtering explicit negative phrases such as `recall miss: none`, `not a recall miss`, and `recall miss:` followed by any configured empty/none marker).

- **R8: Retro procedure stages, write boundaries, and ledger.**
  - **Preconditions:** configuration, `self.md`, and `principles.md` read; `<area>/policies/retro.md` exists (if missing, stop with `outcome: blocked`, leave no ledger, and point to `templates/retro-policy.md`). Routine `context` path recall (`AGENTS.md` Every session step 4) is skipped so retro runs stay focused on `<area>` learning records; retro deliberations are not filed into `Facts` unless the user volunteers a new user-world fact while answering.
  - **Scan:** run `skills/retro/scan.py ... --json`; on shell unavailability or script failure, fall back to file search tools over the same bounded window and record `scanner fallback`.
  - **Synthesize & Filter:** review ready `defer` and elapsed `queued-*` reminders with prior context plus new evidence (for an elapsed `queued-mechanism`, check `<area>/decisions.md` and recent runs so already-shipped mechanisms can be closed as `adopted` in the ledger); filter legacy false positives; deduplicate/cluster related candidates or feedback rules; check whether any `event_due` decision's trigger condition was met in recent runs and promote only triggered ones; draft concise proposed observations for each `overdue_date` (and triggered `event_due`) decision by reading referenced `runs/` and `feedback/`; handle non-Luminary project candidates per policy (`separate` or `omit`); cap the numbered decision agenda at `agenda_soft_cap`, ordering: (1) ready deferred / elapsed queued reminders, (2) overdue and triggered event-due decisions, (3) repeated/recent/older feedback, (4) candidate principles and mechanisms.
  - **Present & Decide:** present the numbered agenda with basis, options, and recommendation per item, plus separate non-question informational lines (health digest, remaining backlog counts, separated project candidates). Ask with the question tool (following `work-intake` batching: up to 4 items as one question each in one call; more than 4 grouped cleanly or asked in one numbered decision prompt). Unanswered or paused items are recorded as `defer` with reasoning preserved.
    - *Without a question tool* (such as runtimes reading `.agents/skills/retro/SKILL.md` without an interactive question tool, or unattended sessions): present the numbered agenda in chat text, write no learning-record changes yet, record every presented item as `defer` with its context in a `skill: retro` run record (`outcome: partial`), and apply the user's subsequent chat replies through `Later answers`.
  - **Close Learning Records (user-approved writes only):** re-read every target vault file immediately before editing:
    - `<area>/decisions.md`: fill confirmed observations, extend deadlines by replacing the due line's primary date with the new ISO date (recording the previous deadline and extension reason in a trailing parenthetical note so the effective date advances cleanly), append reversals, and append adoption entries for immediately effective adoptions (adopted principles and policy changes warranting a decision record). Approved unimplemented mechanisms/checks (`queued-check`, `queued-mechanism`) do not get a `decisions.md` adoption entry during retro; their adoption entry is written when implemented so observation clocks do not start before code exists.
    - `<area>/principles.md`: add adopted principles (situation, scope, refutation condition, evidence) or candidates on user decision.
    - `<area>/policies/<skill>.md`: on explicit user approval, apply skill-specific rules derived from `feedback/` directly to that skill's vault policy note and mark the source feedback note `status: applied` in the same step.
    - `<area>/feedback/<id>.md`: update `status` (`applied`, `check`, `retired`) and record destination/reason; leave `status: prose` for `kept` and `queued-check`, and set an `applied` note back to `prose` when one of these two follows new violations.
    - Repository files (`skills/`, `.claude/`, `templates/`, `AGENTS.md`, code) are never edited during a retro run. Accepted repository work is listed under `Follow-up implementation items`.
  - **Record & Ledger:** write a `skill: retro` run record (`skills/record/SKILL.md`) with:
    - Metadata line: `retro: as-of YYYY-MM-DD | made YYYY-MM-DD HH:MM | cutoff YYYY-MM-DD | recent_up_to <run-key|none> | older_down_to <run-key|none|exhausted> | remaining <decisions>/<feedback>/<runs> | scanner <script|fallback|carry-forward>`
    - Optional 1-line health digest.
    - Ledger table: `item_id | kind | title | outcome | note` with canonical `kind` (`decision`, `feedback`, `candidate-principle`, `candidate-mechanism`) and canonical `outcome` (`observed`, `extended`, `reversed`, `adopted`, `applied`, `queued-check`, `queued-mechanism`, `retired`, `kept`, `rejected`, `defer`). When Stage 3 clusters or deduplicates multiple scanned items into one presented agenda item, every member gets its own ledger row with its canonical `item_id`, the shared outcome, and a cross-reference in `note` so no member resurfaces unreviewed on later runs. For `kept` and `applied`, `note` includes `violations=<n>`. For `defer` and `queued-*`, `note` preserves reasoning and optional `revisit YYYY-MM-DD`.
    - `Follow-up implementation items` list (or `none`).
    - `Record check:` line.
  - **Later answers:** when the user answers or revises an item from a previous retro in a follow-up turn:
    - If it is the **same session** that created that retro run record, re-read that session's own record immediately before editing, apply any newly approved learning-record writes, and update the ledger row in place.
    - If it is a **later session**, never edit a run record created by another session (`skills/record/SKILL.md` Invariant 1). Instead, apply any newly approved learning-record writes (re-reading each shared vault file first) and write a new `skill: retro` run record that carries forward the newest completed retro's `cutoff`, `recent_up_to`, `older_down_to`, and `remaining` counts verbatim with `scanner carry-forward`, containing only the newly answered or revised ledger rows and any resulting follow-up items.

- **R9: Write-side key alignment (`skills/record/SKILL.md`, `templates/run.md`, `templates/feedback.md`).**
  - Update `skills/record/SKILL.md` (Step 1 Draft) and `templates/run.md` (`## Learned` guidance) to specify the exact structured syntax `- candidate principle: <text>` and `- candidate mechanism: <text>`, with an optional `[project: <name>]` tag placed immediately after the colon for non-Luminary projects (`- candidate mechanism: [project: <name>] <text>`). Explicitly state that the prefix and optional `[project: <name>]` tag stay in English regardless of the configured `language`, while `<text>` is written in the configured `language`.
  - Update `templates/feedback.md` comment to add `applied` alongside `prose`, `check`, and `retired`.

- **R10: Repository wiring (`AGENTS.md`, `README.md`).**
  - Update `AGENTS.md` ("What Luminary is" local-readers sentence and "Skills" section) to note `retro` has a local read-only scanner script, note that `retro` may update another skill's policy note on explicit user approval when closing a feedback item, and add `retro` (`docs/changes/2027-01-02-retro-skill.md`) to the list of existing skills.
  - Update `README.md` practice overview and Layout table to list `skills/retro/SKILL.md`, `skills/retro/scan.py`, and `templates/retro-policy.md`.

- **R11: Automated offline tests (`tests/test_retro_scan.py`).**
  - Comprehensive stdlib `unittest` suite covering:
    - Policy parsing (English defaults and non-English localized decision labels and candidate/negation terms).
    - `decisions.md` parsing (single-line and multiline observations, fenced-code ignore, `overdue_date`, mixed event+date, pure `event_due`, `upcoming`, `no_due`, duplicate title disambiguation).
    - `feedback/` frontmatter parsing (inline and block `violations`, `applied`/`check`/`retired` suppression, `kept` resurfacing on new violations, `queued-check` resurfacing after `queued_revisit_days`, malformed frontmatter resilience).
    - `runs/` candidate extraction (structured prefixes, `[project: ...]` tag, legacy prose fallback with negation exclusion, `skill: retro` exclusion, health digest positive vs negative `recall miss` filtering).
    - Lossless watermark continuity (`first run` 7-day window, soft-cap non-advancement, `older_down_to` newest-first drain to `exhausted`, deferred item carry-forward, ordering by `made YYYY-MM-DD HH:MM`).
    - Cross-platform safety (POSIX/Windows-style relative keys using `/`, UTF-8 files, no POSIX-only imports/calls).
    - Contract checks: `skills/retro/SKILL.md` vs `.claude/skills/retro/SKILL.md` trigger parity, `.agents/skills/retro/SKILL.md` symlink resolution, `AGENTS.md`/`README.md`/`templates/` alignment, and zero user-specific leaks.

- **Metric:** overdue empty observations in `decisions.md` closed or explicitly extended per retro run (expected: steady reduction without unreviewed growth).
- **Metric:** `status: prose` feedback items resolved to `applied`, `check`, or `retired` or explicitly `kept`, with violation-triggered resurfacing of `kept` and `applied` (expected: zero silent drop of repeated violations).
- **Metric:** soft-cap overflow and legacy false-positive re-surfacing incidents across consecutive retro runs (expected: 0 orphaned runs, and 0 re-surfaced discarded noise from sealed runs).
- **Observation:** 30 days after merge, or after 3 `retro` runs, whichever comes first, the user's decision record gets the observed effect.

## Decisions

- **D1: Dedicated `retro` skill with a read-only Python scanner instead of pure prose or an external database.** Pure prose scanning degrades rapidly past 1,000 run files, while external memory DBs violate Luminary's markdown-first transparency and minimal-footprint principles. A zero-dependency read-only Python scanner keeps scanning sub-second and deterministic while leaving all judgment to the agent.
  - *Revisit when* a runtime without shell execution becomes the primary environment and the fallback search proves too slow.
- **D2: Lossless continuity via `skill: retro` run ledgers instead of a standalone mutable queue file.** A single mutable `retro-queue.md` or `index.md` creates multi-session write conflicts and duplicates state that already lives in `decisions.md`, `feedback/`, and `runs/`. Storing `recent_up_to`, `older_down_to`, and per-item outcomes in append-only retro run records preserves full continuity with zero write hotspots.
  - *Revisit when* scanning historical retro ledgers becomes slow (e.g., hundreds of retro runs) or users explicitly want a single editable queue note as in `work-intake`.
- **D3: Align the write side (`record` candidate prefix and `feedback` `status: applied`) in the same change.** Leaving future `## Learned` bullets unstructured and `feedback` without an absorbed-prose status would perpetuate false-positive filtering and status ambiguity on every future retro. The write-side change is small, strictly additive, and requires zero migration of existing vault records.
  - *Revisit when* agents fail to follow the candidate prefix consistently across 3 runs (in which case a check or lighter convention is evaluated).
- **D4: Allow `retro` to edit other skills' `<area>/policies/<skill>.md` notes on explicit user approval, while keeping repository code out of scope.** Many feedback rules belong in skill policies rather than `principles.md` (which must stay small). Editing vault policy notes directly on user approval closes skill-level feedback in one step (`status: applied`), whereas repository code/skill edits require branches, tests, and PRs and belong in separate sessions.
  - *Revisit when* direct cross-skill policy edits cause unintended drift or format errors in a skill's policy note.
- **D5: Defer `decisions.md` adoption entries for unimplemented mechanisms and checks until implementation ships.** Recording a mechanism adoption with an observation date before any change proposal or code exists causes false overdue alerts. Principles and policy updates take effect immediately and are recorded in `decisions.md` during retro; unimplemented mechanisms stay in the retro ledger and follow-up list until implemented.
  - *Revisit when* users lose track of approved-but-unimplemented mechanisms despite the 14-day `queued-*` reminder.
- **D6: Separate pure `event_due` decisions from the `overdue_date` batch cap and exclude `no_due`.** Mixing un-triggered event conditions or undated decisions into the fixed overdue cap would crowd out truly overdue date decisions on every retro. Returning `event_due` separately lets the agent promote only entries whose trigger event appears in recent runs.
  - *Revisit when* event-based decisions go unnoticed across 2 retro runs because triggers were missed.

## Risks

- **Scanner heuristic misses or over-matches legacy free-form `## Learned` bullets.** Mitigated by allowing policy-configured localized candidate and negation terms, having the agent filter false positives in Step 3, and adopting structured `- candidate principle:` / `- candidate mechanism:` prefixes for all future runs.
- **Concurrent edits to shared vault files while the user answers retro questions.** Mitigated by requiring immediate re-read before every write in Step 5 (`decisions.md`, `principles.md`, `feedback/<id>.md`, `<area>/policies/<skill>.md`), matching `skills/record/SKILL.md`.
- **Policy drift when `retro` edits another skill's policy note.** Mitigated by requiring explicit user approval before any edit, instructing the agent to follow that policy note's existing heading and table/list structure, and never editing repository skill procedures during retro.
- **Cross-platform path or encoding bugs in `scan.py`.** Mitigated by using `pathlib` with normalized POSIX-style run keys (`/`), explicit UTF-8 reads, zero POSIX-only APIs, and dedicated cross-platform unit tests.
- **Malformed frontmatter or non-standard `decisions.md` entries crash the scanner.** Mitigated by graceful per-file error recovery (emitting warnings in JSON output rather than aborting the scan) and testing malformed inputs explicitly.

## Verification

- `git diff --check HEAD`: passed with zero whitespace or conflict-marker issues.
- `python3 -B -m unittest discover -s tests -v`: 295 tests ran and passed (286 existing tests plus 9 unit and contract test suites in `tests/test_retro_scan.py` covering localized policy parsing, `decisions.md` classification and Unicode slug disambiguation, extended-date handling, `feedback/` frontmatter parsing and `kept`/`queued-check`/drift resurfacing, lossless `cutoff`/`recent_up_to`/`older_down_to` watermarks with same-day slug safety and interrupted-partial skip, CLI read-only invariance, trigger parity, `.agents/skills` symlink resolution, cross-platform safety, and zero user-specific leaks).
- Read-only smoke test of `skills/retro/scan.py` against a real multi-hundred-run localized vault completed in ~0.3s with zero warnings and zero disk writes.
- Implementation commits (by subject): `feat(retro): Add read-only scanner for learning records`, `feat(retro): Add retro skill procedure, adapter, and policy template`, `feat(record): Align candidate prefixes, applied status, and wiring`, `test(retro): Add offline unit and contract tests for retro`.
- Not yet verified in the repository: a full interactive `retro` session writing live user decisions to `<area>/decisions.md`, `<area>/principles.md`, `<area>/feedback/`, and `<area>/policies/<skill>.md`, which runs outside the repository against the user's vault after adoption.

## References

- Change proposal format: <https://github.com/josephjang/change-proposal>
- `docs/2027-01-01-work-automation-vision.md`: vision note whose `Reflect` stage and design principles (Principles 4, 5, 7, 9) frame this skill.
- `docs/superpowers/specs/2027-01-02-close-learning-loop-design.md`: approved design specification from brainstorming and builder review.
- `docs/changes/2026-11-23-record-skill.md`: write-time safety checks (`record`) aligned with and reused by `retro`.
- `docs/changes/2026-12-31-work-intake-skill.md` and `docs/changes/2027-01-01-context-prune-skill.md`: peer Luminary skills establishing policy, adapter, ledger, and contract-test conventions.
