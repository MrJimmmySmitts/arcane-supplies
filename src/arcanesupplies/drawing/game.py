"""Either mode drawn, for the spec: the week (by day, in the evening, or over) or the classic."""

from __future__ import annotations

from sketchkit.sketch import Sketch

from arcanesupplies.classic.store import Store
from arcanesupplies.drawing import classic, week
from arcanesupplies.week.game import Week


def draw_game(sketch: Sketch, game: Store | Week) -> None:
    """Draw ``game``, whichever mode and part of the week it's in."""
    if isinstance(game, Week):
        sketch.frame(0, 0, game.width, game.height)
        week.draw(sketch, game)
    else:
        classic.draw(sketch, game)
