---
type: policy
skill: meeting-room
updated: YYYY-MM-DD
---
# meeting-room policy

<!-- Your rooms and your rules for the meeting-room skill, at <area>/policies/meeting-room.md, in the configured language.
     The procedure (skills/meeting-room/SKILL.md) is the same for every user; this note is yours.
     The procedure reads every heading below. Keep the headings in English; change the values.
     Account, Rooms and Lookup are your organization's: they hold nothing of yours, so they can move to a shared place
     one day. Preferences and Placement are yours. Times are in your calendar's time zone.
     The agent appends a row to Rooms, without asking, for each room it finds that the table does not have, and names
     every row it added in its answer. It never edits or removes a row unless you say so.
     Everything else changes on your word. -->

## Account

<!-- The organization the rooms belong to, as the domain of its calendar accounts (the part after the @).
     A run stops while this still holds the "<domain>" placeholder, and when the session's calendar account is
     outside this domain: on another account the room ids mean nothing. -->

- <domain>

## Rooms

<!-- One row per room. The table can start from a list your organization keeps, or empty: a booking then finds its
     rooms as Lookup says and appends them here.
     name: what the room is called; the agent names the room by it. area: where it is, such as a floor or a wing.
     capacity: how many people it holds. video: `yes` or `no`.
     A capacity or a video nobody gave is `unknown`. A room of unknown capacity is chosen only when no room of known
     capacity fits, and a room of unknown video is never chosen for a meeting that needs video.
     calendar id: the room's address in the calendar, as an event shows it among its guests.
     note: `untrusted` when the room's busy times cannot be trusted (it shows free when it is taken). Its busy times are
     then ignored, and only its answer after booking counts. `-` otherwise, and for a row the agent adds.
     added: the date the row was added; for a row the agent adds, the day it found the room. -->

| name | area | capacity | video | calendar id | note | added |
|---|---|---|---|---|---|---|

## Lookup

<!-- How a room that is not in Rooms is found, in the order to try.
     Only a room is taken from what is found, never a person, and from the calendar only a room of an event organized
     in the Account's domain, never one of another organization's event. -->

- The organization's directory of rooms, when this session can read it.
- Otherwise the calendar: search my past events for the room's name or the area, and take the rooms among the guests
  of those organized in the Account's domain.

## Preferences

<!-- Yours. Default room: the room tried first when it fits. Areas: the areas tried next, in the order you prefer them,
     separated by commas. A room or an area a request names comes before both. -->

- Default room: none
- Areas: none

## Placement

<!-- Yours. When you prefer to meet: the hours of the day, the spacing between meetings, the limit of meetings per day.
     A run orders the times it offers by these. -->

- Hours: none
- Spacing: none
- Per day: none
