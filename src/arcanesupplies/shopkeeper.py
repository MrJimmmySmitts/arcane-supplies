"""Who keeps the shop: a :class:`Shopkeeper` and their level (no toolkit).

The level opens wares and shelves (:mod:`arcanesupplies.week.wares`). On its own,
the game raises it from the weeks kept (:mod:`arcanesupplies.progress`); an app
may bring its own (such as a character's level) instead.
"""

from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True)
class Shopkeeper:
    """The shopkeeper's level."""

    level: int = 1
