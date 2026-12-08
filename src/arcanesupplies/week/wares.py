"""What the magic shop sells, who wants it, and what a level opens (no toolkit).

Each :class:`Ware` belongs to a :class:`Faction`, whose customers ask for it. The
lawful wares open with the shopkeeper's level (:func:`opened`); the phoenix
feather also needs the mage guild's trust. The illicit wares are never ordered:
only the smuggler sells them (:mod:`~arcanesupplies.week.smuggler`), and only
hooded strangers buy them. The level also gives the shop its shelves
(:func:`shelves_for`).
"""

from __future__ import annotations

from enum import Enum

TRUSTED = 70  # the guild standing the phoenix feather needs


class Faction(Enum):
    """Who a customer is: (key, name)."""

    GUILD = ("guild", "Mage guild")
    TOWNSFOLK = ("townsfolk", "Townsfolk")
    GUARD = ("guard", "Town guard")
    HOODED = ("hooded", "Hooded stranger")

    def __init__(self, key: str, label: str) -> None:
        """Unpack the member's value into named attributes."""
        self.key = key
        self.label = label


FACTIONS = (Faction.GUILD, Faction.TOWNSFOLK, Faction.GUARD)
"""The factions the shop has a standing with (hooded strangers keep no account)."""


class Ware(Enum):
    """Something the shop sells: (key, name, price, cost to the shop, faction, level it opens)."""

    SALVE = ("salve", "Healing salve", 6, 3, Faction.TOWNSFOLK, 1)
    CANDLES = ("candles", "Warding candles", 8, 4, Faction.TOWNSFOLK, 1)
    CRYSTAL = ("crystal", "Mana crystal", 14, 7, Faction.GUILD, 1)
    CHARM = ("charm", "Lucky charm", 10, 5, Faction.TOWNSFOLK, 2)
    SCROLL = ("scroll", "Spell scroll", 20, 10, Faction.GUILD, 3)
    OIL = ("oil", "Blade oil", 12, 6, Faction.GUARD, 3)
    TINCTURE = ("tincture", "Truth tincture", 18, 9, Faction.GUARD, 4)
    FEATHER = ("feather", "Phoenix feather", 35, 18, Faction.GUILD, 6)
    DUST = ("dust", "Shadow dust", 36, 10, Faction.HOODED, 1)
    RELIC = ("relic", "Cursed relic", 60, 18, Faction.HOODED, 1)

    def __init__(  # noqa: PLR0917 - an enum member's value is unpacked by position
        self, key: str, label: str, price: int, cost: int, faction: Faction, opens_at: int
    ) -> None:
        """Unpack the member's value into named attributes."""
        self.key = key
        self.label = label
        self.price = price
        self.cost = cost
        self.faction = faction
        self.opens_at = opens_at

    @property
    def illicit(self) -> bool:
        """Return whether it's against the law (only the smuggler sells it)."""
        return self.faction is Faction.HOODED


WARES = tuple(Ware)
LAWFUL = tuple(ware for ware in WARES if not ware.illicit)
SHELVES_FIRST = 3
SHELF_LEVELS = (3, 5, 7)  # a shelf more at each


def opened(level: int, guild: int = 0) -> tuple[Ware, ...]:
    """Return the lawful wares a shopkeeper of ``level`` can order (``guild``: its standing)."""
    return tuple(
        ware
        for ware in LAWFUL
        if ware.opens_at <= level and (ware is not Ware.FEATHER or guild >= TRUSTED)
    )


def shelves_for(level: int) -> int:
    """Return how many shelves a shopkeeper of ``level`` has."""
    return SHELVES_FIRST + sum(level >= at for at in SHELF_LEVELS)
