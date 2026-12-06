---
type: policy
skill: bookmark-actions
updated: YYYY-MM-DD
---
# bookmark-actions policy

<!-- Your rules for the bookmark-actions skill, at <area>/policies/bookmark-actions.md, in the configured language.
     The procedure (skills/bookmark-actions/SKILL.md) is the same for every user; this note is yours.
     The procedure reads every heading below. Keep the "##" headings and the names before each ":" in English;
     change the values. A run stops while Scope, Batch or Markers still holds a "<...>" placeholder.
     A run never writes this note. A rule changes here on your word, after the correction that showed the need
     is in a feedback note. Choosing these values starts nothing unattended: see Unattended. -->

## Scope

<!-- Provider: the bookmark service, as the procedure's Providers section names it (for example raindrop).
     Account: the provider's id of the account the skill may run on. The connected account must be this one.
     Collections: the collections the skill may read and mark, by name or id, or "all" for every collection
       but Trash and the configured archive destination.
     Exclude: collections, sites or tags never processed, or none.
     Oldest save: a date; items saved before it are never considered. none considers the whole collection.
     Shared collections: yes lets the agent write its status tag on a bookmark in a collection others can read.
       no writes nothing to those bookmarks: their results stay in your notes, and the report says that their
       status is not marked. A collection the provider does not show as private counts as shared. -->

- Provider: <provider>
- Account: <account id>
- Collections: <names or ids, or all>
- Exclude: none
- Oldest save: <date, or none>
- Shared collections: no

## Disposition

<!-- Optional. Missing Mode means keep. Choose exactly one: keep, archive or trash.
     Archive requires one existing stable collection ID, private, unshared, writable and outside intake.
     For trash the destination is the provider's Trash. Supply accepted separate test-item trial
     records for the exact operation, field preservation and location read-back, and evidence of
     exclusive execution for every run on the account across machines and runtimes.
     Record subsequent explicit approval naming provider, account, mode, destination and allowed
     execution (manual or unattended). Unattended also needs its own authorization below. -->

- Mode: keep
- Destination: none
- Accepted trials: none
- Exclusive execution evidence: none
- Activation approval: none

## Batch

<!-- Recent: how long a save counts as recent, for example 7 days.
     Recent per run and Backlog per run: how many items of each group one run takes. Backlog per run is at
       least 1. A share a group cannot fill goes to the other group; the total never grows.
     Retry after and Attempts: when a failed item is tried again, and how many tries it gets before it waits
       for your answer.
     Lock expires after: how long an unfinished run of the same scope blocks a new one, for example 2 hours.
       This is a check on the run records, not a lock: two runs started at the same moment, or on machines
       whose notes have not synced, can both pass it. See One run at a time under Unattended. -->

- Recent: <for example: 7 days>
- Recent per run: <number>
- Backlog per run: <number, at least 1>
- Retry after: <for example: 1 day>
- Attempts: <number>
- Lock expires after: <for example: 2 hours>

## Markers

<!-- The three status tags the agent owns on a bookmark. Marker operations change only these tags.
     Separately authorized Disposition may change the bookmark's collection location; every other tag,
     the note and all other user data stay unchanged. Results, reasons, paths and the ledger stay in your notes.
     Each tag must be one you do not use for anything else.
     Earlier names: when you rename one of the three tags, keep its old name here, beside the marker it
       names, for example "old-done-tag (Summary done)". The agent still takes the old name as its own tag,
       and writes the new name in its place the next time it writes that bookmark. none when no tag was renamed.
     On marker removal: hold leaves a verified removal held for your answer; retry treats removal of all
       status tags between runs as a fresh processing request, with no duplicate or automatic replacement
       of existing summaries. This does not override conflicts during a run. Absent means hold.
     Angle brackets mark a value you have not filled in yet, and a run stops on them. -->

- Summary done: <tag>
- Reviewed: <tag>
- Not done: <tag>
- Earlier names: none
- On marker removal: hold

## Rules

<!-- Your standing rules for choosing an action, for example "links to a code host: review".
     A rule may choose summary or review, nothing else. With none, the agent judges each link from its source
     and the context you saved it in, and says why. A rule comes from repeated corrections, which the run
     records list in Learned. -->

- none

## Unattended

<!-- Whether a trigger may start a run without you. Until Authorized is yes and the scope is named, an
     unattended run writes a blocked record and stops.
     Authorized scope: <provider>:<account id>.
     One run at a time: how the trigger keeps a second run of this scope from starting while one works, for
       example a single scheduler on one machine that skips a start while the last run is still going.
       Unattended runs stop while this says none; a trial must show it holds.
     Schedule: when the trigger runs; the trigger itself is set up outside this skill.
     Reports: where you see an unattended run's outcomes and exceptions; the run record always holds them.
     Evidence: the run records of the trials (the procedure's Trials) you accepted before authorizing. -->

- Authorized: no
- Authorized scope: none
- One run at a time: none
- Schedule: none
- Reports: the run record
- Evidence: none
