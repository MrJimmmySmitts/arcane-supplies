"""The week on screen: the page it's on now, drawn, and pressed.

The page is the day's, the evening's or, once it's over, the week's end. Each is made of
pieces that draw themselves and answer a press, so the week never works out what a click is on.
"""

from __future__ import annotations

from typing import TYPE_CHECKING

from hudkit.place import Box
from sketchkit.sketch import Point, Sketch

from arcanesupplies.drawing.day import day_page
from arcanesupplies.drawing.evening import ToFill, evening_page, over_page

if TYPE_CHECKING:
    from hudkit.pieces import Page

    from arcanesupplies.week.game import Week


def page_of(game: Week) -> Page[Week]:
    """Return the page ``game`` is on now."""
    if game.over:
        return over_page(game.layout)
    return evening_page(game.layout) if game.evening else day_page(game.layout)


def draw(sketch: Sketch, game: Week) -> None:
    """Draw it."""
    page_of(game).draw(sketch, _all(game), game)


def press(game: Week, at: Point, *, alt: bool) -> None:
    """Press what's at ``at``, if anything is (``alt``: with the second button)."""
    found = page_of(game).find(at, _all(game), game)
    if found is None:
        return
    piece, box = found
    if alt and isinstance(piece, ToFill):
        piece.back(game)
    else:
        piece.press(at, box, game)


def _all(game: Week) -> Box:
    return Box(0.0, 0.0, game.width, game.height)
