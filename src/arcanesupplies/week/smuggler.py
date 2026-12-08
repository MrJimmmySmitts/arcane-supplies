"""The smuggler, who calls some evenings with illicit wares to sell (no toolkit).

From the evening before the second day, the smuggler calls :data:`CALLS` of the
time with a few of one illicit ware (:func:`offer`), cheap for what hooded
strangers will pay. They're the only way to get them.
"""

from __future__ import annotations

from dataclasses import dataclass
from random import Random

from arcanesupplies.week.wares import Ware

FIRST_DAY = 2  # the first day the smuggler's wares can be sold on
CALLS = 0.6  # how often the smuggler calls
COUNT = 3  # wares in a bundle
RELIC = 0.3  # how often it's a cursed relic (else shadow dust)


@dataclass(frozen=True)
class Offer:
    """A bundle the smuggler offers: ``count`` of ``ware`` for ``price``."""

    ware: Ware
    count: int
    price: int


def offer(random: Random, day: int) -> Offer | None:
    """Return the smuggler's offer the evening before ``day``, if they call."""
    if day < FIRST_DAY or random.random() >= CALLS:
        return None
    ware = Ware.RELIC if random.random() < RELIC else Ware.DUST
    return Offer(ware, COUNT, ware.cost * COUNT)
