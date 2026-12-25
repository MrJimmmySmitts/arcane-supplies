"""A day behind the counter of the magic shop (no toolkit).

As in the classic: customers queue, the one at the front says what they want and
what they'll pay, and the shopkeeper hands it over, haggles (each customer has a
hidden limit) or turns them away. Patience runs down, faster at the front. What
changes is who they are (:mod:`~arcanesupplies.week.customers`):

* Each sale pleases the customer's faction (:data:`SALE`); a walkout
  (:data:`WALKOUT`), a huff at haggling (:data:`HUFF`) or being turned away
  (:data:`TURNED`) displeases it.
* A sale to a hooded stranger raises the heat (:data:`HEAT_SALE`).
* A guard who reaches the counter while the heat is high (:func:`watching`)
  **inspects**: illicit wares out on the shelves are taken, the shop is fined for
  each and the guard thinks much less of it; a clean shop cools the heat. A guard
  on patrol, wanting nothing, then moves on.
* A crate in the day is a rush: dearer, and on the shelf :data:`DELIVERY` seconds later.

The day lasts :data:`DAY` seconds, getting busier, or ends early if the guard
shuts the shop.
"""

from __future__ import annotations

from enum import Enum
from random import Random

from arcadekit.core import STEP

from arcanesupplies.week.customers import Customer, arrive
from arcanesupplies.week.shop import CRATE, MOST_STOCK, Shop
from arcanesupplies.week.wares import Faction, Ware

DAYS = 7  # in a week
DAY = 90.0  # seconds from opening to closing
QUEUE = 5  # customers waiting at once (more look in and leave)
FIRST_AT = 1.0
GAP = (3.5, 1.4)  # seconds between customers, at opening and at closing
PATIENCE = (12.0, 8.0)  # how long a customer waits, at opening and at closing
PATROL = 4.0  # how long a guard on patrol stays
QUEUE_DRAIN = 0.5  # how fast the queue behind the front loses patience
WRONG_COST = 2.0  # patience lost to the wrong ware
HAGGLE_COST = 1.5
HAGGLE_STEP = 0.2  # a haggle raises the offer by this much of the price (at least 1)
DELIVERY = 3.0  # seconds for a rush crate
NOTE_FOR = 2.0
SALE, WALKOUT, HUFF, TURNED = 3, -6, -2, -1  # standing
HEAT_SALE = 10
WATCHING, WARY = 50, 30  # the heat a guard inspects at (wary: when they think little of you)
DISTRUST = 30  # the guard standing below which they're wary
FINE = 25  # coin for each illicit ware found
CAUGHT = -20  # guard standing, when something's found
CLEAN_COOL, CLEAN_STANDING = 10, 2
CAUGHT_HEAT = 20  # what the heat drops to after a find


class Note(Enum):
    """What just happened, for the shop to say."""

    SOLD = "sold"
    HAGGLED = "haggled"
    HUFF = "huff"
    WRONG = "wrong"
    NOT_STOCKED = "not_stocked"  # what they want isn't out, or has run out
    NO_ONE = "no_one"
    TURNED_AWAY = "turned_away"
    WALKED = "walked"
    MOVED_ON = "moved_on"  # a guard on patrol
    ORDERED = "ordered"
    ON_WAY = "on_way"
    FULL = "full"
    BROKE = "broke"
    CANT = "cant"  # an empty shelf, or an illicit ware: nothing to order
    CAUGHT = "caught"  # an inspection found something
    CLEAN = "clean"  # an inspection found nothing


def watching(shop: Shop) -> bool:
    """Return whether a guard at the counter now would inspect."""
    wary = shop.standing[Faction.GUARD] < DISTRUST
    return shop.heat >= (WARY if wary else WATCHING)


class Day:
    """One day of the week: the queue, rush crates and what's said; the :class:`Shop` changes."""

    def __init__(self, shop: Shop, random: Random) -> None:
        """Open the shop for the day."""
        self.shop = shop
        self.random = random
        self.seconds = 0.0
        self.queue: list[Customer] = []
        self.arriving: dict[Ware, float] = {}  # rush crates: when each arrives
        self.next_at = FIRST_AT
        self.served = 0
        self.visitors = 0
        self.taken = 0  # coin made today
        self.done = False
        self.note: Note | None = None
        self.note_ware: Ware | None = None
        self.note_coin = 0
        self._note_until = 0.0

    @property
    def progress(self) -> float:
        """Return how far through the day it is, 0 to 1."""
        return min(self.seconds / DAY, 1.0)

    @property
    def left(self) -> float:
        """Return the seconds till closing."""
        return max(DAY - self.seconds, 0.0)

    @property
    def front(self) -> Customer | None:
        """Return the customer at the counter, if any."""
        return self.queue[0] if self.queue else None

    @property
    def showing(self) -> Note | None:
        """Return the note being shown now, if any."""
        return self.note if self.seconds < self._note_until else None

    def update(self) -> None:
        """Move the day on a step: crates, newcomers, patience, inspections; close at the end."""
        if self.done:
            return
        self.seconds += STEP
        if self.seconds >= DAY or self.shop.shut:
            self.done = True
            self.queue = []
            return
        for ware, at in list(self.arriving.items()):
            if self.seconds >= at:
                del self.arriving[ware]
                self.shop.stock[ware] = min(self.shop.stock[ware] + CRATE, MOST_STOCK)
        if self.seconds >= self.next_at:
            self._come_in()
        self._inspect()
        for place, customer in enumerate(self.queue):
            customer.patience -= STEP * (1.0 if place == 0 else QUEUE_DRAIN)
        for customer in [c for c in self.queue if c.patience <= 0]:
            self.queue.remove(customer)
            if customer.patrol:
                self._say(Note.MOVED_ON)
            else:
                self.shop.stand(customer.faction, WALKOUT)
                self._say(Note.WALKED, customer.ware)

    def _come_in(self) -> None:
        busy = self.progress
        gap = GAP[0] + (GAP[1] - GAP[0]) * busy
        self.next_at = self.seconds + gap * self.random.uniform(0.7, 1.3)
        self.visitors += 1
        patience = PATIENCE[0] + (PATIENCE[1] - PATIENCE[0]) * busy
        customer = arrive(self.random, self.shop, patience)
        if customer.patrol:
            customer.patience = customer.most = PATROL
        if len(self.queue) < QUEUE:  # (a full shop: they look in and leave)
            self.queue.append(customer)

    def _inspect(self) -> None:
        front = self.front
        if front is None or front.faction is not Faction.GUARD or front.inspected:
            return
        front.inspected = True
        if not watching(self.shop):
            return
        shop = self.shop
        found = shop.contraband
        if found:
            for ware in shop.shelved:
                if ware.illicit:
                    shop.stock[ware] = 0
            fine = min(FINE * found, shop.coin)
            shop.coin -= fine
            self.taken -= fine
            shop.stand(Faction.GUARD, CAUGHT)
            shop.heat = CAUGHT_HEAT
            self._say(Note.CAUGHT, coin=fine)
        else:
            shop.warm(-CLEAN_COOL)
            shop.stand(Faction.GUARD, CLEAN_STANDING)
            self._say(Note.CLEAN)

    def _say(self, note: Note, ware: Ware | None = None, coin: int = 0) -> None:
        self.note, self.note_ware, self.note_coin = note, ware, coin
        self._note_until = self.seconds + NOTE_FOR

    # ----- serving -----

    def hand_over(self, shelf: int) -> None:
        """Hand the front customer the ware on ``shelf`` (selling it, if it's theirs)."""
        customer = self.front
        ware = self.shop.shelves[shelf]
        if customer is None or customer.patrol:
            self._say(Note.NO_ONE)
        elif ware is None or ware is not customer.ware:
            customer.patience -= WRONG_COST
            self._say(Note.WRONG, customer.ware)
        elif not self.shop.stock[ware]:
            self._say(Note.NOT_STOCKED, ware)
        else:
            self.shop.sell(ware, customer.offer)
            self.taken += customer.offer
            self.served += 1
            self.queue.pop(0)
            self.shop.stand(customer.faction, SALE)
            if ware.illicit:
                self.shop.warm(HEAT_SALE)
            self._say(Note.SOLD, ware, customer.offer)

    def haggle(self) -> None:
        """Ask the front customer for more (they leave, displeased, past their limit)."""
        customer = self.front
        if customer is None or customer.ware is None:
            self._say(Note.NO_ONE)
            return
        asked = customer.offer + max(round(customer.ware.price * HAGGLE_STEP), 1)
        if asked > customer.limit:
            self.queue.pop(0)
            self.shop.stand(customer.faction, HUFF)
            self._say(Note.HUFF, customer.ware)
        else:
            customer.offer = asked
            customer.patience -= HAGGLE_COST
            self._say(Note.HAGGLED, customer.ware, asked)

    def turn_away(self) -> None:
        """Send the front customer off without buying (a little displeased; a patrol, not)."""
        customer = self.front
        if customer is None:
            self._say(Note.NO_ONE)
            return
        self.queue.pop(0)
        if not customer.patrol:
            self.shop.stand(customer.faction, TURNED)
        self._say(Note.TURNED_AWAY, customer.ware)

    def rush(self, shelf: int) -> None:
        """Order a rush crate for the ware on ``shelf``: dearer, here in :data:`DELIVERY` s."""
        shop = self.shop
        ware = shop.shelves[shelf]
        if ware is None or ware.illicit or ware not in shop.orderable:
            self._say(Note.CANT, ware)
        elif ware in self.arriving:
            self._say(Note.ON_WAY, ware)
        elif shop.room(ware) < CRATE:
            self._say(Note.FULL, ware)
        elif not shop.can_order(ware, rush=True):
            self._say(Note.BROKE, ware, shop.crate_cost(ware, rush=True))
        else:
            cost = shop.crate_cost(ware, rush=True)
            shop.coin -= cost
            self.taken -= cost
            self.arriving[ware] = self.seconds + DELIVERY
            self._say(Note.ORDERED, ware, cost)
