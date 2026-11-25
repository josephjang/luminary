# Change Proposal: Let the stylist add and remove inventory items on the user's word

## Summary

The `stylist` skill gets a third kind of run: an inventory change. When the user asks to add an item to their wardrobe, or to remove one, the agent writes that one entry into the inventory, in the inventory's own shape, and reports the entry it wrote. This is allowed only when the inventory is a note under the user's notes. Every other part of the inventory stays the user's, and an outfit run still never writes it. This reverses decision D2 of `docs/changes/2026-11-24-stylist-skill.md`, on the condition D2 named for revisiting it.

## Problem

D2 made the inventory read-only and said to revisit it "when the same inventory edit is asked of the user twice and not made". That happened on the skill's first day.

- The user sent photos of a new cardigan and said "add to my wardrobe". The agent filed a fact in the wardrobe hub and gave the user a line to paste into the inventory document. The line was not pasted, and the next outfit run could not propose the cardigan.
- The user then sent a photo of new trousers and said "add to my wardrobe (add to the inventory)". The request is now explicit: adding to the wardrobe means adding to the inventory.
- The inventory was a Google Drive document. The Drive connector available in the runtime changes a file's metadata only, not a document's body, so the agent could not have written it even with permission. The user chose to move the inventory into a note in their notes.

A fact in a hub does not reach the next outfit, because the procedure composes only from the inventory. Each new item therefore waits on a manual step the user did not take.

## Goals

- "Add to my wardrobe" with a photo or a description puts the item into the inventory in the same run, so the next outfit run can propose it.
- "I gave it away", "it no longer fits" with a request to remove puts the item out of the inventory in the same run.
- The inventory keeps one source and one shape: the entry is written the way the inventory's own entries are written, in the group of its slot.
- The user sees exactly what was written and can undo it.

## Non-Goals

- **Writing a connector document.** The inventory change is made only when the inventory is a note. With a document source the run keeps the old behaviour: the fact goes to the hub and the answer gives the entry to paste.
- **Editing entries the user did not ask about.** No rewording, no reordering, no repairing a mismatch with the rules or looks.
- **Changing the inventory during an outfit run.** An item the user mentions while asking for an outfit is a fact, as before; it becomes an inventory change only when the user asks for one.
- **Recognizing items from photos beyond what is visible.** What a tag or a photo does not show is left out or marked as seen, not guessed.

## Requirements

- **R1: Kinds of run.** The procedure names three requests: an outfit, a question, and an inventory change (add or remove items).
- **R2: Precondition.** An inventory change runs only when the policy's Inventory source is a note under the notes root. Otherwise the run reports the entry for the user to make and files the fact.
- **R3: Shape.** An added entry follows the inventory's existing entries: the slot group it belongs to, the naming pattern (brand, colour, item, fit or size), the description style. A removed entry is deleted, not struck through, unless the inventory already marks removals another way.
- **R4: Scope.** Only the entries the user asked about are written. The note is re-read immediately before the edit.
- **R5: Report.** The answer quotes every entry written or removed, with the group, and says what was read from the photo or tag and what was uncertain.
- **R6: Record.** The run record carries `skill: stylist`, no ledger row, and one Result line per inventory change: `inventory: added|removed <entry name> (<group>)`. The fact is filed in the hub as before.
- **R7: Invariants.** "The inventory is never written" becomes "The inventory is written only in an inventory-change run, only the entries the user asked about".
- **R8: Policy template.** The Inventory section no longer says the agent never writes it; it says when it does.

## Decisions

- **D1: Write only on an explicit request.** D2 of the stylist skill feared an agent that edits the list it must obey. An edit that the user asked for, limited to the entries named and quoted back, keeps the list the user's while removing the manual step.
  - *Revisit when* the user corrects an entry the agent wrote twice.
- **D2: A note, not a connector document.** The connector cannot write a document body, and a note keeps the inventory with the rest of the user's context, readable by every runtime with file tools.
  - *Revisit when* a connector that writes documents is available and the user wants the inventory back in a document.
- **D3: Follow the inventory's shape, not a schema.** The inventory is the user's prose list. A fixed entry format would be a second format to keep in step with it.

## Risks

- **A wrong entry from a photo.** R5 quotes it and marks uncertain readings; the user corrects one line.
- **A write outside the requested entries.** R4 and the invariant; the record names what was written.
- **Two writers on the inventory note.** The re-read before the edit (principle on shared state).

## Observation

- After five inventory-change runs or on 2026-12-22, whichever comes first, the decision record gets: the number of changes made, the number the user corrected, and the number of outfit runs that proposed an item added this way.

## References

- `docs/changes/2026-11-24-stylist-skill.md`: D2, reversed here on its own revisit condition.
- `docs/changes/2026-11-23-file-facts.md`: hubs and facts, which still receive what the user says about their clothes.
