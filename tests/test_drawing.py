"""Tests for the game on screen: a day, an evening, the week's end, the classic, and the spec."""

from __future__ import annotations

import unittest
from typing import Any

from arcadekit.core import STEPS_A_SECOND

from arcanesupplies.classic.layout import TALL
from arcanesupplies.classic.store import Store
from arcanesupplies.drawing.game import draw_game
from arcanesupplies.drawing.said import said
from arcanesupplies.modes import MODES, make, make_tall
from arcanesupplies.palette import DARK, LIGHT
from arcanesupplies.spec import PHONE, SPEC
from arcanesupplies.week.customers import Customer
from arcanesupplies.week.day import Note
from arcanesupplies.week.game import Week
from arcanesupplies.week.smuggler import Offer
from arcanesupplies.week.wares import Faction, Ware


class Recorder:
    """A sketch that notes what it's asked to draw."""

    def __init__(self, colours: Any = LIGHT) -> None:
        self.colours = colours
        self.marks: list[tuple[str, tuple[Any, ...], dict[str, Any]]] = []

    def __getattr__(self, name: str) -> Any:
        def mark(*args: Any, **kwargs: Any) -> float:
            self.marks.append((name, args, kwargs))
            return 10.0

        return mark

    def named(self, name: str) -> list[tuple[Any, ...]]:
        return [args for kind, args, _ in self.marks if kind == name]

    def words(self) -> list[str]:
        return [args[2] for args in self.named("text")]

    def fills(self) -> set[str]:
        return {kwargs["fill"] for _, _, kwargs in self.marks if kwargs.get("fill")}


def drawn(game: Store | Week, colours: Any = LIGHT) -> Recorder:
    sketch = Recorder(colours)
    draw_game(sketch, game)  # type: ignore[arg-type]
    return sketch


def to_evening(week: Week) -> Week:
    week.start()
    while not week.evening:
        week.step()
    return week


class DayDrawingTests(unittest.TestCase):
    def test_a_day_draws_wide_and_upright_in_both_themes(self) -> None:
        for tall in (False, True):
            for colours in (LIGHT, DARK):
                game = Week(1, 3, tall=tall)
                sketch = drawn(game, colours)
                self.assertEqual(sketch.named("frame"), [(0, 0, game.width, game.height)])
                words = sketch.words()
                self.assertIn("Waiting for customers", words)
                self.assertIn("Till 40c", words)
                self.assertIn("Day 1/7 · 1:30", words)
                self.assertIn("Lucky charm", words)
                self.assertIn(f"Rush {game.shop.crate_cost(Ware.SALVE, rush=True)}c", words)

    def test_the_queue_the_deal_and_the_notes(self) -> None:
        game = Week(1)
        game.start()
        game.day.next_at = 10**9
        game.day.queue = [
            Customer(Faction.GUILD, Ware.CRYSTAL, 10, 16, 2.0, 10.0),
            Customer(Faction.TOWNSFOLK, Ware.SALVE, 6, 8, 4.0, 10.0),
            Customer(Faction.GUARD, None, 0, 0, 9.0, 10.0),
        ]
        game.day.rush(1)
        words = drawn(game).words()
        self.assertIn("Mage guild: mana crystal", words)
        self.assertIn("Offers 10c  (price 14c)", words)
        self.assertIn("Patrol", words)
        self.assertIn("Arriving 3s", words)
        self.assertIn(f"Ordered a crate of warding candles for {game.day.note_coin}c", words)
        fills = drawn(game).fills()
        self.assertTrue({LIGHT.red, LIGHT.amber, LIGHT.green} <= fills, "moods and factions")

    def test_a_guard_on_patrol_and_a_sold_out_or_illicit_shelf(self) -> None:
        game = Week(1)
        game.start()
        game.day.next_at = 10**9
        game.day.queue = [Customer(Faction.GUARD, None, 0, 0, 4.0, 4.0)]
        game.shop.stock[Ware.SALVE] = 0
        game.shop.stock[Ware.DUST] = 3
        game.shop.shelves[1] = Ware.DUST
        sketch = drawn(game)
        words = sketch.words()
        self.assertIn("A guard on patrol", words)
        self.assertIn("Just looking", words)
        self.assertIn("See them out", words)
        self.assertIn("Sold out", words)
        self.assertNotIn(f"Rush {game.shop.crate_cost(Ware.DUST, rush=True)}c", words)
        game.shop.heat = 80
        self.assertIn("Watching the shelves closely", drawn(game).words())
        lines = [kw.get("line") for kind, _, kw in sketch.marks if kind == "box"]
        self.assertIn(LIGHT.red, lines, "an illicit shelf is edged red")


class EveningDrawingTests(unittest.TestCase):
    def test_the_evening_with_and_without_the_smuggler(self) -> None:
        for tall in (False, True):
            game = to_evening(Week(1, tall=tall))
            game.offer = None
            words = drawn(game, DARK).words()
            self.assertIn("Day 1 closed", words)
            self.assertIn("Open for day 2", words)
            self.assertIn("No one called tonight", words)
            hint = "Tap a shelf to change it" if tall else "Click a shelf to change it"
            self.assertIn(hint, words)
            game.offer = Offer(Ware.RELIC, 3, 54)
            words = drawn(game).words()
            self.assertIn("3 cursed relic for 54c", words)
            self.assertIn("Buy (the guard won't like it)", words)
            game.shop.coin = 500
            game.order(0)
            words = drawn(game).words()
            self.assertIn(f"Order {game.shop.crate_cost(Ware.SALVE)}c · 1 coming", words)
            self.assertIn(f"Ordered a crate of healing salve for {game.note_coin}c", words)

    def test_the_weeks_end_kept_or_shut(self) -> None:
        game = Week(1)
        game.start()
        game.takings = [30, 45]
        game.end()
        words = drawn(game).words()
        self.assertIn("The week is done", words)
        self.assertIn("Each day: 30c  45c", words)
        self.assertIn("Enter for a new week", words)
        shut = Week(1, tall=True)
        shut.start()
        shut.shop.standing[Faction.GUARD] = 0
        shut.step()
        words = drawn(shut).words()
        self.assertIn("The guard shut the shop on day 1", words)
        self.assertIn("New game for a new week", words)


class SaidTests(unittest.TestCase):
    def test_every_note_has_words(self) -> None:
        for note in Note:
            self.assertTrue(said(note, Ware.SALVE, 5), note)
            self.assertTrue(said(note, None, 0), note)
        self.assertEqual(said(None, None, 0), "")
        self.assertEqual(said(Note.SOLD, Ware.SCROLL, 22), "Sold the spell scroll for 22c")


class ClassicDrawingTests(unittest.TestCase):
    def test_the_old_shop_draws_open_and_closed(self) -> None:
        game = Store(1, TALL)
        game.start()
        for _ in range(20 * STEPS_A_SECOND):
            game.step()
        sketch = drawn(game, DARK)
        self.assertTrue(sketch.words())
        game.end()
        self.assertTrue(drawn(game).words())


class SpecTests(unittest.TestCase):
    def test_the_spec_offers_both_modes_wide_and_upright(self) -> None:
        self.assertEqual(
            (SPEC.key, SPEC.name, SPEC.icon), ("arcanesupplies", "Arcane Supplies", "🔮")
        )
        self.assertEqual(SPEC.variants, MODES)
        self.assertIs(SPEC.make, make)
        self.assertIs(PHONE.make, make_tall)
        self.assertTrue(SPEC.taps)
        assert PHONE.banner_at is not None and SPEC.banner_at is not None
        self.assertGreater(PHONE.banner_at, SPEC.banner_at)
        self.assertEqual(SPEC.prizes(Week(1)), 0, "no prizes on its own")


if __name__ == "__main__":
    unittest.main()
