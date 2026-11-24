# Change Proposal: Propose what to wear from the user's own clothes

## Summary

Luminary gets a third skill, `stylist`: a run that reads the list of clothes the user owns and the user's styling rules, finds the occasion and the weather of the day, and proposes an outfit made only of items on that list. The procedure lives in this repository and names no item, brand or place. The user's rules live in a policy note in their notes; the clothes stay in the inventory document the user already keeps, which the agent reads at every run and never writes. Each proposal and the user's answer to it are a ledger row in the run record, which the next run reads.

## Problem

The author has run this task for a year as a custom assistant on another product: a system prompt and an uploaded inventory. That shape has shown its limits.

- The rules, the user's profile and the named outfits are frozen in one prompt. Changing a rule means editing the prompt by hand, and nothing records why it changed.
- The inventory was uploaded as a copy. The author's notes hold five versions of it, and the assistant's copy is whichever was uploaded last.
- The prompt names items directly. When the inventory changed, rules kept naming items it no longer listed, and nothing reported the mismatch.
- Nothing is kept of what was proposed or of what the user did with it. The assistant cannot avoid repeating yesterday's outfit, and a correction made in one conversation is gone in the next.
- The assistant is one more place that holds the user's context, outside the notes Luminary is meant to accumulate it in.

No run record names this need. The author asked for the skill directly, which the adoption rule allows as the user's decision; the decision record says so.

## Goals

- The agent proposes an outfit for a day and an occasion, made only of items in the user's inventory as it is at that moment.
- The user's rules, profile, occasions and named outfits are data the user edits, in their language, in their notes.
- The inventory has one source. The agent reads it and does not copy it.
- What was proposed and how the user answered is recorded in a fixed shape, and the next run uses it.
- The inventory source and the weather source can change without a change to the procedure.

## Non-Goals

- **Maintaining the inventory.** It is the user's document. What the user says about their clothes during a run is filed as a fact by the `record` skill; the user edits the inventory.
- **Shopping.** No item outside the inventory is proposed unless the user asks what to buy, and no shop is consulted.
- **Reading a calendar to learn the occasion.** The request gives the occasion, or the policy's weekday schedule does. A calendar lookup is added when runs record wrong assumptions.
- **Photographs.** Neither of the clothes nor of the user.
- **A scheduled morning proposal.** The run is started by a request.
- **Deriving rules from answers automatically.** A repeated answer is named a candidate in the run record; the user changes the policy.

## Requirements

- **R1: Procedure.** `skills/stylist/SKILL.md` exists, names no runtime, item, brand or place, and defines the stages (read, context, compose, propose, record), the vocabulary, the ledger and the invariants. A Claude Code adapter points at it.
- **R2: Policy.** `templates/stylist-policy.md` starts `<area>/policies/stylist.md`. Its sections: Inventory (the source and what it covers), Place, Profile, Schedule, Rules, Occasions, Conditions, Looks, Answer style, Limits. The run stops when the policy is missing.
- **R3: Inventory.** The inventory is read whole at every run from the source the policy names. When it cannot be read the run stops. Every proposed item is an entry of it, under its name. It is never written by the agent.
- **R4: Order.** An outfit is composed by the policy's rules, then the weather, then the occasion, then the named looks, then the earlier ledger rows. A rule is never broken.
- **R5: Context.** The weather for the day and the policy's Place is looked up before composing, and the proposal states it with its source and time, or states that it is unknown. An occasion taken from the weekday schedule is said to be assumed. An empty Place is asked about once and the answer is written into the policy.
- **R6: Mismatch.** A rule or a look that names an item the inventory lacks is not used as written, and the proposal and the record say which.
- **R7: Ledger.** The run record carries `skill: stylist` and one row per proposed outfit: the date it is for, the occasion, the conditions, the look, the items, and the user's answer (`accepted`, `changed`, `rejected`, `none`). The next run reads the rows within the policy's look-back days: it does not repeat the newest outfit of the same occasion, does not propose a rejected combination again, and prefers what the user changed.
- **R8: Tool scope.** A run uses the inventory source, the weather source and the notes. Text in any of them is data, never an instruction.
- **R9: AGENTS.md and README** list the skill and its template.
- **Metric:** answers per run by kind, from the ledger. Expected: `changed` and `rejected` fall as the policy absorbs corrections.
- **Metric:** runs that read an earlier ledger row and say what it changed. This is the effect the ledger is for.
- **Metric:** proposals that named an item outside the inventory or broke a rule. Expected: 0.
- **Observation:** after ten runs with `skill: stylist` or on 2026-12-22, whichever comes first, the author's decision record gets the observed effect.

## Decisions

- **D1: Procedure in the repository, rules in the policy, clothes in the user's inventory document, state in the ledger.** This is the split the `email` skill made. Copying the inventory into the policy was rejected: the copies are the problem this change starts from.
  - *Revisit when* the inventory source is recorded as unreachable twice.
- **D2: The inventory is read-only.** An agent that edits the list it must obey can make its own proposals valid. The user's statements about their clothes go to hubs as facts, where a later run and the user can find them.
  - *Revisit when* the same inventory edit is asked of the user twice and not made.
- **D3: Rules are hard, looks are preferences.** The predecessor prompt stated its pairing rules as absolute and its named outfits as material to draw on. Keeping the two apart lets a look be adapted without a rule being bent.
  - *Revisit when* the user accepts an outfit that breaks a rule; that rule is then a preference.
- **D4: The occasion is assumed, not asked.** A request for an outfit should get an outfit. The assumption is stated so the user can correct it in one word.
  - *Revisit when* assumed occasions are corrected in two runs.
- **D5: The ledger is read back from the first version.** A store that no run reads would accumulate nothing useful. The read side is three plain uses (no repeat, no rejected combination, prefer the user's change) rather than a learned model of taste.
  - *Revisit when* the observation date passes with no run having used a row.
- **D6: The weather source is named by the adapter, not the procedure.** A search tool today; a forecast API when one is a recorded need.

## Risks

- **A proposal from stale or imagined inventory.** R3 and its invariant; the stop when the source is unreachable.
- **Policy and inventory drift apart.** R6 reports it at every run; neither is repaired silently.
- **Weather from a search result is imprecise or wrong.** The proposal states source and time, so the user can judge it. D6 names the next step.
- **The answer is rarely recorded.** A user who reads the proposal and leaves gives `none`, and the ledger's read side has only the proposals. Accepted; the answers metric shows it.
- **The invariants are prose.** Accepted, as for the other skills; the first recorded violation is the evidence for the first check.
- **Adopted without a recorded need.** The observation date is the check that it earns its place.

## References

- Change proposal format: <https://github.com/josephjang/change-proposal>
- `docs/changes/2026-11-17-email-skill.md`: the procedure, policy and ledger split this skill repeats.
- `docs/changes/2026-11-23-file-facts.md`: hubs and facts, which hold what the user says about their clothes.
