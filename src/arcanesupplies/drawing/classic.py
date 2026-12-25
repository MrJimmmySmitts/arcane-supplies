"""The classic shop as a page: shelves, the counter, the queue and the door, in plain frames.

There's no art, on purpose: each shelf is a frame with its stock as pips, each
customer a placeholder box with what they want over it and a bar for their
patience, and the door a placeholder. A shelf or a button draws itself and answers a press.
"""

from __future__ import annotations

from functools import cache, partial
from typing import TYPE_CHECKING

from arcadekit.vector import Vec
from arcadeshell.records import clock_text
from hudkit.pieces import Page, Piece
from hudkit.place import Box, Place
from sketchkit.palette import Palette
from sketchkit.sketch import Point, Sketch

from arcanesupplies.classic.goods import GOODS, MOST_STOCK, STARS, Good, Note
from arcanesupplies.drawing.parts import SMALL, Fixture, button, frame, patience, served

if TYPE_CHECKING:
    from arcanesupplies.classic.layout import StoreLayout
    from arcanesupplies.classic.store import Store

PIP = 0.62  # a stock pip's size
PIPS_ACROSS = 4
TAG = 1.0  # the height of the tag over a customer
STAR = "★"
NO_STAR = "☆"


@cache
def store_page(layout: StoreLayout) -> Page[Store]:
    """Return the shop laid out as ``layout``."""
    pieces: list[Piece[Store]] = []
    for index, box in enumerate(layout.shelves):
        pieces += [GoodShelf(index, box), Crate(index, layout.orders[index])]
    door = layout.door
    return Page((
        *pieces,
        Fixture("counter", Place.fixed(layout.counter), _counter),
        Fixture("deal", Place.fixed(layout.deal), _deal),
        AskMore("haggle", Place.fixed(layout.haggle)),
        SendOff("away", Place.fixed(layout.away)),
        *(() if door is None else (Fixture("door", Place.fixed(door), _door),)),
        *(Fixture(f"spot {n}", Place.fixed(box), partial(_customer, place=n),
                  shown=partial(_waiting, place=n)) for n, box in enumerate(layout.spots)),
        Fixture("status", None, _status),
        Fixture("closed", Place.fixed(layout.closed), _closed, shown=lambda game: game.over),
    ))  # fmt: skip


def draw(sketch: Sketch, game: Store) -> None:
    """Draw the shop: shelves, counter, the deal, the queue, the door and the status line."""
    sketch.frame(0, 0, game.width, game.height)
    store_page(game.layout).draw(sketch, _all(game), game)


def press(game: Store, at: Point) -> None:
    """Press what's at ``at``, if anything is."""
    store_page(game.layout).press(at, _all(game), game)


def _all(game: Store) -> Box:
    return Box(0.0, 0.0, game.width, game.height)


class GoodShelf(Piece["Store"]):
    """A shelf of the classic's: a press hands its good to the customer at the front."""

    def __init__(self, index: int, box: Box) -> None:
        """Be the shop's shelf ``index``, at ``box``."""
        super().__init__(f"shelf {index}", Place.fixed(box))
        self.index = index

    def draw(self, sketch: Sketch, box: Box, game: Store) -> None:
        """Draw its good, price and stock, a pip each (the picked one framed twice)."""
        colours = sketch.colours
        good = GOODS[self.index]
        frame(sketch, box, colours.border, picked=self.index == game.picked)
        middle = box.centre.x
        size = sketch.points(SMALL)
        sketch.text(middle, box.y + 0.7, good.label, points=size, bold=True)
        sketch.text(middle, box.y + 1.5, f"{good.price}c", colour=colours.muted,
                    points=size * 0.85)  # fmt: skip
        stock = game.stock[good]
        gap = 0.3
        across = PIPS_ACROSS * PIP + (PIPS_ACROSS - 1) * gap
        for pip in range(MOST_STOCK):
            row, column = divmod(pip, PIPS_ACROSS)
            x = middle - across / 2 + column * (PIP + gap)
            y = box.y + 2.4 + row * (PIP + gap)
            fill = good_colour(good, colours) if pip < stock else colours.track
            sketch.box(x, y, PIP, PIP, fill=fill, radius=0.12)
        if not stock:
            sketch.text(middle, box.y + 4.6, "Sold out", colour=colours.red, points=size,
                        bold=True)  # fmt: skip

    def press(self, at: Point, box: Box, game: Store) -> None:
        """Hand it over."""
        del at, box
        game.hand_over(self.index)


class Crate(Piece["Store"]):
    """The button under a shelf of the classic's: a crate of its good."""

    def __init__(self, index: int, box: Box) -> None:
        """Be the button of shelf ``index``, at ``box``."""
        super().__init__(f"order {index}", Place.fixed(box))
        self.index = index

    def draw(self, sketch: Sketch, box: Box, game: Store) -> None:
        """Draw what the crate costs, or when it's due."""
        good = GOODS[self.index]
        if good in game.arriving:
            due = game.arriving[good] - game.seconds
            button(sketch, box, f"Arriving {max(due, 0):.0f}s", lit=True)
        else:
            button(sketch, box, f"Order {good.crate_cost}c")

    def press(self, at: Point, box: Box, game: Store) -> None:
        """Order it."""
        del at, box
        game.order(self.index)


class AskMore(Piece["Store"]):
    """The classic's button that asks the customer at the front for more."""

    def draw(self, sketch: Sketch, box: Box, game: Store) -> None:
        """Draw it, if there's anyone to ask."""
        if _dealing(game):
            button(sketch, box, "Haggle")

    def press(self, at: Point, box: Box, game: Store) -> None:
        """Ask."""
        del at, box
        game.haggle()


class SendOff(Piece["Store"]):
    """The classic's button that sends the customer at the front off."""

    def draw(self, sketch: Sketch, box: Box, game: Store) -> None:
        """Draw it, if there's anyone to send."""
        if _dealing(game):
            button(sketch, box, "Turn away")

    def press(self, at: Point, box: Box, game: Store) -> None:
        """Send them off."""
        del at, box
        game.turn_away()


def good_colour(good: Good, colours: Palette) -> str:
    """Return a good's colour (its pips and its customers' tags)."""
    shades = {
        Good.BREAD: colours.amber,
        Good.CHEESE: colours.green,
        Good.CANDLES: colours.purple,
        Good.ROPE: colours.primary,
    }
    return shades[good]


def note_text(game: Store) -> str:
    """Return what the shop says about what just happened ("" if nothing)."""
    note = game.showing
    good = game.note_good.label.lower() if game.note_good is not None else ""
    coin = game.note_coin
    words = {
        Note.SOLD: f"Sold the {good} for {coin}c",
        Note.HAGGLED: f"They'll pay {coin}c",
        Note.HUFF: "Too much! They left without buying",
        Note.WRONG: f"Not that: they want {good}",
        Note.OUT: f"Out of {good}: order a crate, or turn them away",
        Note.NO_ONE: "No one's at the counter",
        Note.TURNED_AWAY: "Turned away",
        Note.WALKED: "A customer gave up and walked out",
        Note.ORDERED: f"Ordered a crate of {good} for {coin}c",
        Note.ON_WAY: f"A crate of {good} is on its way",
        Note.FULL: f"The {good} shelf is full enough",
        Note.BROKE: f"A crate of {good} costs {coin}c",
    }
    return words[note] if note is not None else ""


def _dealing(game: Store) -> bool:
    return game.front is not None and not game.over


def _counter(sketch: Sketch, box: Box, game: Store) -> None:
    del game
    colours = sketch.colours
    sketch.box(*box.sides, fill=colours.track, line=colours.border, radius=0.2)
    sketch.text(*box.centre, "Counter", colour=colours.muted,
                points=sketch.points(min(SMALL * 0.8, box.height * 0.8)))  # fmt: skip


def _deal(sketch: Sketch, box: Box, game: Store) -> None:
    """Draw what the front customer wants and offers (its buttons are pieces of their own)."""
    colours = sketch.colours
    sketch.box(*box.sides, line=colours.border, radius=0.3)
    middle = box.centre.x
    size = sketch.points(SMALL)
    front = game.front
    if front is None or game.over:
        words = "Closed" if game.over else "Waiting for customers"
        sketch.text(middle, box.y + 1.4, words, colour=colours.muted, points=size)
        return
    sketch.text(middle, box.y + 0.7, f"Wants {front.good.label.lower()}", points=size, bold=True)
    offer = f"Offers {front.offer}c  (price {front.good.price}c)"
    sketch.text(middle, box.y + 1.6, offer, colour=colours.muted, points=size * 0.9)


def _door(sketch: Sketch, box: Box, game: Store) -> None:
    del game
    sketch.placeholder(*box.sides, "Door")


def _waiting(game: Store, place: int) -> bool:
    """Return whether anyone's at ``place`` (once it's shut, the summary stands there)."""
    return place < len(game.queue) and not game.over


def _customer(sketch: Sketch, box: Box, game: Store, place: int) -> None:
    colours = sketch.colours
    customer = game.queue[place]
    sketch.box(box.x, box.y, box.width, TAG, fill=good_colour(customer.good, colours), radius=0.2)
    sketch.text(box.centre.x, box.y + TAG / 2, customer.good.label, colour=colours.on_primary,
                points=sketch.points(SMALL * 0.8), bold=True)  # fmt: skip
    body = box.y + TAG + 0.25
    patience(sketch, box, body, customer.mood)
    top = body + 0.55
    sketch.placeholder(box.x, top, box.width, box.bottom - top)
    if place == 0:
        served(sketch, box)


def _status(sketch: Sketch, box: Box, game: Store) -> None:
    del box
    colours = sketch.colours
    layout = game.layout
    sketch.line(Vec(1.0, layout.rule), Vec(game.width - 1.0, layout.rule),
                colour=colours.border, width=1.0)  # fmt: skip
    size = sketch.points(SMALL)
    stars = STAR * max(game.stars, 0) + NO_STAR * (STARS - max(game.stars, 0))
    sketch.text(*layout.till, f"Till {game.coin}c", points=size, bold=True)
    sketch.text(*layout.stars, stars, colour=colours.amber, points=size)
    note = note_text(game)
    if note:
        sketch.text(*layout.note, note, colour=colours.primary, points=size)
    clock = f"Closes in {clock_text(game.left)}"
    sketch.text(*layout.clock, clock, colour=colours.muted, points=size)


def _closed(sketch: Sketch, box: Box, game: Store) -> None:
    """Draw the day's summary, once the shop's shut."""
    colours = sketch.colours
    sketch.box(*box.sides, line=colours.border, fill=colours.surface, radius=0.4)
    middle = box.centre.x
    size = sketch.points(SMALL * 1.2)
    title = "Closed for the day" if game.closed else "Out of stars: the shop shut early"
    sketch.text(middle, box.y + 1.3, title, points=size, bold=True)
    made = f"Made {game.score}c  ·  served {game.served} of {game.visitors}"
    sketch.text(middle, box.y + 3.0, made, points=size * 0.9)
    again = "New game for a new day" if game.layout.touch else "Enter for a new day"
    sketch.text(middle, box.y + 4.7, again, colour=colours.muted, points=size * 0.85)
