# Arcane Supplies: how it began

Before Arcane Supplies was a game of its own, it was designed and built inside
[Number Go Up](https://github.com/MrJimmmySmitts/number-go-up), in that app's `docs/tavern-games.md`. These
are its sections from there, moved here unchanged on 2026-12-10 as the game's history.
Names and paths in them are the app's at the time. What the game is now is
[design.md](design.md).

## Storefront (built)

Now **Arcane Supplies**, a game of its own in
[arcane-supplies](https://github.com/MrJimmmySmitts/arcane-supplies): a magic shop kept
for a week, with this single day as its Classic; the app imports it, with the
character's level as the shopkeeper's ([town-square.md](town-square.md), phase 5f). What
follows is how the day was built here.

A day behind a shop counter, our own design inspired by the general loop of shopkeeping
games (no names, layout or art from any). Only frames and placeholders:

- **Layout:** four shelves behind the counter (bread 4c, cheese 6c, candles 9c, rope 12c),
  each showing its stock as pips with an **Order** button below; the counter; the queue
  of customers on the shop floor, each a placeholder box with what they want over it and a
  patience bar; the deal at the front (what they want, what they offer, **Haggle** and
  **Turn away**); the door; and a line with the till, the stars, what just happened and
  the time to closing.
- **Serving:** the customer at the front wants one good and makes an offer. Click its
  shelf to sell it at that offer (or ← → to pick a shelf and Enter). The wrong shelf tries
  their patience.
- **Haggling** (↑ or the button) raises the offer by a fifth of the price, at a little
  patience each time. Everyone has a limit they don't say: most open at the full price and
  will go up to half as much again; some open low (half to four fifths) with a lower limit.
  Asking past it sends them off without buying.
- **Patience:** the front of the queue loses patience steadily, the rest half as fast. A
  customer who runs out walks out and costs a star; at no stars of five the shop shuts
  early. Turning someone away (X or the button, say when their good is sold out) costs
  only the sale. A full queue (five) turns newcomers away.
- **Stock:** shelves start with 4 of each and hold 8. A crate (↓ or Order) adds 4, costs
  the shop about half their price up front, and arrives 3 seconds later; one at a time per shelf.
- **The day** lasts 2½ minutes and gets busier: customers come every 4 seconds at opening
  and every 1.1 by closing, and wait 12 seconds at opening and 7 by closing.
- **Score:** the coin made over the day (the till at closing, less the 20 it opened with);
  the record is the best day. A steady player makes about 200; haggling makes more, at the
  risk of stars.
