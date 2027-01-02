---
name: retro
description: Review accumulated Luminary learning records on demand and close user decisions cleanly. Scans overdue decision observations in decisions.md, open prose rules in feedback/, candidate principles and mechanisms in runs/, and deferred or queued items from earlier retro ledgers; presents a bounded agenda with evidence and recommendations; applies approved updates directly to vault learning records (including other skills' policy notes) while handing off repository code work; and records lossless continuity watermarks in the retro run ledger. Use when the user asks to run a retro, review accumulated learning records, check overdue decision observations, triage open feedback rules, or review candidate principles and mechanisms. Also use when the user answers or revises an item from an earlier retro.
requires: file tools that can read and write under the configured notes, a search over them, and a shell with Python 3 for skills/retro/scan.py (with file-search fallback when shell is unavailable). A question tool is used when present (see "Without a question tool").
---
# retro: review and close accumulated learning records

This is the procedure. It is the same for every user and names no runtime, person, language-specific vault label, or personal rule. The user's settings for this skill are in `<area>/policies/retro.md`, started from `templates/retro-policy.md`. Continuity state lives in completed `skill: retro` run records under `<area>/runs/`. The reasons behind this shape are in `docs/changes/2027-01-02-retro-skill.md`.

A `retro` run implements the process-and-rules half of the `Reflect` stage (`docs/2027-01-01-work-automation-vision.md`). It runs only on demand when the user asks. It has six stages: preconditions, scan, synthesize and filter, present and decide, close learning records, and record. Stop at the first precondition that fails and state which one.

When the user answers or revises an item from a previous retro, go straight to "Later answers".

## Vocabulary

- **As-of date**: the date the request gives, else today in the user's time zone. Overdue deadlines and revisit windows are counted from it.
- **Cutoff (`cutoff`)**: the ISO date anchoring the boundary between recent and older run records. Set on the first retro to `as-of` minus `initial_recent_days` (default `7`) and carried forward verbatim in every later retro's `retro:` metadata line.
- **Watermarks (`recent_up_to`, `older_down_to`)**: lossless run keys (`YYYY/YYYY-MM-DD-<slug>.md` relative to `<area>/runs/`) recording the exact runs actually inspected.
  - `recent_up_to` seals only inspected recent runs dated more than 3 days before the as-of date (`none` if none). Runs of the last 3 days (the as-of date and the 3 days before it) stay open, so a record written later, or synced late from another machine, is not skipped when its key sorts earlier. Open runs come back at the next retro without the candidates that already have a ledger row. A record that arrives later than that, with a key before `recent_up_to`, is not picked up. The watermark never moves back: when no newer run may be sealed, keep its previous value.
  - `older_down_to` tracks the oldest historical run (`date < cutoff`) inspected so far (`none` before any older batch is inspected, `exhausted` once all historical runs have been inspected). Older runs drain newest-first backward from `cutoff`.
- **Item ID (`item_id`)**: canonical identifier shared between `skills/retro/scan.py` and ledger rows:
  - `dec:<YYYY-MM-DD>-<unicode-slug>` (or `dec:undated-<slug>`, disambiguated with `#<n>`) for `<area>/decisions.md` entries.
  - `fb:<id>` for `<area>/feedback/<id>.md` notes.
  - `cand:<run-stem>#<n>` for candidate principles or mechanisms extracted from `<area>/runs/`, where `n` is the bullet's 1-based position among all bullets of the run's `## Learned` section.
- **Kind**: `decision`, `feedback`, `candidate-principle`, or `candidate-mechanism`.
- **Outcome**:
  - For `decision`: `observed`, `extended`, `reversed`, `defer`.
  - For `feedback`: `applied` (the rule stands at its destination: `principles.md`, `AGENTS.md`, a skill procedure, or `<area>/policies/<skill>.md`; for `AGENTS.md` or a procedure, only after the edit has shipped; resurfaces when `violations` grows after that), `check` (enforced by a deterministic mechanism whose check ID already exists), `queued-check` (approved repository work for this rule, either a deterministic check or an edit to `AGENTS.md` or a skill procedure, to be done in a follow-up session; file stays `status: prose`, and `note` says which work it is), `retired`, `kept` (remains `status: prose`; resurfaces automatically if `violations` grows), `defer`.
  - For `candidate-principle` / `candidate-mechanism`: `adopted`, `queued-mechanism` (approved mechanism to build in a follow-up session), `rejected`, `retired`, `defer`.

## Preconditions

A run that stops here says why, writes a run record with `skill: retro` and `outcome: blocked`, and leaves no agenda and no retro ledger.

1. The configuration (`luminary.local.toml`, or main checkout's in a linked worktree), `<area>/self.md`, and `<area>/principles.md` (if present) have been read. Routine `context` path recall (`AGENTS.md`, "Every session" step 4) is skipped so retro runs stay focused on `<area>` learning records.
2. The policy note exists at `<area>/policies/retro.md`. If not, stop, say it is missing, and point to `templates/retro-policy.md`.

## 1. Scan

1. Determine the as-of date and the local timestamp (`made YYYY-MM-DD HH:MM` in the user's time zone).
2. Run the read-only scanner:
   `python3 skills/retro/scan.py --area '<area-abs-path>' --as-of <YYYY-MM-DD> --policy '<area-abs-path>/policies/retro.md' --json`
   Keep the paths in single quotes (escaping any `'` as `'\''`) so shell characters in folder names cannot expand. Add `--include-deferred` when the user explicitly asks to see all deferred or queued items regardless of revisit date.
3. Read the JSON output: `watermarks`, `continuity_items`, `decisions`, `feedback`, `runs`, `health_digest`, and `warnings`. Recent runs are returned in bounded whole-run batches of up to 50 open candidates (always at least one run with candidates), with any remainder counted in `runs.remaining_recent_runs`. Never ignore `warnings` (such as a feedback file/ledger status mismatch or an invalid due date in a decision); surface them briefly when relevant.

### Fallback without shell

When shell execution is unavailable or `scan.py` fails to run, do not abort:

1. Find the newest non-blocked/non-cancelled `skill: retro` run record carrying a valid `retro:` metadata line to read `cutoff`, `recent_up_to`, and `older_down_to`. Then search every non-blocked/non-cancelled `skill: retro` run record, not only that one, for ledger rows, and keep the newest row per `item_id`, by `made`: a record holds only the rows its own run presented or changed.
2. Apply those rows, with the outcomes as the Vocabulary defines them, to everything the next steps collect, before any batch limit counts it:
   - Skip an item whose row is closed (`adopted`, `rejected`, `retired`, `reversed`). Judge an `observed` or `extended` decision by its entry as it now stands.
   - Skip a `kept` or `applied` feedback note unless it lists more `violations` than its row recorded. When the row gives no count, a `kept` note returns with 2 or more, and an `applied` one stays closed. A file with `status: applied` whose newest row is `defer` or `queued-*` is open, not closed, when it lists more `violations` than its newest `applied` row recorded.
   - Hide a `defer` item until its `revisit` date, and a `queued-*` item until its `revisit` date or, without one, until `queued_revisit_days` have passed since its row. Then list it as a continuity item with the row's `note`, also when no later step collects it, unless its source is closed by now; if a due decision or feedback row's source entry was deleted or renamed (and the source file was readable), leave it out and emit a warning. A `defer` row without a date is ready at every run, and nothing is hidden when the user asked for all deferred or queued items.
   - Whatever the rules above say, list a feedback file that is still `status: prose` although its row says `applied`, `retired` or `check`, and name the mismatch.
3. Read `<area>/decisions.md` and collect up to the policy's `overdue_decisions` empty-observation entries with due dates `<= as-of`. Collect as well, outside that limit, the empty-observation entries whose due text names an event and no date that has passed; they are the `event_due` entries that Stage 2 checks.
4. Search `<area>/feedback/` for `status: prose` files, prioritizing `violations` with 2 or more entries, recent files, and up to `older_feedback` older files. Search it also for `status: applied` files that have a ledger row and list `violations`, so step 2 can compare the count.
5. Search recent `<area>/runs/` since `recent_up_to` (or `initial_recent_days`) for `- candidate principle:` / `- candidate mechanism:` and legacy candidate terms.
6. Unless `older_down_to` is `exhausted`, read up to `older_runs` runs dated before `cutoff` for the same candidates, newest first, starting just before `older_down_to` (or at `cutoff` when it is `none`). Set `older_down_to` to the oldest run read, or to `exhausted` when no earlier run is left.
7. When the policy's `## Health digest` is `on`, count over the recent runs of step 5, without `skill: retro` runs: the runs, those without a `Record check:` line in `## Result`, and those whose `## Corrections` names a recall miss.
8. Record `scanner fallback` in the `retro:` metadata line and note the fallback in the answer, naming every part of these steps that could not be done.

## 2. Synthesize and Filter

Work strictly in memory before asking the user; make no edits yet.

1. **Continuity items (`continuity_items`)**: review every ready `defer` item and elapsed `queued-check` / `queued-mechanism` reminder. Summarize the prior reasoning from `note` and note any new evidence since its `run_key`. For a deferred decision, also show its current `due_text` and `effective_due_date` from `continuity_items`, since the deadline may have moved since the deferral. For an elapsed `queued-mechanism`, check `<area>/decisions.md` and recent runs for whether the mechanism has shipped. Propose a shipped one for `adopted` only together with its adoption entry in `<area>/decisions.md`: when the entry exists, name it; when the mechanism shipped without one, draft the missing entry (the record of the need, the expected effect, and the observation date) and put it in the same agenda item. For an elapsed `queued-check`, check whether the work its `note` names has shipped: propose `check` when the check exists, naming its id, or `applied` when the rule stands in `AGENTS.md` or the skill procedure, naming the place. When it has not shipped, propose to keep it `queued-check`, or `retired` when the user no longer wants the rule.
2. **Decisions (`decisions.overdue_date`, `decisions.event_due`)**:
   - For each `overdue_date` entry in the batch, read the run records and feedback notes it cites or relates to, and draft a concise proposed observed effect (`Observed` / localized equivalent), or recommend extending the deadline or reversing the decision.
   - For `event_due` entries, inspect recent runs to see whether any entry's trigger event has already occurred; promote only triggered entries into the decision agenda. Never include `no_due` entries.
3. **Feedback (`feedback.repeated_prose`, `recent_prose`, `older_prose_batch`)**:
   - Read each selected feedback file in full to understand its rule, origin, and violations.
   - Group closely related feedback notes into one agenda item when they require a single decision, keeping every member's `item_id` tracked.
   - An item with `status: applied` was absorbed and then broken again (`resurfaced_reason`, `previous_violations_count`). Check the rule at its destination and the new violations, and propose `queued-check`, a clearer rule at the destination (`applied` again), `kept`, `retired`, or `defer`.
   - Propose a concrete disposition for each: `applied` (naming the exact destination: `principles.md` or `<area>/policies/<skill>.md`), `queued-check` (naming the check to build, or the edit to `AGENTS.md` or a skill procedure to make, in a follow-up session), `kept`, `retired`, or `defer`.
   - Before proposing `<area>/policies/<skill>.md` as the destination, read `skills/<skill>/SKILL.md` and that skill's policy template (`templates/<skill>-policy.md`), and name the section which that procedure reads for such a rule. When no section it reads can hold the rule, propose another disposition, such as `queued-check` for the procedure change that would make room for it. Reading repository files is allowed; the repository boundary in Stage 4 forbids only edits.
4. **Candidates (`runs.recent_runs_with_candidates`, `older_runs_with_candidates`)**:
   - Discard legacy free-form false positives (statements that are not actual candidates). Discarded noise inside inspected runs needs no ledger rows because the run watermarks advance past inspected runs; noise in a run of the last 3 days may come back until that run is sealed, and is discarded again.
   - For any retained candidate with `structured: false`, treat the scanner's `kind` as a heuristic guess (it checks only the English word `principle`) and set `candidate-principle` or `candidate-mechanism` from the bullet's actual text before presenting it, recording that final `kind` in the ledger.
   - Separate non-Luminary project candidates (explicit `[project: <name>]` tag or clearly targeting another project) according to policy `## Project candidates` (`separate` informational list vs `omit`).
   - Cluster duplicate or recurring Luminary candidates across runs, keeping every member's `item_id` tracked.
5. **Apply `agenda_soft_cap` atomically**:
   - Order agenda items: (1) ready deferred items and elapsed `queued-*` reminders, (2) overdue and triggered `event_due` decisions, (3) repeated, resurfaced/recent, and older-batch `prose` feedback, (4) Luminary candidate principles and mechanisms.
   - Cap the presented decision agenda at the policy's `agenda_soft_cap` (default `10`).
   - When truncating recent or older runs for the soft cap, take the runs in the order the scanner lists them, and include or defer each run **atomically as a whole** (never split a run's candidates across watermarks).
   - Copy the final `recent_up_to` and `older_down_to` from the scanner; never compute them. Decide for `recent_runs_with_candidates` and `older_runs_with_candidates` separately:
     - every listed run was inspected, or none is listed: `watermarks.suggested_recent_up_to` / `watermarks.suggested_older_down_to`;
     - the soft cap ended the list earlier: the `watermark_if_last` of the last run inspected;
     - runs are listed but none was inspected: `watermarks.previous_recent_up_to` / `watermarks.previous_older_down_to`.
   - After a fallback scan, which gives no such values, set them by the definitions in the Vocabulary, from the runs actually inspected.

## 3. Present and Decide

1. Present the numbered decision agenda concisely in the configured language. Each item states:
   - its number, `kind`, title, and `item_id`;
   - concise evidence/situation (and prior context if carried forward);
   - concrete options and an agent recommendation (clearly marked as a proposal).
2. Show informational lines separately outside the questions:
   - 1-line health digest (when policy `## Health digest` is `on`);
   - remaining backlog counts (`decisions` / `feedback` / `runs`, where `<runs>` is `runs.remaining_recent_runs` plus `runs.remaining_older_runs` plus any runs cut for the soft cap);
   - separated non-Luminary project notes (when policy `## Project candidates` is `separate` and any exist);
   - any scanner reconciliation warnings.
3. Ask for the user's decisions using the runtime's question tool:
   - Up to 4 agenda items: one self-contained question per item in one call, with the recommended option first.
   - More than 4 agenda items: group cleanly into sequential calls (at most 4 questions per call) or one numbered decision prompt accepting per-item answers (`defer` for any omitted item).
4. Partial answers are first-class: if the user answers some items and pauses or skips the rest, record unanswered items as `defer` with their context so the next retro resumes seamlessly.

### Without a question tool

When the runtime has no interactive question tool (or nobody is present to answer):

- Present the numbered agenda and informational lines in chat text.
- Write no learning-record edits yet (skip Stage 4).
- Write the `skill: retro` run record with `outcome: partial`, recording every presented item as `defer` with its context and proposed options, and keeping the scan's `cutoff` and the `recent_up_to` and `older_down_to` of Stage 2.
- Handle the user's subsequent chat replies through "Later answers".

## 4. Close Learning Records

Apply **only** what the user explicitly approved. Re-read every shared vault file immediately before editing it (`AGENTS.md`, "Every session" step 6).

- **`<area>/decisions.md`**:
  - `observed`: fill the observed-effect section with the confirmed text.
  - `extended`: replace the due line's primary ISO date with the new ISO date and put the previous deadline and reason in a trailing parenthetical note (so the effective due date advances cleanly without self-poisoning future scans).
  - `reversed`: append a dated reversal entry.
  - `adopted`: append a dated adoption entry (with expected effect and observation date) **only for adoptions already in effect**: adopted principles written to `principles.md`, policy changes that warrant a decision record, and a mechanism that has shipped without its entry. For a shipped mechanism, append the missing entry the user approved, or confirm that the existing one is there, and only then close its ledger row as `adopted`; without approval the row stays `queued-mechanism`. Do **not** append a `decisions.md` adoption entry for approved but unimplemented mechanisms or checks (`queued-check`, `queued-mechanism`); their adoption entry is written when the implementation session ships them so observation clocks do not start before code exists.
- **`<area>/principles.md`**: add adopted principles (situation, scope, refutation condition, source records) or newly designated candidates on user approval.
- **`<area>/policies/<skill>.md`**: on explicit user approval, apply skill-specific rules derived from `feedback/` directly to that skill's vault policy note. Write only into the section named in Stage 2, which the target skill's procedure reads, with a value that procedure accepts, and match the section's existing table/list structure. Close the source feedback note as `status: applied` in the same step, only after that write.
- **`<area>/feedback/<id>.md`**:
  - `applied`: only once the rule stands at its destination, set `status: applied` and record the destination link in `Origin` or `Rule`.
  - `retired`: set `status: retired` and record the reason.
  - `check`: only when an actual check ID already exists.
  - `queued-check`: for an approved check, or an approved edit to `AGENTS.md` or a skill procedure, that has not shipped; record it in the ledger and keep `status: prose`.
  - `kept` / `defer`: keep `status: prose`.
  - For a note that is `applied` and was broken again: on `queued-check`, or on `kept` when the user reopens the rule, set `status: prose`, so the reminder is not suppressed as closed. On `defer`, leave the file as it is; the scanner lists the item again from the ledger.
- **Repository boundary**: never modify repository code, scripts, templates, `AGENTS.md`, or skill procedures (`skills/`, `.claude/`) during a retro run. Emit all accepted repository work (new deterministic checks, new skills, procedure edits) under **Follow-up implementation items** in both the answer and the run record.

## 5. Record and Ledger

Write the run record under `<area>/runs/YYYY/YYYY-MM-DD-<slug>.md` with `skill: retro` following `skills/record/SKILL.md`. Retro deliberations are not filed into `Facts` unless the user volunteers a new user-world fact while answering.

The `## Result` section must include:

1. **Metadata line** (exact token shape):
   `retro: as-of YYYY-MM-DD | made YYYY-MM-DD HH:MM | cutoff YYYY-MM-DD | recent_up_to <run-key|none> | older_down_to <run-key|none|exhausted> | remaining <decisions>/<feedback>/<runs> | scanner <script|fallback|carry-forward>`
2. **Health digest line** (when enabled):
   `health: <n> recent runs, <n> missing Record check, <n> recall miss`
3. **Ledger table**:

   | item_id | kind | title | outcome | note |
   | --- | --- | --- | --- | --- |

   - Write any pipe character inside a cell as `\|` (including inside a wikilink alias such as `[[note\|alias]]`); the scanner reads escaped pipes as part of the cell and warns on surplus cells.
   - Every clustered/deduplicated member gets its **own row** with its canonical `item_id`, the shared `outcome`, and a cross-reference in `note` so no member resurfaces unreviewed.
   - For `kept` and `applied`, include `violations=<n>` (current count on disk) in `note`. Without it, an `applied` rule that is broken again never resurfaces.
   - For `defer`, include the reason and optional `revisit YYYY-MM-DD` (or revisit condition) in `note`.
   - For `queued-check` and `queued-mechanism`, include the follow-up summary (for `queued-check`, whether it is a check or an edit, and of which file) and optional `revisit YYYY-MM-DD` in `note`; the item comes back on its `revisit` date and, only without one, after `queued_revisit_days`.
4. **Follow-up implementation items**: bulleted list of accepted repository work for a dedicated implementation session or `work-intake`, or `none`.
5. **`Record check:` line** per `skills/record/SKILL.md`.

## Later answers

When the user answers deferred items or revises an earlier retro outcome:

1. Read configuration, `self.md`, and `principles.md` (no full scan required). Locate the newest non-blocked/non-cancelled `skill: retro` run record with a valid `retro:` metadata line (or the run the user names).
2. Apply any newly approved vault learning-record writes per Stage 4 (re-reading every shared file immediately before editing).
3. Record the updated outcomes without violating `skills/record/SKILL.md` Invariant 1:
   - **In place**, only when this session created that retro run record and no newer one has a row for an answered item. Immediately before the edit, search the non-blocked/non-cancelled `skill: retro` run records with a later `made` for each answered `item_id`: the newest row per item counts, so a newer row would override the edit. When none has one, re-read this session's record and update the affected ledger rows and follow-up list in place (and update `outcome: done` if all presented items were settled).
   - **In a new record** otherwise, in a later session or when a newer retro has such a row: never edit a run record created by another session. Reserve and write a new `skill: retro` run record carrying forward the newest valid retro's `cutoff`, `recent_up_to`, `older_down_to`, and `remaining` counts verbatim with `scanner carry-forward`, containing only the newly answered or revised ledger rows and any resulting follow-up items.

## Invariants

1. `skills/retro/scan.py` never writes to disk.
2. Every vault write (`decisions.md`, `principles.md`, `feedback/<id>.md`, `<area>/policies/<skill>.md`) requires explicit user approval and an immediate re-read before editing.
3. No repository code, script, template, `AGENTS.md`, or skill procedure is edited during a retro run.
4. No standalone mutable retro-queue or index file is created in the vault; continuity lives solely in append-only `skill: retro` run records.
5. Runs of the last 3 days (the as-of date and the 3 days before it) are never sealed behind `recent_up_to`, `recent_up_to` never moves back, and soft-cap truncation never splits a single run or advances a watermark past uninspected runs: the recorded watermark is the scanner's value for the last run inspected.
6. Every member of a clustered agenda item receives its own canonical `item_id` row in the ledger.
7. Later answers edit a retro run record in place only when this session created it and no newer retro has a row for an answered item; otherwise they write a new carry-forward `skill: retro` run record, and never edit another session's.
8. Approved unimplemented mechanisms and checks do not receive a `decisions.md` adoption entry during retro, and a shipped mechanism is not closed as `adopted` while its entry is missing.
