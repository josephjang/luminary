---
type: run
date: YYYY-MM-DD
session: ""
machine: ""
domains: []
skill: ""
outcome: done
---
# <slug>: <one line>

<!-- One record per task, at <area>/runs/YYYY/YYYY-MM-DD-<slug>.md, written as skills/record/SKILL.md says.
     Keep the headings below as they are, in English. Write the bodies in the configured language.
     outcome: done, partial, blocked or cancelled. domains: values from the configuration.
     session: the runtime's session id, or the session's start time when there is none.
     Fill every section. Write "none" rather than leaving one empty. -->

## Request

- What the user asked, restated, and what done looks like.

## Recall

- Read: the context notes the request touched, then other notes, files, external systems, with paths or links.
- Searched: each query run at write time, where it was run (notes, runs, feedback), and how many results it returned.
- Looked for and did not find: what was missing, and each subject of the request that no note covered. Each item is backed by a query above.

## Result

- What was made or changed, with paths or links.
- Anything sent outside, and where.
- Record check: the path taken and how it was reserved, the shared notes re-read, the facts by outcome and the context notes written (marking any new note or folder), the absence claims and queries, whether the headings match, and any check skipped with its reason.

## Facts

- One line per fact the task learned about the user's world, as skills/record/SKILL.md says: `<outcome>: <note path, or -> | <the line as filed>`. The outcome is filed, not recorded, pending, or skipped with its reason.

## Corrections

- What the user corrected, each with its feedback note id (`feedback/<id>.md`). If the correcting information already existed in the notes at the time, mark it "recall miss" and say where it was: in a context note, in an archive note, or elsewhere in the notes.

## Learned

- What would make the same task go better next time.
- If a need, a friction or a choice here also appears in an earlier run or feedback note, name it with the fixed English prefix `- candidate mechanism: <text>` or `- candidate principle: <text>` (with optional `[project: <name>]` immediately after the colon for a specific non-Luminary project) and link the earlier record. Write `<text>` in the configured language.
