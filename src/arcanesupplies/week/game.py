"""A week of the magic shop: seven short days, an evening between each (no toolkit).

By day the shop trades (:mod:`~arcanesupplies.week.day`). When a day closes the
evening comes, untimed: put wares on the shelves, order crates for the morning
(cheaper than a rush), buy from the smuggler if they call
(:mod:`~arcanesupplies.week.smuggler`), then open the shop for the next day. The
shop (:mod:`~arcanesupplies.week.shop`) carries over: coin, stock, the
factions' standings and the heat. The week ends after :data:`DAYS` days, or
early if the guard shuts the shop. The score is the coin made over the week.

Keys by day: ← → pick a shelf, Enter sells it, ↑ haggles, ↓ rushes a crate, X
turns away. In the evening: ← → pick a shelf, ↑ changes its ware, ↓ orders a
crate of it, X buys from the smuggler, Enter opens the shop.
"""

from __future__ import annotations

from arcadekit.core import ArcadeGame, Control, Phase

from arcanesupplies.week import smuggler
from arcanesupplies.week.day import Day, Note
from arcanesupplies.week.layout import WeekLayout, layout_for
from arcanesupplies.week.shop import CRATE, MOST_STOCK, START_COIN, Shop
from arcanesupplies.week.smuggler import Offer
from arcanesupplies.week.wares import FACTIONS, Ware

DAYS = 7
TRUSTED_AT = 75  # a standing that earns experience when the week ends


class Week(ArcadeGame):
    """One week of Arcane Supplies, kept by a shopkeeper of ``level``."""

    def __init__(self, seed: int, level: int = 1, *, tall: bool = False) -> None:
        """Open the shop on the first day (it starts on a move), laid out wide or ``tall``."""
        super().__init__(seed)
        self.level = level
        self.shop = Shop(level)
        self.layout: WeekLayout = layout_for(len(self.shop.shelves), tall=tall)
        self.width = self.layout.width
        self.height = self.layout.height
        self.number = 1  # the day
        self.day = Day(self.shop, self.random)
        self.evening = False
        self.offer: Offer | None = None
        self.takings: list[int] = []  # coin made each day closed
        self.picked = 0  # the shelf the keys point at
        self.note: Note | None = None  # what the evening's last action did
        self.note_ware: Ware | None = None
        self.note_coin = 0

    @property
    def shut(self) -> bool:
        """Return whether the guard shut the shop (rather than the week running its course)."""
        return self.shop.shut

    @property
    def trusted(self) -> int:
        """Return how many factions think highly of the shop (:data:`TRUSTED_AT` or more)."""
        return sum(self.shop.standing[faction] >= TRUSTED_AT for faction in FACTIONS)

    # ----- the week -----

    def update(self) -> None:
        """Move the day on (nothing moves in the evening); close it when it's done."""
        if self.evening:
            return
        self.day.update()
        self._score()
        if self.day.done:
            self._close_day()

    def _close_day(self) -> None:
        self.takings.append(self.day.taken)
        if self.shut or self.number >= DAYS:
            self.end()
            return
        self.evening = True
        self.note = None
        self.offer = smuggler.offer(self.random, self.number + 1)

    def open_shop(self) -> None:
        """End the evening: the night's crates come in, and the next day opens."""
        if not self.evening:
            return
        self.evening = False
        self.offer = None
        self.number += 1
        self.shop.dawn()
        self.day = Day(self.shop, self.random)

    def _score(self) -> None:
        self.score = max(self.shop.coin - START_COIN, 0)

    # ----- the evening -----

    def _tell(self, note: Note, ware: Ware | None = None, coin: int = 0) -> None:
        self.note, self.note_ware, self.note_coin = note, ware, coin

    def change(self, shelf: int, step: int = 1) -> None:
        """Put the next ware on ``shelf`` (the evening only)."""
        self.picked = shelf
        if self.evening:
            self.shop.cycle(shelf, step)

    def order(self, shelf: int) -> None:
        """Order a crate of the ware on ``shelf`` for the morning (the evening only)."""
        self.picked = shelf
        shop = self.shop
        ware = shop.shelves[shelf]
        if not self.evening:
            return
        if ware is None or ware.illicit or ware not in shop.orderable:
            self._tell(Note.CANT, ware)
        elif shop.room(ware) < CRATE:
            self._tell(Note.FULL, ware)
        elif not shop.can_order(ware):
            self._tell(Note.BROKE, ware, shop.crate_cost(ware))
        else:
            shop.order(ware)
            self._tell(Note.ORDERED, ware, shop.crate_cost(ware))
        self._score()

    def buy(self) -> None:
        """Buy the smuggler's bundle, if they called and there's coin for it."""
        offer = self.offer
        if not self.evening or offer is None:
            return
        if self.shop.coin < offer.price:
            self._tell(Note.BROKE, offer.ware, offer.price)
            return
        self.shop.coin -= offer.price
        self.shop.stock[offer.ware] = min(self.shop.stock[offer.ware] + offer.count, MOST_STOCK)
        self.offer = None
        self._tell(Note.SOLD, offer.ware, offer.price)
        self._score()

    # ----- input -----

    def pressed(self, control: Control) -> None:
        """Open on any key; then the day's keys, or the evening's."""
        if self.phase is Phase.READY:
            self.start()
            return
        shelves = len(self.shop.shelves)
        if control is Control.LEFT:
            self.picked = (self.picked - 1) % shelves
        elif control is Control.RIGHT:
            self.picked = (self.picked + 1) % shelves
        elif self.evening:
            self._evening_key(control)
        else:
            self._day_key(control)
        self._score()

    def _day_key(self, control: Control) -> None:
        if control is Control.ACTION:
            self.day.hand_over(self.picked)
        elif control is Control.UP:
            self.day.haggle()
        elif control is Control.DOWN:
            self.day.rush(self.picked)
        elif control is Control.ALT:
            self.day.turn_away()

    def _evening_key(self, control: Control) -> None:
        if control is Control.ACTION:
            self.open_shop()
        elif control is Control.UP:
            self.change(self.picked)
        elif control is Control.DOWN:
            self.order(self.picked)
        elif control is Control.ALT:
            self.buy()

    def pointed(self, x: float, y: float, *, alt: bool) -> None:
        """Open on a click; then click a shelf, its button, or the day's or evening's buttons."""
        if self.phase is Phase.READY:
            self.start()
            return
        layout = self.layout
        for shelf in range(len(self.shop.shelves)):
            if layout.shelves[shelf].holds(x, y):
                self.picked = shelf
                if self.evening:
                    self.change(shelf, -1 if alt else 1)
                else:
                    self.day.hand_over(shelf)
            elif layout.orders[shelf].holds(x, y):
                self.picked = shelf
                if self.evening:
                    self.order(shelf)
                else:
                    self.day.rush(shelf)
        if self.evening:
            if layout.buy.holds(x, y):
                self.buy()
            elif layout.open.holds(x, y):
                self.open_shop()
        elif layout.haggle.holds(x, y):
            self.day.haggle()
        elif layout.away.holds(x, y):
            self.day.turn_away()
        self._score()
