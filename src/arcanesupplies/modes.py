"""The two modes, the Week and Classic, and making a game of either (no toolkit).

The Week is the game: first, and what's picked until another is. Classic, the
old Storefront's single day, stays beside it as a separate mode, with its own
best score. Either is laid out wide (the computer) or upright (``tall``, a phone).
"""

from __future__ import annotations

from arcanesupplies.classic.layout import TALL, WIDE
from arcanesupplies.classic.store import Store
from arcanesupplies.shopkeeper import Shopkeeper
from arcanesupplies.week.game import Week

WEEK = "week"
CLASSIC = "classic"
MODES = ((WEEK, "Week"), (CLASSIC, "Classic"))
"""(key, name) for each mode, the Week first."""


def make(
    seed: int, mode: str, shopkeeper: Shopkeeper | None = None, *, tall: bool = False
) -> Store | Week:
    """Return a new game of ``mode`` (the Week for anything but :data:`CLASSIC`).

    ``shopkeeper`` brings the level, which opens wares and shelves in the Week (the
    classic has none).
    """
    if mode == CLASSIC:
        return Store(seed, TALL if tall else WIDE)
    return Week(seed, (shopkeeper or Shopkeeper()).level, tall=tall)


def make_tall(seed: int, mode: str, shopkeeper: Shopkeeper | None = None) -> Store | Week:
    """Return a new game of ``mode``, laid out upright for a phone."""
    return make(seed, mode, shopkeeper, tall=True)
