"""The evening drawn: the shelves to fill, crates to order, the day gone, the smuggler.

Also the week's end, once it's over: what was made, day by day.
"""

from __future__ import annotations

from sketchkit.sketch import Sketch

from arcanesupplies.classic.layout import Box
from arcanesupplies.drawing.day import status
from arcanesupplies.drawing.parts import SMALL, button, shelf, standings
from arcanesupplies.drawing.said import said
from arcanesupplies.week.game import DAYS, Week


def _panel(sketch: Sketch, box: Box, lines: list[tuple[str, bool]]) -> None:
    """Draw a framed panel with ``lines`` of words (bold where marked) from the top."""
    colours = sketch.colours
    sketch.box(box.left, box.top, box.width, box.height, line=colours.border,
               fill=colours.surface, radius=0.3)  # fmt: skip
    middle = box.left + box.width / 2
    size = sketch.points(min(SMALL, box.width / 16))
    for row, (words, bold) in enumerate(lines):
        colour = None if bold else colours.muted
        sketch.text(middle, box.top + 0.8 + row * 0.95, words, colour=colour, points=size,
                    bold=bold)  # fmt: skip


def _order(sketch: Sketch, game: Week, index: int) -> None:
    ware = game.shop.shelves[index]
    box = game.layout.orders[index]
    if ware is None or ware.illicit:
        return
    coming = game.shop.ordered.get(ware, 0)
    words = f"Order {game.shop.crate_cost(ware)}c"
    button(sketch, box, f"{words} · {coming} coming" if coming else words, lit=bool(coming))


def _smuggler(sketch: Sketch, game: Week) -> None:
    layout = game.layout
    offer = game.offer
    if offer is None:
        lines = [("The back door", True), ("No one called tonight", False)]
        _panel(sketch, layout.smuggler, lines)
        return
    lines = [
        ("A smuggler calls", True),
        (f"{offer.count} {offer.ware.label.lower()} for {offer.price}c", False),
        (f"Hooded strangers pay {offer.ware.price}c each", False),
    ]
    _panel(sketch, layout.smuggler, lines)
    button(sketch, layout.buy, "Buy (the guard won't like it)")


def draw_evening(sketch: Sketch, game: Week) -> None:
    """Draw an evening at the shop."""
    for index in range(len(game.shop.shelves)):
        shelf(sketch, game, index)
        _order(sketch, game, index)
    standings(sketch, game)
    day = game.day
    _panel(sketch, game.layout.summary, [
        (f"Day {game.number} closed", True),
        (f"Took {day.taken}c", False),
        (f"Served {day.served} of {day.visitors}", False),
    ])  # fmt: skip
    _smuggler(sketch, game)
    button(sketch, game.layout.open, f"Open for day {game.number + 1}", lit=True)
    hint = "Tap a shelf to change it" if game.layout.touch else "Click a shelf to change it"
    note = said(game.note, game.note_ware, game.note_coin) or hint
    status(sketch, game, note, f"Evening {game.number}/{DAYS}")


def draw_over(sketch: Sketch, game: Week) -> None:
    """Draw the week's end: the shelves as they were, and what each day made."""
    for index in range(len(game.shop.shelves)):
        shelf(sketch, game, index)
    standings(sketch, game)
    title = f"The guard shut the shop on day {game.number}" if game.shut else "The week is done"
    days = "  ".join(f"{taken}c" for taken in game.takings)
    again = "New game for a new week" if game.layout.touch else "Enter for a new week"
    box = game.layout.summary
    wide = Box(box.left, box.top, game.layout.smuggler.left + game.layout.smuggler.width
               - box.left, box.height)  # fmt: skip
    _panel(sketch, wide, [
        (title, True),
        (f"Made {game.score}c", True),
        (f"Each day: {days}", False),
        (again, False),
    ])  # fmt: skip
    status(sketch, game, "", "Closed")
