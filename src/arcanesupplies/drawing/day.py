"""A day of the week drawn: the shelves with their rush crates, the deal, the queue, the status.

Plain frames, no art: each customer is a placeholder under a tag in their
faction's colour saying what they want, with a bar for their patience.
"""

from __future__ import annotations

from arcadekit.vector import Vec
from arcadeshell.records import clock_text
from sketchkit.sketch import Sketch

from arcanesupplies.drawing.parts import SMALL, bar, button, faction_colour, shelf, standings
from arcanesupplies.drawing.said import said
from arcanesupplies.week.customers import Customer
from arcanesupplies.week.day import watching
from arcanesupplies.week.game import DAYS, Week


def _rush(sketch: Sketch, game: Week, index: int) -> None:
    ware = game.shop.shelves[index]
    box = game.layout.orders[index]
    if ware is None or ware.illicit:
        return
    if ware in game.day.arriving:
        due = max(game.day.arriving[ware] - game.day.seconds, 0)
        button(sketch, box, f"Arriving {due:.0f}s", lit=True)
    else:
        button(sketch, box, f"Rush {game.shop.crate_cost(ware, rush=True)}c")


def _customer(sketch: Sketch, game: Week, place: int, customer: Customer) -> None:
    colours = sketch.colours
    box = game.layout.spots[place]
    middle = box.left + box.width / 2
    tag = 1.0
    sketch.box(box.left, box.top, box.width, tag,
               fill=faction_colour(customer.faction, colours), radius=0.2)  # fmt: skip
    wants = customer.ware.label if customer.ware is not None else "Patrol"
    sketch.text(middle, box.top + tag / 2, wants, colour=colours.on_primary,
                points=sketch.points(min(SMALL * 0.75, box.width / 9)), bold=True)  # fmt: skip
    body = box.top + tag + 0.25
    mood = customer.mood
    shade = colours.green if mood > 0.5 else colours.amber if mood > 0.25 else colours.red
    bar(sketch, box.left, body, box.width, part=mood, colour=shade)
    top = body + 0.55
    sketch.placeholder(box.left, top, box.width, box.top + box.height - top,
                       customer.faction.label.split()[-1])  # fmt: skip
    if place == 0:
        sketch.box(box.left - 0.2, box.top - 0.2, box.width + 0.4, box.height + 0.4,
                   line=colours.primary, radius=0.3)  # fmt: skip


def _deal(sketch: Sketch, game: Week) -> None:
    colours = sketch.colours
    layout = game.layout
    deal = layout.deal
    sketch.box(deal.left, deal.top, deal.width, deal.height, line=colours.border, radius=0.3)
    middle = deal.left + deal.width / 2
    size = sketch.points(SMALL)
    front = game.day.front
    if front is None:
        sketch.text(middle, deal.top + 1.4, "Waiting for customers", colour=colours.muted,
                    points=size)  # fmt: skip
        return
    if front.ware is None:
        sketch.text(middle, deal.top + 0.8, "A guard on patrol", points=size, bold=True)
        look = "Watching the shelves closely" if watching(game.shop) else "Just looking"
        sketch.text(middle, deal.top + 1.7, look, colour=colours.muted, points=size * 0.9)
        button(sketch, layout.away, "See them out")
        return
    who = front.faction.label
    sketch.text(middle, deal.top + 0.7, f"{who}: {front.ware.label.lower()}", points=size,
                bold=True)  # fmt: skip
    offer = f"Offers {front.offer}c  (price {front.ware.price}c)"
    sketch.text(middle, deal.top + 1.6, offer, colour=colours.muted, points=size * 0.9)
    button(sketch, layout.haggle, "Haggle")
    button(sketch, layout.away, "Turn away")


def status(sketch: Sketch, game: Week, note: str, right: str) -> None:
    """Draw the line along the bottom: the till, ``note`` and ``right``."""
    colours = sketch.colours
    layout = game.layout
    size = sketch.points(SMALL)
    sketch.line(Vec(0.6, layout.rule), Vec(game.width - 0.6, layout.rule),
                colour=colours.border, width=1.0)  # fmt: skip
    sketch.text(*layout.till, f"Till {game.shop.coin}c", points=size, bold=True)
    if note:
        sketch.text(*layout.note, note, colour=colours.primary, points=size)
    sketch.text(*layout.clock, right, colour=colours.muted, points=size)


def draw_day(sketch: Sketch, game: Week) -> None:
    """Draw a day at the shop."""
    colours = sketch.colours
    layout = game.layout
    for index in range(len(game.shop.shelves)):
        shelf(sketch, game, index)
        _rush(sketch, game, index)
    counter = layout.counter
    sketch.box(counter.left, counter.top, counter.width, counter.height, fill=colours.track,
               line=colours.border, radius=0.2)  # fmt: skip
    _deal(sketch, game)
    standings(sketch, game)
    for place, customer in enumerate(game.day.queue):
        _customer(sketch, game, place, customer)
    day = game.day
    note = said(day.showing, day.note_ware, day.note_coin)
    status(sketch, game, note, f"Day {game.number}/{DAYS} · {clock_text(day.left)}")
