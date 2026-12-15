"""Noting a finished game in the save: its score, its best day, the experience it earns.

:func:`note` changes the :class:`~arcanesupplies.save.Save` and returns what happened
(:class:`Finished`), for the words that announce it (:mod:`arcanesupplies.words`).
"""

from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime

from recordkit.entry import Entry, utc_now

from arcanesupplies.classic.store import Store
from arcanesupplies.modes import CLASSIC, WEEK
from arcanesupplies.progress import level_for, xp_earned
from arcanesupplies.save import RANKING, Save, best
from arcanesupplies.week.game import DAYS, Week


@dataclass(frozen=True)
class Finished:
    """A game just noted: its mode and score against the best, how the week went."""

    mode: str
    score: int
    best_before: int  # 0 before the first game
    days: int  # days traded (0 in the classic)
    shut: bool  # the guard shut the shop early
    xp: int
    level_before: int
    level_after: int

    @property
    def new_best(self) -> bool:
        """Return whether it scored more than ever before."""
        return self.score > self.best_before

    @property
    def levelled(self) -> bool:
        """Return whether the shopkeeper went up a level."""
        return self.level_after > self.level_before


def note(save: Save, game: Store | Week, at: datetime | None = None) -> Finished:
    """Note ``game`` in ``save``: its score, its best day and its experience."""
    mode, days, shut = CLASSIC, 0, False
    if isinstance(game, Week):
        mode, days, shut = WEEK, len(game.takings), game.shut
        save.best_day = max([save.best_day, *game.takings])
        save.weeks += days >= DAYS and not shut
    before = best(save, mode)
    level_before = level_for(save.xp)
    xp = xp_earned(game)
    save.xp += xp
    save.played[mode] = save.played.get(mode, 0) + 1
    entry = Entry(game.score, game.seconds, won=game.won, at=at or utc_now())
    save.records.note(mode, entry, RANKING)
    return Finished(mode, game.score, before, days, shut, xp, level_before, level_for(save.xp))
