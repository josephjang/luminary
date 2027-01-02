---
type: policy
skill: weather
updated: YYYY-MM-DD
---
# weather policy

<!-- Your places for the weather skill, at <area>/policies/weather.md, in the configured language.
     The procedure (skills/weather/SKILL.md) is the same for every user; this note is yours.
     The procedure reads every heading below. Keep the headings in English; change the values.
     The agent adds a row to Places, and sets a Default that is `none`, on your answer.
     The rest changes on your word. -->

## Default

<!-- The name, from Places, used when a request names no place. -->

- none

## Places

<!-- names: what you call the place, separated by commas. For a place in Korea, code and full name are the two
     columns that `python3 skills/weather/kma.py find <neighbourhood>` prints. Elsewhere, code is `-`. -->

| names | code | full name |
|---|---|---|

## Card

<!-- The card is a picture of the forecast, next to the text, for a general question about a place in Korea.
     `dark` or `light` is its theme. `off` means that every answer is text only. -->

- dark
