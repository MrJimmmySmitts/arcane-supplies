"""Tests for a day at the magic shop, and the week of them."""

from __future__ import annotations

import unittest
from random import Random

from arcadekit.core import STEPS_A_SECOND, Control, Phase, replay

from arcanesupplies.week import day as day_rules
from arcanesupplies.week.customers import Customer
from arcanesupplies.week.day import (
    CAUGHT,
    CAUGHT_HEAT,
    DAY,
    DELIVERY,
    FINE,
    HEAT_SALE,
    HUFF,
    PATROL,
    SALE,
    TURNED,
    WALKOUT,
    Day,
    Note,
    watching,
)
from arcanesupplies.week.game import DAYS, Week
from arcanesupplies.week.shop import CRATE, START_COIN, START_STOCK, Shop
from arcanesupplies.week.smuggler import Offer
from arcanesupplies.week.wares import Faction, Ware


def customer(faction: Faction, ware: Ware | None, offer: int = 0, limit: int = 0) -> Customer:
    offer = offer or (ware.price if ware else 0)
    return Customer(faction, ware, offer, max(limit, offer), 10.0, 10.0)


def opened_day(level: int = 1) -> Day:
    shop = Shop(level)
    found = Day(shop, Random(1))
    found.next_at = 10**9  # (no one else comes in)
    return found


def run(day: Day, seconds: float) -> None:
    for _ in range(round(seconds * STEPS_A_SECOND)):
        day.update()


class DayTests(unittest.TestCase):
    def test_a_sale_pleases_the_faction(self) -> None:
        day = opened_day()
        day.queue = [customer(Faction.GUILD, Ware.CRYSTAL)]
        before = day.shop.standing[Faction.GUILD]
        day.hand_over(day.shop.shelves.index(Ware.CRYSTAL))
        self.assertEqual(day.shop.coin, START_COIN + Ware.CRYSTAL.price)
        self.assertEqual(day.shop.stock[Ware.CRYSTAL], START_STOCK - 1)
        self.assertEqual(day.shop.standing[Faction.GUILD], before + SALE)
        self.assertEqual((day.served, day.taken, day.note), (1, Ware.CRYSTAL.price, Note.SOLD))

    def test_the_wrong_ware_or_none_out(self) -> None:
        day = opened_day()
        day.queue = [customer(Faction.TOWNSFOLK, Ware.CHARM)]  # (not open at level 1)
        day.hand_over(0)
        self.assertEqual(day.note, Note.WRONG)
        self.assertEqual(day.queue[0].patience, 10.0 - day_rules.WRONG_COST)
        day.queue = [customer(Faction.TOWNSFOLK, Ware.SALVE)]
        day.shop.stock[Ware.SALVE] = 0
        day.hand_over(0)
        self.assertEqual(day.note, Note.NOT_STOCKED)
        day.queue = []
        day.hand_over(0)
        self.assertEqual(day.note, Note.NO_ONE)

    def test_haggling_and_turning_away(self) -> None:
        day = opened_day()
        day.queue = [customer(Faction.GUILD, Ware.CRYSTAL, offer=10, limit=13)]
        day.haggle()
        self.assertEqual((day.queue[0].offer, day.note), (13, Note.HAGGLED))
        before = day.shop.standing[Faction.GUILD]
        day.haggle()
        self.assertEqual((day.queue, day.note), ([], Note.HUFF))
        self.assertEqual(day.shop.standing[Faction.GUILD], before + HUFF)
        day.queue = [customer(Faction.TOWNSFOLK, Ware.SALVE)]
        before = day.shop.standing[Faction.TOWNSFOLK]
        day.turn_away()
        self.assertEqual(day.shop.standing[Faction.TOWNSFOLK], before + TURNED)
        day.turn_away()
        day.haggle()
        self.assertEqual(day.note, Note.NO_ONE)

    def test_a_walkout_displeases_and_a_patrol_moves_on(self) -> None:
        day = opened_day()
        day.queue = [customer(Faction.GUARD, None), customer(Faction.TOWNSFOLK, Ware.SALVE)]
        day.queue[0].patience = PATROL
        before = dict(day.shop.standing)
        run(day, PATROL + 0.1)
        self.assertEqual(day.note, Note.MOVED_ON)
        self.assertEqual(day.shop.standing[Faction.GUARD], before[Faction.GUARD], "no harm")
        run(day, 12)
        self.assertEqual(day.shop.standing[Faction.TOWNSFOLK], before[Faction.TOWNSFOLK] + WALKOUT)

    def test_a_rush_crate(self) -> None:
        day = opened_day()
        shop = day.shop
        day.rush(0)
        cost = shop.crate_cost(Ware.SALVE, rush=True)
        self.assertEqual((shop.coin, day.note), (START_COIN - cost, Note.ORDERED))
        day.rush(0)
        self.assertEqual(day.note, Note.ON_WAY)
        run(day, DELIVERY + 0.1)
        self.assertEqual(shop.stock[Ware.SALVE], START_STOCK + CRATE)
        shop.shelves[1] = None
        day.rush(1)
        self.assertEqual(day.note, Note.CANT)
        shop.stock[Ware.SALVE] = 12
        day.rush(0)
        self.assertEqual(day.note, Note.FULL)
        shop.coin = 0
        day.rush(2)
        self.assertEqual(day.note, Note.BROKE)

    def test_selling_contraband_raises_the_heat(self) -> None:
        day = opened_day()
        day.shop.stock[Ware.DUST] = 3
        day.shop.shelves[0] = Ware.DUST
        day.queue = [customer(Faction.HOODED, Ware.DUST, offer=40)]
        day.hand_over(0)
        self.assertEqual((day.shop.heat, day.shop.coin), (HEAT_SALE, START_COIN + 40))

    def test_a_guard_inspects_when_the_heat_is_high(self) -> None:
        day = opened_day()
        shop = day.shop
        shop.stock[Ware.DUST] = 2
        shop.shelves[0] = Ware.DUST
        shop.heat = 40
        self.assertFalse(watching(shop))
        day.queue = [customer(Faction.GUARD, None)]
        run(day, 0.1)
        self.assertEqual(shop.stock[Ware.DUST], 2, "not hot enough to look")
        shop.heat = 60
        day.queue = [customer(Faction.GUARD, None)]
        run(day, 0.1)
        self.assertEqual(shop.stock[Ware.DUST], 0, "taken")
        self.assertEqual(shop.coin, max(START_COIN - 2 * FINE, 0), "fined, never below nothing")
        self.assertEqual(shop.standing[Faction.GUARD], 50 + CAUGHT)
        self.assertEqual((shop.heat, day.note), (CAUGHT_HEAT, Note.CAUGHT))
        self.assertTrue(watching(Shop(1)) is False)
        wary = Shop(1)
        wary.standing[Faction.GUARD] = 10
        wary.heat = 30
        self.assertTrue(watching(wary), "a guard who thinks little of you looks sooner")

    def test_a_clean_shop_cools_the_heat(self) -> None:
        day = opened_day()
        day.shop.heat = 70
        day.queue = [customer(Faction.GUARD, Ware.OIL)]
        run(day, 0.1)
        self.assertEqual((day.shop.heat, day.note), (60, Note.CLEAN))
        self.assertTrue(day.queue[0].inspected, "once")

    def test_the_day_gets_busier_and_closes(self) -> None:
        day = Day(Shop(1), Random(3))
        run(day, DAY / 3)
        self.assertGreater(day.visitors, 3)
        self.assertLessEqual(len(day.queue), day_rules.QUEUE)
        run(day, DAY)
        self.assertTrue(day.done)
        self.assertEqual((day.queue, day.left, day.progress), ([], 0.0, 1.0))
        day.update()  # (nothing more happens)
        shut = Day(Shop(1), Random(3))
        shut.shop.standing[Faction.GUARD] = 0
        shut.update()
        self.assertTrue(shut.done, "the guard shut the shop")


def play_day(week: Week) -> None:
    while not week.evening and not week.over:
        week.step()


class WeekTests(unittest.TestCase):
    def test_it_opens_on_a_move_and_a_day_ends_in_the_evening(self) -> None:
        week = Week(1)
        self.assertIs(week.phase, Phase.READY)
        week.press(Control.ACTION)
        self.assertIs(week.phase, Phase.PLAYING)
        play_day(week)
        self.assertTrue(week.evening)
        self.assertEqual(len(week.takings), 1)
        seconds = week.day.seconds
        week.step()
        self.assertEqual(week.day.seconds, seconds, "nothing moves in the evening")

    def test_the_evening(self) -> None:
        week = Week(1)
        week.start()
        play_day(week)
        week.change(0)
        self.assertIsNone(week.shop.shelves[0])
        week.order(0)
        self.assertEqual(week.note, Note.CANT)
        week.change(0)
        coin = week.shop.coin = 100
        week.order(0)
        self.assertEqual((week.note, week.shop.ordered), (Note.ORDERED, {Ware.SALVE: 1}))
        self.assertEqual(week.shop.coin, coin - week.shop.crate_cost(Ware.SALVE))
        week.shop.coin = 0
        week.order(1)
        self.assertEqual(week.note, Note.BROKE)
        week.shop.stock[Ware.SALVE] = 10
        week.order(0)
        self.assertEqual(week.note, Note.FULL)
        week.offer = Offer(Ware.DUST, 3, 30)
        week.buy()
        self.assertEqual((week.note, week.offer is None), (Note.BROKE, False))
        week.shop.coin = 30
        week.buy()
        self.assertEqual((week.shop.stock[Ware.DUST], week.shop.coin, week.offer), (3, 0, None))
        week.open_shop()
        self.assertEqual((week.evening, week.number), (False, 2))
        self.assertEqual(week.shop.stock[Ware.SALVE], 12, "the crate came overnight")

    def test_the_evening_keys(self) -> None:
        week = Week(1)
        week.start()
        play_day(week)
        week.shop.coin = 100
        for control in (Control.RIGHT, Control.DOWN, Control.UP, Control.LEFT, Control.ALT):
            week.press(control)
            week.release(control)
        self.assertEqual(week.shop.ordered, {Ware.CANDLES: 1})
        self.assertIsNone(week.shop.shelves[1], "↑ changed the ware")
        week.press(Control.ACTION)
        self.assertFalse(week.evening)

    def test_the_day_keys(self) -> None:
        week = Week(1)
        week.start()
        week.day.next_at = 10**9
        week.day.queue = [customer(Faction.TOWNSFOLK, Ware.CANDLES, offer=4, limit=20)]
        for control in (Control.RIGHT, Control.UP, Control.ACTION):
            week.press(control)
            week.release(control)
        self.assertEqual(week.shop.coin, START_COIN + 6)
        self.assertEqual(week.score, 6)
        week.press(Control.DOWN)
        self.assertEqual(week.day.note, Note.ORDERED)
        week.day.queue = [customer(Faction.TOWNSFOLK, Ware.SALVE)]
        week.press(Control.ALT)
        self.assertEqual(week.day.note, Note.TURNED_AWAY)

    def test_clicks_by_day_and_in_the_evening(self) -> None:
        week = Week(1)
        week.pointed(0, 0, alt=False)
        self.assertIs(week.phase, Phase.PLAYING)
        week.day.next_at = 10**9
        layout = week.layout
        week.day.queue = [customer(Faction.GUILD, Ware.CRYSTAL, offer=10, limit=20)]
        week.pointed(*layout.haggle.middle, alt=False)
        week.pointed(*layout.shelves[2].middle, alt=False)
        self.assertEqual(week.shop.coin, START_COIN + 13)
        week.pointed(*layout.orders[1].middle, alt=False)
        self.assertIn(Ware.CANDLES, week.day.arriving)
        week.day.queue = [customer(Faction.GUILD, Ware.CRYSTAL)]
        week.pointed(*layout.away.middle, alt=False)
        self.assertEqual(week.day.queue, [])
        play_day(week)
        week.shop.coin = 100
        week.pointed(*layout.orders[0].middle, alt=False)
        week.pointed(*layout.shelves[1].middle, alt=True)
        self.assertEqual(week.shop.ordered, {Ware.SALVE: 1})
        self.assertIsNone(week.shop.shelves[1])
        week.offer = Offer(Ware.RELIC, 3, 54)
        week.pointed(*layout.buy.middle, alt=False)
        self.assertEqual(week.shop.stock[Ware.RELIC], 3)
        week.pointed(*layout.open.middle, alt=False)
        self.assertFalse(week.evening)

    def test_a_week_runs_seven_days(self) -> None:
        week = Week(2)
        week.start()
        while not week.over:
            play_day(week)
            week.open_shop()
        self.assertEqual((week.number, len(week.takings), week.shut), (DAYS, DAYS, False))
        self.assertEqual(week.score, max(week.shop.coin - START_COIN, 0))

    def test_the_guard_can_shut_it_early(self) -> None:
        week = Week(2)
        week.start()
        week.shop.standing[Faction.GUARD] = 0
        week.step()
        self.assertTrue(week.over and week.shut)
        self.assertEqual(week.number, 1)

    def test_a_week_replays_exactly(self) -> None:
        live = Week(5, 3)
        live.press(Control.ACTION)
        for tick in range(30 * STEPS_A_SECOND):
            if tick % 200 == 0:
                live.press(Control.ACTION)
                live.release(Control.ACTION)
            live.step()
        again = replay(lambda seed: Week(seed, 3), 5, live.inputs, live.ticks)
        self.assertEqual((again.shop.coin, again.day.served), (live.shop.coin, live.day.served))


if __name__ == "__main__":
    unittest.main()
