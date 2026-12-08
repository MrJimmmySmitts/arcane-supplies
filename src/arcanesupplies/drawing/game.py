"""Either mode drawn, for the spec: the week (by day, in the evening, or over) or the classic."""

from __future__ import annotations

from sketchkit.sketch import Sketch

from arcanesupplies.classic.store import Store
from arcanesupplies.drawing import classic
from arcanesupplies.drawing.day import draw_day
from arcanesupplies.drawing.evening import draw_evening, draw_over
from arcanesupplies.week.game import Week


def draw_game(sketch: Sketch, game: Store | Week) -> None:
    """Draw ``game``, whichever mode and part of the week it's in."""
    if not isinstance(game, Week):
        classic.draw(sketch, game)
        return
    sketch.frame(0, 0, game.width, game.height)
    if game.over:
        draw_over(sketch, game)
    elif game.evening:
        draw_evening(sketch, game)
    else:
        draw_day(sketch, game)
