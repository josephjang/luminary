---
type: policy
skill: context-prune
updated: YYYY-MM-DD
---
# context-prune policy

<!-- Optional user rules for the context-prune skill, placed at <area>/policies/context-prune.md in the
     configured language. The procedure (skills/context-prune/SKILL.md) is the same for every user; this note
     is yours. Keep the English headings below; change the values. When this note is absent, the procedure uses
     the built-in defaults shown below and leaves optional visuals disabled. -->

## Thresholds

<!-- Candidate signals used when scanning context notes without explicit targets. -->

- timeline lines: 20
- file size KB: 15
- recent keep days: 7

## Protected notes

<!-- Vault-relative paths under context that Scan never proposes for pruning (still prunable if explicitly
     named by the user). One path per line, or "none". -->

- none

## Link style

<!-- Link format used in ## References, archive backlinks, and visual embeds: "wikilink" (vault-root-relative
     paths such as [[Archive/Projects/alpha/README-archive]]) or "markdown". -->

- wikilink

## Visuals

<!-- Optional. Leave all values as "none" (or omit this section) to disable generated visuals. When enabled,
     attachment folder must be a relative path strictly inside notes and outside read_only and <area>.
     Visuals are proposed only when a diagram, graphic, or chart meaningfully improves comprehension of
     ## Current over prose or a table, and always require user approval before generation. -->

- attachment folder: none
- format: svg
- skill: none
