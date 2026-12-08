"""The shop as it carries over from day to day: coin, stock, shelves, standings, heat.

A :class:`Shop` is what a week keeps between its days (no toolkit). Its shelves
say which wares are out front: only those can be sold, and only the illicit wares
on them are found when the guard inspects. Crates ordered in the evening arrive
overnight (:meth:`Shop.order`, :meth:`Shop.dawn`); a crate in the day is a rush,
dearer (:data:`RUSH`). Standings run 0 to 100 (:meth:`Shop.stand`); heat rises
with each illicit sale and cools overnight.
"""

from __future__ import annotations

from arcanesupplies.week.wares import FACTIONS, WARES, Faction, Ware, opened, shelves_for

START_COIN = 40
START_STOCK = 4
MOST_STOCK = 12
CRATE = 4  # wares in a crate
RUSH = 1.5  # a crate in the day costs this much more
STANDING_START = 50
MOST_STANDING = 100
COOLS = 10  # heat lost overnight
MOST_HEAT = 100


class Shop:
    """A shopkeeper of ``level``'s shop, as it opens on the first day."""

    def __init__(self, level: int = 1) -> None:
        """Open with a little coin, each shelf holding a ware the level opens, and some stock."""
        self.level = level
        self.coin = START_COIN
        self.standing = dict.fromkeys(FACTIONS, STANDING_START)
        self.heat = 0
        self.stock = dict.fromkeys(WARES, 0)
        self.ordered: dict[Ware, int] = {}  # crates coming overnight
        wares = list(self.orderable)
        self.shelves: list[Ware | None] = [
            wares[i] if i < len(wares) else None for i in range(shelves_for(level))
        ]
        for ware in self.shelved:
            self.stock[ware] = START_STOCK

    # ----- what's out -----

    @property
    def orderable(self) -> tuple[Ware, ...]:
        """Return the lawful wares the shop can order now."""
        return opened(self.level, self.standing[Faction.GUILD])

    @property
    def shelved(self) -> tuple[Ware, ...]:
        """Return the wares out on the shelves."""
        return tuple(ware for ware in self.shelves if ware is not None)

    @property
    def contraband(self) -> int:
        """Return how many illicit wares are out on the shelves."""
        return sum(self.stock[ware] for ware in self.shelved if ware.illicit)

    def choices(self) -> tuple[Ware | None, ...]:
        """Return what a shelf may hold: an empty shelf, the orderable wares, any illicit owned."""
        owned = tuple(ware for ware in WARES if ware.illicit and self.stock[ware])
        return (None, *self.orderable, *owned)

    def cycle(self, shelf: int, step: int = 1) -> None:
        """Put the next ware a shelf may hold on ``shelf`` (one not already out elsewhere)."""
        options = self.choices()
        here = self.shelves[shelf]
        at = options.index(here) if here in options else 0
        for move in range(1, len(options) + 1):
            ware = options[(at + step * move) % len(options)]
            if ware is None or ware not in self.shelves:
                self.shelves[shelf] = ware
                return

    # ----- money and stock -----

    def crate_cost(self, ware: Ware, *, rush: bool = False) -> int:
        """Return what a crate of ``ware`` costs (more in the day)."""
        cost = ware.cost * CRATE
        return round(cost * RUSH) if rush else cost

    def room(self, ware: Ware) -> int:
        """Return how many more of ``ware`` fit, counting crates on the way."""
        return MOST_STOCK - self.stock[ware] - CRATE * self.ordered.get(ware, 0)

    def can_order(self, ware: Ware, *, rush: bool = False) -> bool:
        """Return whether a crate of ``ware`` may be ordered: lawful, open, room, and coin."""
        return (
            ware in self.orderable
            and self.room(ware) >= CRATE
            and self.coin >= self.crate_cost(ware, rush=rush)
        )

    def order(self, ware: Ware) -> bool:
        """Order a crate of ``ware`` for the morning, paid now; return whether it was."""
        if not self.can_order(ware):
            return False
        self.coin -= self.crate_cost(ware)
        self.ordered[ware] = self.ordered.get(ware, 0) + 1
        return True

    def dawn(self) -> None:
        """Bring in the night's crates and let the heat cool."""
        for ware, crates in self.ordered.items():
            self.stock[ware] = min(self.stock[ware] + CRATE * crates, MOST_STOCK)
        self.ordered = {}
        self.heat = max(self.heat - COOLS, 0)

    def sell(self, ware: Ware, price: int) -> None:
        """Take one ``ware`` off its shelf for ``price``."""
        self.stock[ware] -= 1
        self.coin += price

    # ----- standing and heat -----

    def stand(self, faction: Faction, change: int) -> None:
        """Change ``faction``'s standing by ``change`` (hooded strangers keep none)."""
        if faction in self.standing:
            self.standing[faction] = min(max(self.standing[faction] + change, 0), MOST_STANDING)

    def warm(self, heat: int) -> None:
        """Raise the heat by ``heat`` (it never passes :data:`MOST_HEAT`)."""
        self.heat = min(max(self.heat + heat, 0), MOST_HEAT)

    @property
    def shut(self) -> bool:
        """Return whether the guard has shut the shop (its standing ran out)."""
        return self.standing[Faction.GUARD] <= 0
