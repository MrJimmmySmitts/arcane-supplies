"""What the week's day and evening both draw: shelves, buttons and the standings."""

from __future__ import annotations

from sketchkit.palette import Palette
from sketchkit.sketch import Sketch

from arcanesupplies.classic.layout import Box
from arcanesupplies.week.game import Week
from arcanesupplies.week.shop import MOST_HEAT, MOST_STANDING, MOST_STOCK
from arcanesupplies.week.wares import FACTIONS, Faction

SMALL = 0.55  # text, in units
BAR = 0.3  # a bar's height


def faction_colour(faction: Faction, colours: Palette) -> str:
    """Return a faction's colour (its wares, its customers and its standing)."""
    shades = {
        Faction.TOWNSFOLK: colours.green,
        Faction.GUILD: colours.purple,
        Faction.GUARD: colours.amber,
        Faction.HOODED: colours.red,
    }
    return shades[faction]


def button(sketch: Sketch, box: Box, words: str, *, lit: bool = False) -> None:
    """Draw a button: a rounded frame (filled when ``lit``) with ``words`` in it."""
    colours = sketch.colours
    fill = colours.primary_soft if lit else None
    sketch.box(box.left, box.top, box.width, box.height, line=colours.border, fill=fill,
               radius=0.25)  # fmt: skip
    sketch.text(*box.middle, words, points=sketch.points(min(SMALL * 0.85, box.height * 0.5)))


def bar(sketch: Sketch, x: float, y: float, width: float, *, part: float, colour: str) -> None:
    """Draw a bar ``width`` long, filled ``part`` (0 to 1) of the way in ``colour``."""
    sketch.box(x, y, width, BAR, fill=sketch.colours.track, radius=BAR / 2)
    if part > 0:
        sketch.box(x, y, width * min(part, 1.0), BAR, fill=colour, radius=BAR / 2)


def shelf(sketch: Sketch, game: Week, index: int) -> None:
    """Draw shelf ``index``: its ware, price and stock (the picked one framed twice)."""
    colours = sketch.colours
    box = game.layout.shelves[index]
    ware = game.shop.shelves[index]
    picked = index == game.picked
    edge = colours.red if ware is not None and ware.illicit else colours.border
    sketch.box(box.left, box.top, box.width, box.height,
               line=colours.primary if picked else edge, radius=0.3)  # fmt: skip
    if picked:
        inset = 0.1
        sketch.box(box.left + inset, box.top + inset, box.width - 2 * inset,
                   box.height - 2 * inset, line=colours.primary, radius=0.25)  # fmt: skip
    middle = box.left + box.width / 2
    size = sketch.points(min(SMALL, box.width / 12))
    if ware is None:
        sketch.text(middle, box.top + box.height / 2, "Empty", colour=colours.faint, points=size)
        return
    sketch.text(middle, box.top + 0.7, ware.label, points=size, bold=True)
    sketch.text(middle, box.top + 1.4, f"{ware.price}c", colour=colours.muted, points=size * 0.9)
    stock = game.shop.stock[ware]
    width = box.width - 0.8
    bar(sketch, box.left + 0.4, box.top + 2.0, width, part=stock / MOST_STOCK,
        colour=faction_colour(ware.faction, colours))  # fmt: skip
    words = f"{stock} in stock" if stock else "Sold out"
    sketch.text(middle, box.top + 2.75, words, colour=colours.muted if stock else colours.red,
                points=size * 0.85)  # fmt: skip


def standings(sketch: Sketch, game: Week) -> None:
    """Draw each faction's standing and the heat, a bar each."""
    colours = sketch.colours
    box = game.layout.standings
    sketch.box(box.left, box.top, box.width, box.height, line=colours.border, radius=0.3)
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
        y = box.top + 0.2 + pitch * (row + 0.5)
        sketch.text(box.left + label / 2, y, name, colour=colours.muted, points=size)
        across = box.width - label - 0.4
        bar(sketch, box.left + label, y - BAR / 2, across, part=part, colour=colour)
