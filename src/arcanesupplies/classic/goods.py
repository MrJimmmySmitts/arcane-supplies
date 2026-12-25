"""What the classic shop deals in: its goods, its customers and what it can say (no toolkit)."""

from __future__ import annotations

from dataclasses import dataclass
from enum import Enum

STARS = 5  # walkouts the shop can take, less one
MOST_STOCK = 8
CRATE = 4  # goods in a crate


class Good(Enum):
    """Something the shop sells: (key, name, price, cost to the shop)."""

    BREAD = ("bread", "Bread", 4, 2)
    CHEESE = ("cheese", "Cheese", 6, 3)
    CANDLES = ("candles", "Candles", 9, 4)
    ROPE = ("rope", "Rope", 12, 6)

    def __init__(self, key: str, label: str, price: int, cost: int) -> None:
        """Unpack the member's value into named attributes."""
        self.key = key
        self.label = label
        self.price = price
        self.cost = cost

    @property
    def crate_cost(self) -> int:
        """Return what a crate of it costs."""
        return self.cost * CRATE


GOODS = tuple(Good)


class Note(Enum):
    """What just happened, for the shop to say."""

    SOLD = "sold"
    HAGGLED = "haggled"
    HUFF = "huff"  # haggled past their limit: gone without buying
    WRONG = "wrong"
    OUT = "out"  # the good they want has run out
    NO_ONE = "no_one"
    TURNED_AWAY = "turned_away"
    WALKED = "walked"
    ORDERED = "ordered"
    ON_WAY = "on_way"  # a crate is already coming
    FULL = "full"
    BROKE = "broke"  # not enough coin for a crate


@dataclass
class Customer:
    """Someone in the queue: what they want, what they'll pay, and how long they'll wait."""

    good: Good
    offer: int
    limit: int  # the most they'll pay (they don't say)
    patience: float
    most: float  # their patience when they came in

    @property
    def mood(self) -> float:
        """Return how much patience is left, 0 to 1."""
        return max(self.patience / self.most, 0.0)
