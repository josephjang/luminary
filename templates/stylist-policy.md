---
type: policy
skill: stylist
updated: YYYY-MM-DD
---
# stylist policy

<!-- Your rules for the stylist skill, at <area>/policies/stylist.md, in the configured language.
     The procedure (skills/stylist/SKILL.md) is the same for every user; this note is yours.
     The procedure reads every heading below. Keep the headings in English; change the values.
     The agent writes your answer under Place when it had to ask for it. The rest changes on your word,
     after the correction that showed the need is in a feedback note. -->

## Inventory

<!-- Where the list of your clothes is: a note under your notes root, or a document the runtime can read
     through a connector (give its link). The agent reads it at every run. When it is a note, the agent adds or
     removes the entries you ask it to, and nothing else; a connector document is never written.
     Only items listed there are proposed. Say here what the list covers (a season, work clothes only). -->

- Source: <path or link>
- Covers: <for example: winter, work and weekend>

## Place

<!-- Where the weather is looked up. Empty means the Default of your weather policy is used; when that has none,
     the agent asks once, down to the neighbourhood, and writes your answer here. -->

- 

## Profile

<!-- What a stylist needs to know about you: build and sizes, work and its dress code, what you like and avoid. -->

- none

## Schedule

<!-- The occasion assumed for each weekday when a request does not give one. Use names from Occasions. -->

- none

## Rules

<!-- Hard rules. An outfit that breaks one is not proposed. Write each as "when <condition>, <what must or must not be worn>",
     naming items as the inventory names them. -->

- none

## Occasions

<!-- What each kind of day prefers. The first matching row wins. -->

| occasion | how to recognize | prefer | avoid |
|---|---|---|---|
| <name> | <words in the request, kind of event> | <items, formality> | <items> |

## Conditions

<!-- What the weather changes. The first matching row wins. -->

| conditions | how to recognize | prefer | avoid |
|---|---|---|---|
| <name> | <temperature, rain, snow, wind> | <items> | <items> |

## Looks

<!-- Outfits you have already settled, each with a name: list them here, one line per slot,
     or point at the note that holds them. A look that fits is preferred over a new combination. -->

- none

## Answer style

<!-- How proposals are worded: plain words or fashion terms, how long, whether a look is called by its name. -->

- Plain words. One line per slot, then the reason.

## Limits

- Alternatives: 1
- Look back: 7 days <!-- how far back earlier proposals are read, so that the same outfit is not proposed again -->
