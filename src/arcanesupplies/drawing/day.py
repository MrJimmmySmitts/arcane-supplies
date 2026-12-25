"""A day of the week as a page: the shelves and their rush crates, the deal, the queue.

Plain frames, no art: each customer is a placeholder under a tag in their
faction's colour saying what they want, with a bar for their patience.
"""

from __future__ import annotations

from functools import cache, partial
from typing import TYPE_CHECKING

from arcadekit.vector import Vec
from arcadeshell.records import clock_text
from hudkit.pieces import Page, Piece
from hudkit.place import Box, Place
from sketchkit.sketch import Point, Sketch

from arcanesupplies.drawing.parts import (
    SMALL,
    Fixture,
    Shelf,
    button,
    faction_colour,
    patience,
    served,
    standings,
)
from arcanesupplies.drawing.said import said
from arcanesupplies.week.day import DAYS, watching

if TYPE_CHECKING:
    from arcanesupplies.week.game import Week
    from arcanesupplies.week.layout import WeekLayout

TAG = 1.0  # the height of the tag over a customer


@cache
def day_page(layout: WeekLayout) -> Page[Week]:
    """Return the shop by day, laid out as ``layout``."""
    pieces: list[Piece[Week]] = []
    for index, box in enumerate(layout.shelves):
        pieces += [ForSale(index, box), Rush(index, layout.orders[index])]
    return Page((
        *pieces,
        Fixture("counter", Place.fixed(layout.counter), _counter),
        Fixture("deal", Place.fixed(layout.deal), _deal),
        Haggle("haggle", Place.fixed(layout.haggle)),
        Away("away", Place.fixed(layout.away)),
        Fixture("standings", Place.fixed(layout.standings), standings),
        *(Fixture(f"spot {n}", Place.fixed(box), partial(_customer, place=n),
                  shown=partial(_waiting, place=n)) for n, box in enumerate(layout.spots)),
        Fixture("status", None, _status),
    ))  # fmt: skip


class ForSale(Shelf):
    """A shelf by day: a press hands its ware to the customer at the front."""

    def press(self, at: Point, box: Box, game: Week) -> None:
        """Hand it over."""
        del at, box
        game.picked = self.index
        game.day.hand_over(self.index)


class Rush(Piece["Week"]):
    """The button under a shelf by day: a crate of its ware now, dearly."""

    def __init__(self, index: int, box: Box) -> None:
        """Be the button of shelf ``index``, at ``box``."""
        super().__init__(f"rush {index}", Place.fixed(box))
        self.index = index

    def draw(self, sketch: Sketch, box: Box, game: Week) -> None:
        """Draw what the crate costs, or when it's due (nothing, if none can be ordered)."""
        ware = game.shop.shelves[self.index]
        if ware is None or ware.illicit:
            return
        if ware in game.day.arriving:
            due = max(game.day.arriving[ware] - game.day.seconds, 0)
            button(sketch, box, f"Arriving {due:.0f}s", lit=True)
        else:
            button(sketch, box, f"Rush {game.shop.crate_cost(ware, rush=True)}c")

    def press(self, at: Point, box: Box, game: Week) -> None:
        """Order it."""
        del at, box
        game.picked = self.index
        game.day.rush(self.index)


class Haggle(Piece["Week"]):
    """The button that asks the customer at the front for more."""

    def draw(self, sketch: Sketch, box: Box, game: Week) -> None:
        """Draw it, if they've made an offer."""
        front = game.day.front
        if front is not None and front.ware is not None:
            button(sketch, box, "Haggle")

    def press(self, at: Point, box: Box, game: Week) -> None:
        """Ask."""
        del at, box
        game.day.haggle()


class Away(Piece["Week"]):
    """The button that sends the customer at the front off."""

    def draw(self, sketch: Sketch, box: Box, game: Week) -> None:
        """Draw it, if there's anyone there."""
        front = game.day.front
        if front is not None:
            button(sketch, box, "See them out" if front.ware is None else "Turn away")

    def press(self, at: Point, box: Box, game: Week) -> None:
        """Send them off."""
        del at, box
        game.day.turn_away()


def _counter(sketch: Sketch, box: Box, game: Week) -> None:
    del game
    colours = sketch.colours
    sketch.box(*box.sides, fill=colours.track, line=colours.border, radius=0.2)


def _deal(sketch: Sketch, box: Box, game: Week) -> None:
    """Draw who's at the front and what they offer (its buttons are pieces of their own)."""
    colours = sketch.colours
    sketch.box(*box.sides, line=colours.border, radius=0.3)
    middle = box.centre.x
    size = sketch.points(SMALL)
    front = game.day.front
    if front is None:
        sketch.text(middle, box.y + 1.4, "Waiting for customers", colour=colours.muted,
                    points=size)  # fmt: skip
        return
    if front.ware is None:
        sketch.text(middle, box.y + 0.8, "A guard on patrol", points=size, bold=True)
        look = "Watching the shelves closely" if watching(game.shop) else "Just looking"
        sketch.text(middle, box.y + 1.7, look, colour=colours.muted, points=size * 0.9)
        return
    who = front.faction.label
    sketch.text(middle, box.y + 0.7, f"{who}: {front.ware.label.lower()}", points=size,
                bold=True)  # fmt: skip
    offer = f"Offers {front.offer}c  (price {front.ware.price}c)"
    sketch.text(middle, box.y + 1.6, offer, colour=colours.muted, points=size * 0.9)


def _waiting(game: Week, place: int) -> bool:
    return place < len(game.day.queue)


def _customer(sketch: Sketch, box: Box, game: Week, place: int) -> None:
    colours = sketch.colours
    customer = game.day.queue[place]
    sketch.box(box.x, box.y, box.width, TAG, fill=faction_colour(customer.faction, colours),
               radius=0.2)  # fmt: skip
    wants = customer.ware.label if customer.ware is not None else "Patrol"
    sketch.text(box.centre.x, box.y + TAG / 2, wants, colour=colours.on_primary,
                points=sketch.points(min(SMALL * 0.75, box.width / 9)), bold=True)  # fmt: skip
    body = box.y + TAG + 0.25
    patience(sketch, box, body, customer.mood)
    top = body + 0.55
    sketch.placeholder(box.x, top, box.width, box.bottom - top, customer.faction.label.split()[-1])
    if place == 0:
        served(sketch, box)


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


def _status(sketch: Sketch, box: Box, game: Week) -> None:
    del box
    day = game.day
    note = said(day.showing, day.note_ware, day.note_coin)
    status(sketch, game, note, f"Day {game.number}/{DAYS} · {clock_text(day.left)}")
