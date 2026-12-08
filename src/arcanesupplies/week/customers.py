"""Who comes into the shop, what they want, and what they'll pay (no toolkit).

Each newcomer is of a faction, drawn by weight (:func:`weights`): townsfolk most
often, then the guild, then the guard. A faction comes more the better it thinks
of the shop, and only if there's a ware it would ask for; hooded strangers come
only while something illicit is out. Guards come to buy, if there's a ware they
would ask for, and on patrol (wanting nothing), more often as the heat rises. A
customer asks for one of their faction's wares, out on the shelves or not, so
what's shelved matters; their offer and hidden limit rise with their faction's
standing.
"""

from __future__ import annotations

from dataclasses import dataclass
from random import Random

from arcanesupplies.week.shop import MOST_STANDING, Shop
from arcanesupplies.week.wares import Faction, Ware

WEIGHT = {Faction.TOWNSFOLK: 5.0, Faction.GUILD: 3.0, Faction.GUARD: 1.5, Faction.HOODED: 2.0}
PATROL = 0.5  # the weight of guards on patrol, with no heat
PATROL_HEAT = 30.0  # heat that brings one more weight of patrols
HAGGLERS = 0.4  # how many customers open with a low offer


@dataclass
class Customer:
    """Someone in the queue: their faction, what they want (none: a guard on patrol), and pay."""

    faction: Faction
    ware: Ware | None
    offer: int
    limit: int  # the most they'll pay (they don't say)
    patience: float
    most: float  # their patience when they came in
    inspected: bool = False  # (a guard) has looked over the shelves

    @property
    def mood(self) -> float:
        """Return how much patience is left, 0 to 1."""
        return max(self.patience / self.most, 0.0)

    @property
    def patrol(self) -> bool:
        """Return whether it's a guard on patrol, wanting nothing."""
        return self.ware is None


def wanted(shop: Shop, faction: Faction) -> tuple[Ware, ...]:
    """Return the wares a customer of ``faction`` may ask for."""
    if faction is Faction.HOODED:
        return tuple(ware for ware in shop.shelved if ware.illicit and shop.stock[ware])
    return tuple(ware for ware in shop.orderable if ware.faction is faction)


def weights(shop: Shop) -> dict[Faction, float]:
    """Return how likely each faction is to come in next (0: not at all)."""
    found: dict[Faction, float] = {}
    for faction, weight in WEIGHT.items():
        if faction is Faction.HOODED:
            found[faction] = weight if wanted(shop, faction) else 0.0
        elif faction is Faction.GUARD:
            found[faction] = sum(_guards(shop))
        else:
            found[faction] = weight * _liking(shop, faction) if wanted(shop, faction) else 0.0
    return found


def _guards(shop: Shop) -> tuple[float, float]:
    """Return the weights of guards coming to buy, and on patrol."""
    buying = WEIGHT[Faction.GUARD] * _liking(shop, Faction.GUARD)
    return buying if wanted(shop, Faction.GUARD) else 0.0, PATROL + shop.heat / PATROL_HEAT


def _liking(shop: Shop, faction: Faction) -> float:
    return 0.5 + shop.standing[faction] / MOST_STANDING


def arrive(random: Random, shop: Shop, patience: float) -> Customer:
    """Return the next customer to come in, waiting ``patience`` seconds at most."""
    found = weights(shop)
    factions = [faction for faction, weight in found.items() if weight > 0]
    faction = random.choices(factions, [found[f] for f in factions])[0]
    wares = wanted(shop, faction)
    if faction is Faction.GUARD:
        buying, patrol = _guards(shop)
        if random.random() * (buying + patrol) >= buying:
            wares = ()
    if not wares:
        return Customer(faction, None, 0, 0, patience, patience)
    ware = random.choice(wares)
    price = ware.price
    liking = _liking(shop, faction) if faction is not Faction.HOODED else 1.0
    if random.random() < HAGGLERS:
        offer = max(round(price * random.uniform(0.5, 0.8)), 1)
        limit = round(price * random.uniform(0.8, 1.3) * liking)
    else:
        offer = price
        limit = round(price * random.uniform(1.0, 1.5) * liking)
    return Customer(faction, ware, offer, max(limit, offer), patience, patience)
