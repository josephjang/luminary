# Design: Closing Luminary's Learning Loop (`retro` Skill + Scanner + Write-Side Key Alignment)

Date: 2027-01-02
Status: Ready for user approval (builder check incorporated)

## 1. Intent and the Why

Luminary records every task in `<area>/runs/`, every user correction in `<area>/feedback/`, and every system decision with an expected effect and observation date in `<area>/decisions.md`. Today only the recording half (`skills/record/SKILL.md`) exists. As records accumulate into the hundreds or thousands:

- Overdue decision observations in `decisions.md` stay empty, so adopted mechanisms and principles are never evaluated or reversed.
- Feedback notes stay in `status: prose` indefinitely. Because sessions only load `self.md` and `principles.md` at startup, unabsorbed feedback rules are silently missed and repeat as recall misses.
- Candidate principles and candidate mechanisms are scattered across free-form `## Learned` prose in run records, mixed with project-specific ideas, with no way to gather or resume them.

The user's goal is not to create a heavy recurring governance chore—current day-to-day pain is low, and the concern is preventive. The user wants a lightweight, on-demand way to keep accumulated learning deliberations organized so that whenever they choose to review them, prior context and open items are cleanly ready and they can pick up thinking right where they left off.

### Alignment with the Work Automation Vision

Compared with `docs/2027-01-01-work-automation-vision.md`, this design implements the **process-and-rules side of the `Reflect` stage** ("corrects the rules and the delegation on the basis of the record"). It follows the vision's design principles:

- **Principle 4 & 5 (Record-driven change; answers serve later work):** Decisions and feedback are surfaced with their evidence and preserved in the retro ledger so settled or deferred questions are not asked from scratch again.
- **Principle 7 (Context-bearing questions):** Each agenda item carries its situation, evidence, options, and an agent recommendation.
- **Principle 9 (Connect origins, do not replace them):** `decisions.md`, `principles.md`, `feedback/`, and `runs/` remain the single sources of truth. No duplicate mutable queue file is created.

## 2. Goals, Non-Goals, and Anti-Goals

### Goals

- Provide an on-demand `retro` skill that runs only when the user invokes it.
- Surface a bounded, prioritized agenda from three sources:
  1. Overdue and due empty observations in `<area>/decisions.md`.
  2. `status: prose` notes in `<area>/feedback/` (prioritizing repeated violations, new items since the last retro, and a small bounded batch of older unreviewed items).
  3. Candidate principles and mechanisms from `<area>/runs/` `## Learned` (new runs since the last retro plus a bounded older catch-up batch).
- Preserve continuity across retro runs via the retro run record's ledger: deferred items return on the next retro with their prior reasoning, deferral reason, and any new evidence gathered since.
- Close user decisions directly inside the vault's learning records (`decisions.md`, `principles.md`, `feedback/`, `<area>/policies/<skill>.md` on user approval, and the retro ledger) during the retro session, while handing off accepted repository implementation work (code, scripts, checks, skill procedures) as a clean follow-up list.
- Align the write side (`skills/record/SKILL.md`, `templates/run.md`, `templates/feedback.md`) with minimal, backward-compatible keys so future candidates and closed feedback items are unambiguous without breaking existing vault files.

### Non-Goals

- Implementing code, scripts, checks, hooks, or new skills during a retro session. Accepted implementation work is recorded and handed off to a separate session or `work-intake`.
- Editing or distilling user context notes under `context` (such as summarizing long `## Timeline` sections or splitting area notes).
- Running automatically on a schedule, via background daemons, or interrupting normal task sessions.
- Tracking ongoing operational tasks (the "stopped work" half of `Reflect` belongs to task tracking, not this skill).
- Introducing external databases, vector stores, embeddings, or a standalone mutable backlog/index file in the vault.

### Anti-Goals

- Overwhelming the user with hundreds of historical items on the first run.
- Creating recurring upkeep overhead when day-to-day pain is low.
- Introducing concurrent-write hotspots in the vault (violating multi-session safety).
- Putting user-specific language strings, personal paths, or personal rules into the repository.
- Breaking cross-platform compatibility (Linux, macOS, Windows).

## 3. Constraints

- **Repository vs. vault separation:** All procedures, templates, and scripts in the repository must be general-purpose and written in English. User-specific localized field labels (for `decisions.md`), batch limits, and data live in `<area>/policies/retro.md` and the vault.
- **Multi-session write safety:** Other sessions write to the vault concurrently. No standalone mutable queue/index file is introduced; retro state lives only in append-only run records (`skill: retro`). Every edit to a shared note (`decisions.md`, `principles.md`, `feedback/<id>.md`, `<area>/policies/<skill>.md`) must re-read the file immediately before editing.
- **Zero external dependencies & cross-platform:** The scanner script must use Python 3 standard library only, read files with explicit UTF-8 encoding, and avoid POSIX-only APIs (such as `os.getuid`).
- **Fallback without shell:** When a runtime cannot run the Python scanner, the procedure must still work via file search tools over the same bounded window.
- **Repository governance:** Implementation must include a formal change proposal at `docs/changes/YYYY-MM-DD-retro-skill.md` written before or with the implementation, compared against `docs/2027-01-01-work-automation-vision.md`.

## 4. Approaches Considered

Two weak alternatives were dropped early: external memory databases/daemons (high operational cost, breaks markdown-first transparency) and a standalone mutable `retro-queue.md` / `index.md` file in the vault (creates concurrent-write conflicts and duplicates source-of-truth state).

Three viable approaches remained:

1. **Approach 1: Retro skill + read-only Python scanner (leave `record` and templates unchanged).**
   - *Trade-off:* Lowest blast radius on daily `record` runs and fast, accurate scanning over 1,000+ runs. However, future `## Learned` candidates remain free-form prose with ongoing false-positive noise, and `feedback/` has no clean file-level status separating "absorbed into a principle/policy" from "discarded/retired".
2. **Approach 2: Pure-procedure skill only (no Python script).**
   - *Trade-off:* Zero code or cross-platform test maintenance in the repo. However, scanning 1,000+ run files, ~200 feedback files, and a 1,000+ line `decisions.md` via ad-hoc grep/read tools is slow, token-heavy, error-prone on multiline entries, and degrades as records grow.
3. **Approach 3 (Selected): Retro skill + read-only Python scanner + minimal write-side key alignment.**
   - *Trade-off:* Combines fast deterministic scanning with a tiny, backward-compatible alignment on the write side (`record` candidate prefix + `feedback` `applied` status). Slightly wider diff than Approach 1 because it touches `skills/record/SKILL.md` and two templates, but honors designing the write side and read side with the same key and removes structural ambiguity for all future runs.

**Decision:** The user selected **Approach 3**.

## 5. Architecture and Design Decisions

### 5.1 Write-Side Alignment (Minimal & Backward-Compatible)

1. **Candidate line convention in `skills/record/SKILL.md` and `templates/run.md`:**
   - When a run records a candidate in `## Learned`, start the bullet with `- candidate principle: ` or `- candidate mechanism: ` (optionally prefixed or tagged with `[project: <name>]` when the candidate applies to a specific external project rather than Luminary itself; non-candidate reflections simply do not start with `- candidate `).
   - Existing run records with free-form prose are never migrated; the scanner reads them via fallback heuristics.
2. **Feedback lifecycle status in `templates/feedback.md`:**
   - Add `applied` to the allowed `status` values:
     - `prose`: unabsorbed rule living only in `feedback/`.
     - `applied`: rule absorbed into `principles.md`, `AGENTS.md`, a skill procedure, or a policy note (not enforced by code; link the destination in `Origin` or `Rule`).
     - `check`: rule enforced by a deterministic mechanism (`check` holds its id/path).
     - `retired`: rule superseded, no longer relevant, or rejected.
   - All existing `prose`, `check`, and `retired` files remain valid as-is.

### 5.2 Skill Structure and Naming

- **Skill name (builder/designer call, user may override):** `retro`.
- **Files in repository:**
  - `skills/retro/SKILL.md`: runtime-independent procedure.
  - `skills/retro/scan.py`: read-only Python 3 stdlib scanner.
  - `.claude/skills/retro/SKILL.md`: thin Claude Code runtime adapter (description's "when to use" sentence synchronized with `skills/retro/SKILL.md`).
  - `templates/retro-policy.md`: policy template for `<area>/policies/retro.md`.
  - `tests/test_retro_scan.py`: offline `unittest` suite.
  - Updates to `skills/record/SKILL.md`, `templates/run.md`, `templates/feedback.md`, and `AGENTS.md`.
  - Formal change proposal `docs/changes/YYYY-MM-DD-retro-skill.md`.

### 5.3 Policy Template (`templates/retro-policy.md`)

Keeps headings and setting names in English and user values in the user's configured language. The scanner accepts only the setting names of the template and warns about any other:

- `## Decision fields`: configures how `scan.py` parses `<area>/decisions.md` in any configured language:
  - Entry heading prefix (default `### `).
  - Due-date field label (default `Observation date:`; users writing notes in another language set their localized field label here).
  - Observed-effect field label (default `Observed:`; users writing notes in another language set their localized field label here).
  - Empty observation markers (default `(empty)`, `-`, `none`, `pending`; users may add their own localized empty markers).
- `## Batch limits`: caps and windows per retro run so sessions stay light:
  - Initial recent window on the very first retro run (default `7` days; *designer call*).
  - Overdue decisions per run (default `5`).
  - Older unreviewed `prose` feedback per run (default `5`).
  - Older unreviewed runs for backlog catch-up per run (default `20`).
  - Soft cap on total items asked per run (default `10`; excess stays unreviewed for the next run).
  - Revisit window for unshipped `queued-check` / `queued-mechanism` items (default `14` days; *designer call*).
- `## Project candidates`: how non-Luminary project candidates found in `## Learned` are handled (`separate` default: listed briefly as informational notes outside the decision agenda; or `omit`).
- `## Health digest`: `on` (default) or `off` to include a 1-line summary of `Record check:` omissions and positive `recall miss` counts since the last retro.

### 5.4 Read-Only Scanner (`skills/retro/scan.py`)

`scan.py` performs zero writes and returns structured JSON (plus optional human-readable text) given `--area`, `--as-of YYYY-MM-DD`, and `--policy`:

1. **Previous retro state and lossless watermarks (*designer call*):**
   - Scans `<area>/runs/**/*.md` for `skill: retro` (quoted or unquoted).
   - Orders completed retro runs by `made YYYY-MM-DD HH:MM` in the `retro:` metadata line (falling back to frontmatter `date` + filename).
   - Extracts:
     - `recent_up_to` (exact `<YYYY-MM-DD>/<filename>` watermark of the newest recent run actually inspected and dated more than 3 days before `as_of`, since records of the last 3 days may still arrive late; a record that arrives behind the watermark after that is not picked up; on the very first retro run with no prior `skill: retro` record, the initial recent window starts `initial_recent_days` before `as_of`, default `7` days).
     - `older_down_to` (exact `<YYYY-MM-DD>/<filename>` watermark of the oldest historical run inspected so far; older runs drain **newest-first** backward from the initial cutoff so recent history is surfaced before ancient records).
     - **Soft-cap overflow & legacy noise rule:** `recent_up_to` and `older_down_to` advance only across runs *actually inspected* in the retro run. Any run truncated before inspection because of the soft cap stays outside the watermark and is never orphaned. The scanner gives with each returned run the watermark to record when the review stops there, so the agent copies a value and computes none. Conversely, legacy prose noise discarded by the agent inside inspected runs needs no individual ledger rows because the watermark advances past those inspected runs.
     - **Ledger item state map:** For every `item_id` appearing across prior retro ledgers, retains its newest row (`outcome`, `note`, `last_run`, `as_of`).
     - `deferred_items`: items whose latest outcome is `defer` and whose revisit date, if any, has come, plus any `queued-check` / `queued-mechanism` items whose revisit date has come or, without one, whose revisit window (default `14` days) has elapsed, while the underlying item remains unclosed. A decision among them carries its current due text and date, since its deadline may have moved after the deferral. A decision or feedback row whose entry was deleted or renamed is left out with a warning, unless its source could not be read.
2. **Decisions (`<area>/decisions.md`) (*classification rules: designer call*):**
   - Splits entries by the configured heading prefix; parses due text and single-line or multiline observed-effect blocks.
   - Classifies empty-observation entries, taking the due date only from the text before any parenthetical or semicolon note, or from the whole due text when nothing comes before the note:
     - `overdue_date`: due text contains an ISO date `<= as_of` (including mixed `"event or by YYYY-MM-DD"` entries whose date has passed).
     - `event_due`: due text has a non-empty event condition and no overdue ISO date (including mixed `"event or by YYYY-MM-DD"` entries whose date is still in the future).
     - `upcoming`: due text has only a future ISO date `> as_of`.
     - `no_due`: due text is empty or marked none (excluded from the retro agenda).
   - Treats an entry whose latest outcome is `reversed` as closed.
   - Lists an entry currently `defer` only among `deferred_items`, never in `overdue_date` or `event_due`, and hides it while its revisit date is still in the future (unless `--include-deferred` is passed).
   - Returns up to the policy's batch limit of `overdue_date` entries (oldest due first), plus the separate `event_due` list (so pure event-triggered entries do not blindly consume the `overdue_date` batch cap) and remaining counts.
3. **Feedback (`<area>/feedback/*.md`) (*state-without-cursor and resurfacing rules: designer call*):**
   - Parses YAML frontmatter without third-party packages (`id`, `date`, `domains`, `target`, `rule`, `status`, `check`, `violations`).
   - Does not rely on a separate feedback cursor; open state is derived directly from each file's `status` plus the latest retro ledger row for `fb:<id>`:
     - `check`, `retired`: closed; never surfaced.
     - `applied`: closed **unless** `len(violations)` is now strictly greater than the count recorded when the rule was absorbed (stored in `note`, e.g., `violations=1`), in which case it resurfaces as `kept` does, since nothing enforces an absorbed rule. Without a recorded count it stays closed.
     - `prose` with latest outcome `kept`: suppressed **unless** `len(violations)` is now strictly greater than the count recorded when `kept` was decided (stored in `note`, e.g., `violations=1`), in which case it resurfaces automatically.
     - `prose` with latest outcome `queued-check` (and `check: none`): suppressed until its revisit date or, without one, until the revisit window (default `14` days) elapses, then resurfaced as a reminder so abandoned follow-up checks are not silently lost.
     - `prose` with latest outcome `defer`: suppressed until its revisit date/condition is met.
   - Returns three buckets for remaining open `status == prose` items:
     - `repeated_prose`: `len(violations) >= 2` (always prioritized).
     - `recent_prose`: created since the last retro (`date >= last_retro_date`, excluding items that already have a ledger row).
     - `older_prose_batch`: bounded batch of older unreviewed `prose` items (`len(violations) == 1` first, then oldest-first so the backlog drains steadily).
4. **Runs (`<area>/runs/**/*.md`):**
   - **Recent increment:** runs chronologically after `recent_up_to` (excluding `skill: retro` runs). Extracts structured `- candidate principle:` / `- candidate mechanism:` bullets directly, except one whose text is only an empty marker such as `none`, which is no candidate; every other bullet of the same section goes through legacy extraction using configurable candidate/negation terms (with English defaults such as `"not a candidate"` and optional localized terms in the policy). Returns whole runs oldest-first until they hold 50 open candidates (always at least one run with candidates), counts the runs left for a later scan, and suggests `recent_up_to` only from the returned runs.
   - **Older catch-up batch:** up to the policy's older-runs cap, scanning newest-first backward from `older_down_to` (or from the initial recent cutoff on the first retro).
   - **Health digest counts:** counts runs in the whole recent increment, including those left for a later scan, missing `Record check:` and runs with positive `recall miss` entries in `## Corrections` (filtering out negative phrases like `recall miss: none`).

### 5.5 Retro Procedure (`skills/retro/SKILL.md`)

1. **Preconditions:** Configuration, `self.md`, and `principles.md` read; `<area>/policies/retro.md` exists (otherwise stop with `outcome: blocked` and point to `templates/retro-policy.md`, matching `work-intake`).
2. **Scan:** Run `python3 skills/retro/scan.py ... --json`. If shell execution is unavailable or fails, fall back to file search tools over the same bounded window and record `scanner: fallback` in the metadata line.
3. **Synthesize & Filter (Agent judgment):**
   - Review carried-forward `defer` items whose revisit date/condition is met (or that gained new evidence since `last_run`), summarizing previous context + what changed.
   - Filter remaining false positives from legacy prose candidates; merge duplicate/related candidates or feedback rules into single decision items; separate non-Luminary project candidates per policy.
   - For each `overdue_date` decision in the batch, read the referenced `runs/` and `feedback/` evidence to draft a concise proposed observation text (or propose deadline extension / reversal). For `event_due` entries, check whether recent runs indicate the trigger event has already occurred and promote only triggered ones into the decision agenda (*designer call*).
   - Assemble a compact numbered agenda within the policy soft cap, ordered:
     1. Ready deferred items and elapsed `queued-*` reminders (continuity first)
     2. Overdue (and triggered `event_due`) decision observations
     3. Repeated / recent / older-batch `prose` feedback
     4. Candidate principles and mechanisms
   - Keep informational output (1-line health digest, remaining backlog counts, separated project ideas) clearly outside the decision questions.
4. **Present & Decide:**
   - Show the numbered agenda with concise basis, options, and an agent recommendation for each item.
   - Ask for decisions via the runtime's question tool (or accept chat replies when no question tool exists).
   - Partial answers are first-class: any item the user skips, pauses on, or explicitly defers is recorded as `defer` with its current reasoning and optional revisit date/condition so the next retro picks it up without losing context.
5. **Close Learning Records (User-approved writes only):**
   - Re-read every target file immediately before editing:
     - `decisions.md`: fill in confirmed observations, extend deadlines with reason, append reversals, and append adoption entries for **immediately effective adoptions** (adopted principles in `principles.md`, and policy changes that warrant a decision entry). Approved **unimplemented** mechanisms and checks (`queued-check` / `queued-mechanism`) do **not** get a `decisions.md` adoption entry during retro; their adoption entry (with expected effect and observation date) is written when the implementation session ships them, so observation clocks do not start before code exists (*designer call*).
     - `principles.md`: add adopted principle (situation, scope, refutation condition, source records) or candidate principle on user decision.
     - `<area>/policies/<skill>.md` *(user decision)*: on user approval, directly apply skill-specific rules derived from `feedback/` to the corresponding skill's policy note in the vault (re-reading immediately before editing), and close the source feedback note as `status: applied` in the same step.
     - `feedback/<id>.md`: update `status` to `applied` / `check` / `retired` and note the target/reason. When the user chooses `kept` or `queued-check`, keep `status: prose` (or set it back from `applied`) and record the outcome and current violation count or revisit trigger in the retro ledger. Record the current violation count for `applied` too.
   - Do not modify repository code, scripts, or skill procedures (`skills/`, `.claude/`, `AGENTS.md`) during the retro. Emit any accepted repository implementation work (converting a feedback rule into a deterministic check, modifying a skill procedure, or building a new mechanism) under a **"Follow-up implementation items"** section so it can be executed in a separate session or fed into `work-intake`.
6. **Record & Ledger:**
   - Write a standard run record (`skill: retro`) following `skills/record/SKILL.md`.
   - Result includes:
     - Metadata line: `retro: as-of YYYY-MM-DD | made YYYY-MM-DD HH:MM | recent_up_to <run-key> | older_down_to <run-key|none> | remaining <decisions>/<feedback>/<runs> | scanner <script|fallback>`
     - Optional 1-line health digest.
     - Ledger table: `item_id | kind | title | outcome | note`
       - `kind`: `decision`, `feedback`, `candidate-principle`, `candidate-mechanism`
       - `outcome`: `observed`, `extended`, `reversed`, `adopted`, `applied`, `queued-check`, `queued-mechanism`, `retired`, `kept`, `rejected`, `defer`
       - `note`: destination link, `violations=<n>` (for `kept` and `applied`), revisit trigger (`revisit YYYY-MM-DD` or condition for `defer` / `queued-*`), or reason.
     - Follow-up implementation items list (or `none`).
     - `Record check:` line.
   - **Later answers:** Just like `work-intake`, if the user answers or revises an item from a recent retro in a follow-up turn, apply the learning-record write and update that ledger row without re-running a full scan.

## 6. What Is Left to the Builder

- Exact CLI flags, argument defaults, and JSON schema field names of `skills/retro/scan.py`.
- Exact legacy prose candidate regexes and multilingual negation-phrase filters in `scan.py`.
- Exact question-tool pagination/grouping strategy when an agenda has more than 4 items (following `work-intake`'s precedent).
- Exact item ID canonicalization scheme (e.g., `dec:<date>-<slug>`, `fb:<id>`, `cand:<run-slug>#<n>`) so ledger rows match deterministically across runs.
- Exact prose of `skills/retro/SKILL.md`, `.claude/skills/retro/SKILL.md`, `templates/retro-policy.md`, and `docs/changes/YYYY-MM-DD-retro-skill.md`.
- Comprehensive offline `unittest` cases in `tests/test_retro_scan.py` (including Windows path handling, English and non-English localized `decisions.md` fixtures, multiline observations, malformed frontmatter resilience, and deferred-item carry-forward).
