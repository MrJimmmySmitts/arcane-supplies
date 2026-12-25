"""Arcane Supplies inside another app (Number Go Up): all it takes, in one place (no toolkit).

The game itself, without the standalone save, its progress or its keeper
(:mod:`arcanesupplies.keeper`, :mod:`arcanesupplies.save`, :mod:`arcanesupplies.ledger`,
:mod:`arcanesupplies.progress`) and without the apps (:mod:`arcanesupplies.desktop`,
:mod:`arcanesupplies.phone`): the host app keeps its own player, save and menus.

- :data:`SPEC` (the shop, wide, for the desktop) and :data:`PHONE` (upright, for the
  phone): the game, for arcadeshell's screens.
- :class:`Shopkeeper` (who plays: their level).
- :func:`make` (a game of either mode), :data:`MODES`, :data:`WEEK` and
  :data:`CLASSIC` (the modes).
- :class:`Week` (the week's game), its :data:`DAYS`, a day's length :data:`DAY`, the
  :data:`START_COIN` it opens with, its :class:`Customer` and the :class:`Ware` and
  :class:`Faction` it sells and answers to.
- :class:`Store` (the classic single day), the :class:`Box` the layouts are made of (the kits')
  and its upright layout :data:`TALL`.

``tests/test_embed.py`` checks that none of this brings in the standalone app.
"""

from __future__ import annotations

from hudkit.place import Box

from arcanesupplies.classic.layout import TALL
from arcanesupplies.classic.store import Store
from arcanesupplies.modes import CLASSIC, MODES, WEEK, make
from arcanesupplies.shopkeeper import Shopkeeper
from arcanesupplies.spec import PHONE, SPEC
from arcanesupplies.week.customers import Customer
from arcanesupplies.week.day import DAY
from arcanesupplies.week.game import DAYS, Week
from arcanesupplies.week.shop import START_COIN
from arcanesupplies.week.wares import Faction, Ware

__all__ = [
    "CLASSIC",
    "DAY",
    "DAYS",
    "MODES",
    "PHONE",
    "SPEC",
    "START_COIN",
    "TALL",
    "WEEK",
    "Box",
    "Customer",
    "Faction",
    "Shopkeeper",
    "Store",
    "Ware",
    "Week",
    "make",
]
