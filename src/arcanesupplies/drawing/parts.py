"""What the shop's pages are made of: shelves, buttons, bars, and what's only looked at.

A shelf or a button is a piece (:mod:`hudkit.pieces`): a class that says how it's drawn and
what a press on it does, so the two are never in different places. Anything else on a page is
a :class:`Fixture`.
"""

from __future__ import annotations

from typing import TYPE_CHECKING

from hudkit.pieces import G_contra, Piece
from hudkit.place import Box, Place
from sketchkit.palette import Palette
from sketchkit.sketch import Sketch

from arcanesupplies.week.shop import MOST_HEAT, MOST_STANDING, MOST_STOCK
from arcanesupplies.week.wares import FACTIONS, Faction

if TYPE_CHECKING:
    from arcanesupplies.week.game import Week

SMALL = 0.55  # text, in units
BAR = 0.3  # a bar's height
INSET = 0.1  # the picked shelf's second frame, inside its first


class Fixture(Piece[G_contra]):
    """Something in the shop only to look at: a press goes through it."""

    def takes(self, game: G_contra) -> bool:
        """Return that the pointer never finds it."""
        del game
        return False


class Shelf(Piece["Week"]):
    """A shelf of the week's: its ware, price and stock (the picked one framed twice)."""

    def __init__(self, index: int, box: Box) -> None:
        """Be the shop's shelf ``index``, at ``box``."""
        super().__init__(f"shelf {index}", Place.fixed(box))
        self.index = index

    def draw(self, sketch: Sketch, box: Box, game: Week) -> None:
        """Draw it, an illicit ware's edged red."""
        colours = sketch.colours
        ware = game.shop.shelves[self.index]
        edge = colours.red if ware is not None and ware.illicit else colours.border
        frame(sketch, box, edge, picked=self.index == game.picked)
        middle = box.centre.x
        size = sketch.points(min(SMALL, box.width / 12))
        if ware is None:
            sketch.text(*box.centre, "Empty", colour=colours.faint, points=size)
            return
        sketch.text(middle, box.y + 0.7, ware.label, points=size, bold=True)
        sketch.text(middle, box.y + 1.4, f"{ware.price}c", colour=colours.muted, points=size * 0.9)
        stock = game.shop.stock[ware]
        bar(sketch, box.x + 0.4, box.y + 2.0, box.width - 0.8, part=stock / MOST_STOCK,
            colour=faction_colour(ware.faction, colours))  # fmt: skip
        words = f"{stock} in stock" if stock else "Sold out"
        sketch.text(middle, box.y + 2.75, words, colour=colours.muted if stock else colours.red,
                    points=size * 0.85)  # fmt: skip


def faction_colour(faction: Faction, colours: Palette) -> str:
    """Return a faction's colour (its wares, its customers and its standing)."""
    shades = {
        Faction.TOWNSFOLK: colours.green,
        Faction.GUILD: colours.purple,
        Faction.GUARD: colours.amber,
        Faction.HOODED: colours.red,
    }
    return shades[faction]


def frame(sketch: Sketch, box: Box, edge: str, *, picked: bool) -> None:
    """Draw a shelf's frame in ``edge``, or doubled if the keys point at it (``picked``)."""
    primary = sketch.colours.primary
    sketch.box(*box.sides, line=primary if picked else edge, radius=0.3)
    if picked:
        sketch.box(box.x + INSET, box.y + INSET, box.width - 2 * INSET, box.height - 2 * INSET,
                   line=primary, radius=0.25)  # fmt: skip


def button(sketch: Sketch, box: Box, words: str, *, lit: bool = False) -> None:
    """Draw a button: a rounded frame (filled when ``lit``) with ``words`` in it."""
    colours = sketch.colours
    fill = colours.primary_soft if lit else None
    sketch.box(*box.sides, line=colours.border, fill=fill, radius=0.25)
    sketch.text(*box.centre, words, points=sketch.points(min(SMALL * 0.85, box.height * 0.5)))


def bar(sketch: Sketch, x: float, y: float, width: float, *, part: float, colour: str) -> None:
    """Draw a bar ``width`` long, filled ``part`` (0 to 1) of the way in ``colour``."""
    sketch.box(x, y, width, BAR, fill=sketch.colours.track, radius=BAR / 2)
    if part > 0:
        sketch.box(x, y, width * min(part, 1.0), BAR, fill=colour, radius=BAR / 2)


def patience(sketch: Sketch, box: Box, y: float, mood: float) -> None:
    """Draw how much patience (``mood``, 0 to 1) the customer in ``box`` has left, at ``y``."""
    colours = sketch.colours
    shade = colours.green if mood > 0.5 else colours.amber if mood > 0.25 else colours.red
    bar(sketch, box.x, y, box.width, part=mood, colour=shade)


def served(sketch: Sketch, box: Box) -> None:
    """Draw the ring round the customer in ``box``, at the front of the queue."""
    sketch.box(box.x - 0.2, box.y - 0.2, box.width + 0.4, box.height + 0.4,
               line=sketch.colours.primary, radius=0.3)  # fmt: skip


def standings(sketch: Sketch, box: Box, game: Week) -> None:
    """Draw each faction's standing and the heat, a bar each."""
    colours = sketch.colours
    sketch.box(*box.sides, line=colours.border, radius=0.3)
    rows: list[tuple[str, float, str]] = [
        (faction.label, game.shop.standing[faction] / MOST_STANDING,
         faction_colour(faction, colours))
        for faction in FACTIONS
    ]  # fmt: skip
    rows.append(("Heat", game.shop.heat / MOST_HEAT, colours.red))
    pitch = (box.height - 0.4) / len(rows)
    size = sketch.points(min(SMALL * 0.8, pitch * 0.55))
    label = box.width * 0.42
    for row, (name, part, colour) in enumerate(rows):
        y = box.y + 0.2 + pitch * (row + 0.5)
        sketch.text(box.x + label / 2, y, name, colour=colours.muted, points=size)
        across = box.width - label - 0.4
        bar(sketch, box.x + label, y - BAR / 2, across, part=part, colour=colour)
