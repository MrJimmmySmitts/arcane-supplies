"""The shopkeeper's progress on their own: experience from weeks, and levels (no toolkit).

Each week earns a point of experience for each day traded and one for each
faction that thinks highly of the shop when it ends (:func:`xp_earned`); the
classic earns none. Level ``n`` takes :func:`xp_for` it, each level a little
further than the last, up to :data:`TOP`, the level of the last shelf
(:data:`~arcanesupplies.week.wares.SHELF_LEVELS`).
"""

from __future__ import annotations

from dataclasses import dataclass

from arcanesupplies.classic.store import Store
from arcanesupplies.week.game import Week
from arcanesupplies.week.wares import SHELF_LEVELS

STEP = 2  # level 2 takes 2, level 3 4 more, level 4 6 more, ...
TOP = SHELF_LEVELS[-1]
"""The highest level."""


def xp_earned(game: Store | Week) -> int:
    """Return the experience ``game`` earns: its days traded and trust (none in the classic)."""
    return len(game.takings) + game.trusted if isinstance(game, Week) else 0


def xp_for(level: int) -> int:
    """Return the experience it takes to reach ``level`` (none for level 1 or below)."""
    steps = max(min(level, TOP) - 1, 0)
    return STEP * steps * (steps + 1) // 2


def level_for(xp: int) -> int:
    """Return the level ``xp`` experience reaches."""
    level = 1
    while level < TOP and xp >= xp_for(level + 1):
        level += 1
    return level


@dataclass(frozen=True)
class Progress:
    """Where the shopkeeper is: their experience, level, and how far into the next."""

    xp: int

    @property
    def level(self) -> int:
        """Return the level the experience reaches."""
        return level_for(self.xp)

    @property
    def top(self) -> bool:
        """Return whether the shopkeeper is at the highest level."""
        return self.level >= TOP

    @property
    def into(self) -> tuple[int, int]:
        """Return (experience into this level, what the next takes); (0, 0) at the top."""
        if self.top:
            return 0, 0
        start = xp_for(self.level)
        return self.xp - start, xp_for(self.level + 1) - start
