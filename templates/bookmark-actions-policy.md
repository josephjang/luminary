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
       but the trash.
     Exclude: collections, sites or tags never processed, or none.
     Oldest save: a date; items saved before it are never considered. none considers the whole collection.
     Shared collections: whether the agent's line may carry the locator of a summary note on a bookmark in a
       collection others can read. no leaves those items deferred and reports that the reference is pending. -->

- Provider: <provider>
- Account: <account id>
- Collections: <names or ids, or all>
- Exclude: none
- Oldest save: <date, or none>
- Shared collections: no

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

<!-- The tags and the line the agent owns on a bookmark. Every other tag and the rest of the note stay yours.
     Each tag must be one you do not use for anything else, and so must the line prefix.
     Earlier names: when you rename one of the three tags, keep its old name here, beside the marker it
       names, for example "old-done-tag (Summary done)". The agent still takes the old name as its own tag,
       and writes the new name in its place the next time it writes that bookmark. none when no tag was renamed.
     Line prefix: the start of the agent's one line per action in the bookmark's note. Choose a start you
       never give a line of your own, not a plain word and a colon you might write, such as a name or "Note:".
     Locator: how that line refers to a summary note, for example a path relative to your notes root or an
       Obsidian link to it. Never an absolute file path. Check that it opens on the clients you use.
     Note heading: the heading of the section the agent appends at the end of a summary note.
     Return reference: the line under it that points back at the bookmark, with the item's id.
     In a form, write what the agent fills in for each item in braces, such as {provider}, {item id} or
       {date}. Angle brackets mark a value you have not filled in yet, and a run stops on them. -->

- Summary done: <tag>
- Reviewed: <tag>
- Not done: <tag>
- Earlier names: none
- Line prefix: <for example: [luminary-action]>
- Locator: <for example: a path relative to the notes root>
- Note heading: <for example: Bookmarks>
- Return reference: <for example: - {provider} {item id}, saved {date}>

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
