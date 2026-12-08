"""Tests for what the week is made of: the wares, the shop, customers and the smuggler."""

from __future__ import annotations

import unittest
from random import Random

from arcanesupplies.week import customers, smuggler
from arcanesupplies.week.customers import Customer, arrive, wanted, weights
from arcanesupplies.week.shop import (
    COOLS,
    CRATE,
    MOST_STANDING,
    MOST_STOCK,
    RUSH,
    START_COIN,
    START_STOCK,
    Shop,
)
from arcanesupplies.week.wares import (
    FACTIONS,
    TRUSTED,
    Faction,
    Ware,
    opened,
    shelves_for,
)


class WaresTests(unittest.TestCase):
    def test_a_level_opens_wares_and_shelves(self) -> None:
        self.assertEqual(opened(1), (Ware.SALVE, Ware.CANDLES, Ware.CRYSTAL))
        self.assertIn(Ware.TINCTURE, opened(4))
        self.assertNotIn(Ware.FEATHER, opened(7), "the feather needs the guild's trust")
        self.assertIn(Ware.FEATHER, opened(6, guild=TRUSTED))
        self.assertNotIn(Ware.FEATHER, opened(5, guild=MOST_STANDING))
        self.assertEqual([shelves_for(n) for n in (1, 2, 3, 5, 7, 9)], [3, 3, 4, 5, 6, 6])
        self.assertEqual([ware for ware in Ware if ware.illicit], [Ware.DUST, Ware.RELIC])
        self.assertFalse(any(ware.illicit for ware in opened(9, guild=MOST_STANDING)))


class ShopTests(unittest.TestCase):
    def test_it_opens_with_its_wares_out(self) -> None:
        shop = Shop(3)
        self.assertEqual(shop.coin, START_COIN)
        self.assertEqual(len(shop.shelves), 4)
        self.assertEqual(shop.shelved, opened(3)[:4])
        self.assertTrue(all(shop.stock[ware] == START_STOCK for ware in shop.shelved))
        self.assertEqual(set(shop.standing), set(FACTIONS))

    def test_a_shelf_cycles_through_what_it_may_hold(self) -> None:
        shop = Shop(1)
        shop.cycle(0)
        self.assertIsNone(shop.shelves[0], "the others are out already: empty")
        shop.cycle(0)
        self.assertEqual(shop.shelves[0], Ware.SALVE)
        shop.cycle(0, -1)
        self.assertIsNone(shop.shelves[0])
        shop.stock[Ware.DUST] = 3
        shop.cycle(0, -1)
        self.assertEqual(shop.shelves[0], Ware.DUST, "an illicit ware owned may go out")
        self.assertEqual(shop.contraband, 3)

    def test_crates_come_overnight_and_a_rush_costs_more(self) -> None:
        shop = Shop(1)
        cost = Ware.SALVE.cost * CRATE
        self.assertEqual(shop.crate_cost(Ware.SALVE), cost)
        self.assertEqual(shop.crate_cost(Ware.SALVE, rush=True), round(cost * RUSH))
        self.assertTrue(shop.order(Ware.SALVE))
        self.assertEqual((shop.coin, shop.stock[Ware.SALVE]), (START_COIN - cost, START_STOCK))
        self.assertTrue(shop.order(Ware.SALVE))
        self.assertFalse(shop.order(Ware.SALVE), "no room for a third")
        self.assertFalse(shop.order(Ware.DUST), "never from the supplier")
        self.assertFalse(shop.order(Ware.SCROLL), "not open yet")
        shop.heat = 25
        shop.dawn()
        self.assertEqual(shop.stock[Ware.SALVE], MOST_STOCK)
        self.assertEqual((shop.ordered, shop.heat), ({}, 25 - COOLS))
        poor = Shop(1)
        poor.coin = 1
        self.assertFalse(poor.order(Ware.CANDLES))

    def test_standings_and_heat_stay_in_range(self) -> None:
        shop = Shop(1)
        shop.stand(Faction.GUILD, 500)
        shop.stand(Faction.HOODED, -500)  # (they keep no account)
        self.assertEqual(shop.standing[Faction.GUILD], MOST_STANDING)
        shop.warm(500)
        self.assertEqual(shop.heat, 100)
        self.assertFalse(shop.shut)
        shop.stand(Faction.GUARD, -500)
        self.assertTrue(shop.shut)


class CustomerTests(unittest.TestCase):
    def test_who_comes_in(self) -> None:
        shop = Shop(1)
        found = weights(shop)
        self.assertEqual(found[Faction.HOODED], 0.0, "nothing illicit out")
        self.assertGreater(found[Faction.TOWNSFOLK], found[Faction.GUILD])
        self.assertEqual(wanted(shop, Faction.GUARD), (), "a guard on patrol")
        shop.stock[Ware.DUST] = 2
        shop.shelves[0] = Ware.DUST
        self.assertEqual(wanted(shop, Faction.HOODED), (Ware.DUST,))
        self.assertGreater(weights(shop)[Faction.HOODED], 0)
        hot = Shop(1)
        hot.heat = 60
        self.assertGreater(weights(hot)[Faction.GUARD], weights(Shop(1))[Faction.GUARD])
        liked = Shop(1)
        liked.standing[Faction.GUILD] = MOST_STANDING
        self.assertGreater(weights(liked)[Faction.GUILD], found[Faction.GUILD])

    def test_what_they_want_and_pay(self) -> None:
        shop = Shop(3)
        random = Random(4)
        seen = [arrive(random, shop, 10.0) for _ in range(300)]
        for customer in seen:
            if customer.ware is not None:
                self.assertIs(customer.ware.faction, customer.faction)
                self.assertGreaterEqual(customer.limit, customer.offer)
        self.assertTrue(any(c.patrol for c in seen), "guards on patrol")
        self.assertTrue(any(c.ware is Ware.OIL for c in seen), "guards buy too, from level 3")
        self.assertTrue(any(c.offer < c.ware.price for c in seen if c.ware), "some haggle")
        self.assertEqual(Customer(Faction.GUILD, None, 0, 0, 4.0, 8.0).mood, 0.5)
        self.assertEqual(customers.HAGGLERS, 0.4)


class SmugglerTests(unittest.TestCase):
    def test_the_smuggler_calls_some_evenings_from_the_second_day(self) -> None:
        random = Random(1)
        self.assertIsNone(smuggler.offer(random, 1))
        offers = [smuggler.offer(random, 3) for _ in range(200)]
        calls = [offer for offer in offers if offer is not None]
        self.assertTrue(80 < len(calls) < 160)
        self.assertEqual({offer.ware for offer in calls}, {Ware.DUST, Ware.RELIC})
        for offer in calls:
            self.assertEqual(offer.price, offer.ware.cost * offer.count)
            self.assertLess(offer.price, offer.ware.price * offer.count, "cheap for what it sells")


if __name__ == "__main__":
    unittest.main()
