"""The evening as a page: the shelves to fill, crates to order, the day gone, the smuggler.

Also the week's end, once it's over: what was made, day by day.
"""

from __future__ import annotations

from functools import cache
from typing import TYPE_CHECKING

from hudkit.pieces import Page, Piece
from hudkit.place import Box, Place
from sketchkit.sketch import Point, Sketch

from arcanesupplies.drawing.day import status
from arcanesupplies.drawing.parts import SMALL, Fixture, Shelf, button, standings
from arcanesupplies.drawing.said import said
from arcanesupplies.week.day import DAYS

if TYPE_CHECKING:
    from arcanesupplies.week.game import Week
    from arcanesupplies.week.layout import WeekLayout


@cache
def evening_page(layout: WeekLayout) -> Page[Week]:
    """Return the shop in the evening, laid out as ``layout``."""
    pieces: list[Piece[Week]] = []
    for index, box in enumerate(layout.shelves):
        pieces += [ToFill(index, box), Order(index, layout.orders[index])]
    return Page((
        *pieces,
        Fixture("standings", Place.fixed(layout.standings), standings),
        Fixture("summary", Place.fixed(layout.summary), _summary),
        Fixture("smuggler", Place.fixed(layout.smuggler), _smuggler),
        Buy("buy", Place.fixed(layout.buy)),
        OpenShop("open", Place.fixed(layout.open)),
        Fixture("status", None, _status),
    ))  # fmt: skip


@cache
def over_page(layout: WeekLayout) -> Page[Week]:
    """Return the week's end, laid out as ``layout``: the shelves as they were, and what's made."""
    left, right = layout.summary, layout.smuggler
    across = Box(left.x, left.y, right.right - left.x, left.height)
    return Page((
        *(Shelf(index, box) for index, box in enumerate(layout.shelves)),
        Fixture("standings", Place.fixed(layout.standings), standings),
        Fixture("the week", Place.fixed(across), _week),
        Fixture("status", None, _closed),
    ))  # fmt: skip


class ToFill(Shelf):
    """A shelf in the evening: a press puts the next ware on it."""

    def press(self, at: Point, box: Box, game: Week) -> None:
        """Change its ware."""
        del at, box
        game.change(self.index)

    def back(self, game: Week) -> None:
        """Change its ware the other way round (the second button)."""
        game.change(self.index, -1)


class Order(Piece["Week"]):
    """The button under a shelf in the evening: a crate of its ware for the morning."""

    def __init__(self, index: int, box: Box) -> None:
        """Be the button of shelf ``index``, at ``box``."""
        super().__init__(f"order {index}", Place.fixed(box))
        self.index = index

    def draw(self, sketch: Sketch, box: Box, game: Week) -> None:
        """Draw what it costs and how many are coming (nothing, if none can be ordered)."""
        ware = game.shop.shelves[self.index]
        if ware is None or ware.illicit:
            return
        coming = game.shop.ordered.get(ware, 0)
        words = f"Order {game.shop.crate_cost(ware)}c"
        button(sketch, box, f"{words} · {coming} coming" if coming else words, lit=bool(coming))

    def press(self, at: Point, box: Box, game: Week) -> None:
        """Order it."""
        del at, box
        game.order(self.index)


class Buy(Piece["Week"]):
    """The button that buys the smuggler's bundle."""

    def draw(self, sketch: Sketch, box: Box, game: Week) -> None:
        """Draw it, if they called."""
        if game.offer is not None:
            button(sketch, box, "Buy (the guard won't like it)")

    def press(self, at: Point, box: Box, game: Week) -> None:
        """Buy it."""
        del at, box
        game.buy()


class OpenShop(Piece["Week"]):
    """The button that ends the evening and opens the shop for the next day."""

    def draw(self, sketch: Sketch, box: Box, game: Week) -> None:
        """Draw it."""
        button(sketch, box, f"Open for day {game.number + 1}", lit=True)

    def press(self, at: Point, box: Box, game: Week) -> None:
        """Open."""
        del at, box
        game.open_shop()


def _panel(sketch: Sketch, box: Box, lines: list[tuple[str, bool]]) -> None:
    """Draw a framed panel with ``lines`` of words (bold where marked) from the top."""
    colours = sketch.colours
    sketch.box(*box.sides, line=colours.border, fill=colours.surface, radius=0.3)
    size = sketch.points(min(SMALL, box.width / 16))
    for row, (words, bold) in enumerate(lines):
        colour = None if bold else colours.muted
        sketch.text(box.centre.x, box.y + 0.8 + row * 0.95, words, colour=colour, points=size,
                    bold=bold)  # fmt: skip


def _summary(sketch: Sketch, box: Box, game: Week) -> None:
    day = game.day
    _panel(sketch, box, [
        (f"Day {game.number} closed", True),
        (f"Took {day.taken}c", False),
        (f"Served {day.served} of {day.visitors}", False),
    ])  # fmt: skip


def _smuggler(sketch: Sketch, box: Box, game: Week) -> None:
    offer = game.offer
    if offer is None:
        _panel(sketch, box, [("The back door", True), ("No one called tonight", False)])
        return
    _panel(sketch, box, [
        ("A smuggler calls", True),
        (f"{offer.count} {offer.ware.label.lower()} for {offer.price}c", False),
        (f"Hooded strangers pay {offer.ware.price}c each", False),
    ])  # fmt: skip


def _status(sketch: Sketch, box: Box, game: Week) -> None:
    del box
    hint = "Tap a shelf to change it" if game.layout.touch else "Click a shelf to change it"
    note = said(game.note, game.note_ware, game.note_coin) or hint
    status(sketch, game, note, f"Evening {game.number}/{DAYS}")


def _week(sketch: Sketch, box: Box, game: Week) -> None:
    """Draw what each day made."""
    title = f"The guard shut the shop on day {game.number}" if game.shut else "The week is done"
    days = "  ".join(f"{taken}c" for taken in game.takings)
    again = "New game for a new week" if game.layout.touch else "Enter for a new week"
    _panel(sketch, box, [
        (title, True),
        (f"Made {game.score}c", True),
        (f"Each day: {days}", False),
        (again, False),
    ])  # fmt: skip


def _closed(sketch: Sketch, box: Box, game: Week) -> None:
    del box
    status(sketch, game, "", "Closed")
