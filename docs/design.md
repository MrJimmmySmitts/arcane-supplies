# Arcane Supplies: the design

Arcane Supplies grew out of Number Go Up's Storefront (phase 5f of its Town Square
plan). The Storefront was a single timed day of serving customers. Arcane Supplies
makes it a magic shop kept for a week, with three factions to please and a smuggler
to tempt you. Decided 2026-12-08.

How it began, inside Number Go Up, is in [origins.md](origins.md).

## The week

A week is one game of seven days (`week/game.py`). It isn't saved partway: a week takes
about ten minutes. The score is the coin made over the week: the till at the end less
the 40 it opened with (never below 0). The week ends early if the guard shuts the shop.

**By day** (90 seconds, `week/day.py`), customers come in, slowly at opening (every
3.5 s or so) and faster towards closing (1.4 s). They queue at the counter, five at
most; more look in and leave. The one at the front wants one ware, and you can:

- **Sell** them it from its shelf, at their offer. The wrong shelf costs them 2 s of
  patience.
- **Haggle**: their offer rises by a fifth of the price (at least 1c) and costs 1.5 s.
  Past their hidden limit, they leave in a huff.
- **Rush** a crate of a shelf's ware: 4 more, here in 3 s, for 1.5 times the
  evening's price.
- **Turn them away**.

Customers wait 12 s at opening and 8 s at closing; those behind the front lose patience
at half speed. A customer whose patience runs out walks out.

**In the evening**, untimed, you:

- change what's on each shelf;
- order crates for the morning (4 of a ware, at its cost; a ware holds 12 at most);
- see the day's takings, the standings and the heat;
- buy from the smuggler if they call;
- then open the shop.

Overnight the crates come in and the heat cools by 10.

## Wares and shelves

| Ware | Price | Cost | Faction | Opens at level |
| --- | --- | --- | --- | --- |
| Healing salve | 6 | 3 | Townsfolk | 1 |
| Warding candles | 8 | 4 | Townsfolk | 1 |
| Mana crystal | 14 | 7 | Guild | 1 |
| Lucky charm | 10 | 5 | Townsfolk | 2 |
| Spell scroll | 20 | 10 | Guild | 3 |
| Blade oil | 12 | 6 | Guard | 3 |
| Truth tincture | 18 | 9 | Guard | 4 |
| Phoenix feather | 35 | 18 | Guild | 6, and the guild's standing at 70 or more |
| Shadow dust (illicit) | 36 | 10 | Hooded | the smuggler only |
| Cursed relic (illicit) | 60 | 18 | Hooded | the smuggler only |

The shop opens with 3 shelves, and gains one at levels 3, 5 and 7 (6 at most). It
opens the week with 4 of each ware on its shelves. A customer asks for any of their
faction's open wares, shelved or not. So once there are more wares than shelves,
choosing what to shelve matters.

## Standings

The guild, the townsfolk and the guard each think of the shop from 0 to 100, starting
at 50 (`week/shop.py`):

| What happens | Standing |
| --- | --- |
| A sale | +3 |
| A walkout | −6 |
| A huff (haggled past their limit) | −2 |
| Turned away | −1 |
| A clean inspection (the guard) | +2 |
| Contraband found (the guard) | −20 |

A faction's standing sets how often its people come (their weight times 0.5 to 1.5)
and how much they'll pay (their limit, by the same factor). The weights are townsfolk
5, guild 3, guard 1.5 and hooded 2 (`week/customers.py`). Hooded strangers come only
while something illicit is out on a shelf. Four in ten customers open with a low offer
(half to four-fifths of the price).

Guards also come **on patrol**, wanting nothing. They come with a weight of 0.5, one
more for each 30 heat, and they stay 4 s, then move on. Seeing them out costs nothing.

## The heat and inspections

Each illicit sale raises the heat by 10; it cools by 10 overnight, and runs from 0 to
100. A guard reaching the counter inspects if the heat is 50 or more (30 or more if
their standing is below 30):

- **Contraband on the shelves** is taken. The shop is fined 25 a ware (no more than
  the till holds), guard standing falls by 20, and the heat drops to 20.
- **A clean shelf** cools the heat by 10 and raises guard standing by 2.

If guard standing reaches 0, the guard shuts the shop and the week ends.

## The smuggler

From the first evening, the smuggler calls six evenings in ten (`week/smuggler.py`)
with three of one illicit ware: shadow dust, or three times in ten a cursed relic. The
bundle costs the wares' cost (30c for dust, 54c for relics) and can only be bought
whole. The wares go on a shelf like any other.

## Levels and experience

A week earns one point of experience for each day traded, and one for each faction at
75 or more when it ends: at most 10 a week (`progress.py`). Level 2 takes 2 points,
level 3 takes 4 more, level 4 takes 6 more, and so on, up to level 7 (42 in all, about
five good weeks). The level opens wares and shelves and changes nothing else. In Number
Go Up, the character's level is used instead.

## Classic

The old Storefront's single day, unchanged (`classic/`): bread, cheese, candles and
rope; three stars; its own best score. Old Storefront scores in Number Go Up count as
Classic's. It earns no experience, and neither mode gives prizes yet.

## Tuning

The numbers were tuned with a bot (not part of the repository) playing 20 weeks a row
at levels 1, 3, 5 and 7. The bot reacts once a second (or every 2 s, for a slower
player); it shelves by expected profit per visitor and orders by yesterday's sales. The
tuning aimed at three things:

- **Honest play rises with the level.** At 1 s, a week makes about 810, 800, 980 and
  1050 coin at levels 1, 3, 5 and 7. At 2 s, about 690, 650, 750 and 770.
- **Smuggling is a gamble that pays a little.** Smuggling every bundle makes about
  5–20% more on average, with a much wider spread. At levels 3–5, the guard shuts the
  shop in 2 to 5 weeks of 20. Taking illicit wares off the shelves once the heat passes
  30, and shelving a guard ware to keep the guard sweet, avoids nearly every inspection.
- **The changes made in tuning:** the heat from a sale went from 15 to 10 (at 15, two
  sales were enough to draw an inspection, and smuggling always lost). Shadow dust went
  from 30 to 36 and the cursed relic from 50 to 60.

The phone lays the shop out upright (`week/layout.py`): the shelves in up to two rows
of three, each with its crate button under it, then the counter, the deal, the
standings, the queue, and the till at the bottom. In the evening, the deal's place
holds Open shop, and the queue's holds the day's summary and the smuggler.

The day, the evening and the week's end are each a page of AlloEngine's pieces (`drawing/`): a
shelf or a button says how it's drawn and what a press on it does.

## Records

Each mode keeps its top 10 scores, each with the day it was played. A win always pops
them up (arcadeshell's records), the new game marked and the other mode's a pick away;
any other game does if it places, so the first ten games of a mode always do, then only
the ones that make the top 10.
