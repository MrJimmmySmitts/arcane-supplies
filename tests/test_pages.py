"""Tests for the shop's pages: what's pressed is what's drawn, and each part imports by itself."""

from __future__ import annotations

import subprocess
import sys
import unittest

from arcadekit.vector import Vec
from hudkit.pieces import Page, Piece
from hudkit.place import Box

from arcanesupplies.classic.layout import TALL, WIDE
from arcanesupplies.classic.store import Store
from arcanesupplies.drawing.classic import store_page
from arcanesupplies.drawing.parts import Fixture
from arcanesupplies.drawing.week import page_of
from arcanesupplies.week.game import Week


def at_work(level: int = 1, *, tall: bool = False, evening: bool = False) -> Week:
    week = Week(1, level, tall=tall)
    week.start()
    week.evening = evening
    return week


def pressable(page: Page[Week]) -> list[Piece[Week]]:
    return [piece for piece in page.pieces if not isinstance(piece, Fixture)]


class PageTests(unittest.TestCase):
    def test_every_piece_to_press_is_found_where_it_stands(self) -> None:
        for level in (1, 3, 5, 7):
            for tall in (False, True):
                for evening in (False, True):
                    week = at_work(level, tall=tall, evening=evening)
                    box = Box(0, 0, week.width, week.height)
                    page = page_of(week)
                    pieces = pressable(page)
                    self.assertEqual(len(pieces), 2 * len(week.shop.shelves) + 2)
                    for piece in pieces:
                        with self.subTest(piece.key, level=level, tall=tall, evening=evening):
                            found = page.find(page.box_of(piece.key, box).centre, box, week)
                            self.assertIs(found and found[0], piece)

    def test_what_theres_only_to_look_at_isnt_pressed(self) -> None:
        week = at_work()
        layout = week.layout
        day = week.day
        for box in (layout.counter, layout.standings, layout.spots[0]):
            week.point(*box.centre)
        week.point(layout.deal.x + 0.1, layout.deal.y + 0.1)
        self.assertIsNone(day.note, "nothing happened")

    def test_nothing_is_pressed_once_the_weeks_over(self) -> None:
        week = at_work()
        week.end()
        self.assertEqual({type(p).__name__ for p in pressable(page_of(week))}, {"Shelf"})
        box = Box(0, 0, week.width, week.height)
        self.assertIsNone(page_of(week).press(week.layout.shelves[0].centre, box, week))

    def test_the_second_button_changes_a_shelf_the_other_way(self) -> None:
        there, back = at_work(7, evening=True), at_work(7, evening=True)
        for week, alt in ((there, False), (back, True)):
            for _ in range(2):
                week.point(*week.layout.shelves[0].centre, alt=alt)
        self.assertNotEqual(there.shop.shelves[0], back.shop.shelves[0])
        there.point(*there.layout.shelves[0].centre, alt=True)
        there.point(*there.layout.shelves[0].centre, alt=True)
        self.assertEqual(there.shop.shelves, at_work(7).shop.shelves, "back where it was")

    def test_the_classic_presses_what_it_draws(self) -> None:
        for layout in (WIDE, TALL):
            store = Store(1, layout)
            page, box = store_page(layout), Box(0, 0, layout.width, layout.height)
            for piece in page.pieces:
                if not isinstance(piece, Fixture):
                    found = page.find(page.box_of(piece.key, box).centre, box, store)
                    self.assertIs(found and found[0], piece, piece.key)
            self.assertIsNone(page.find(Vec(*layout.counter.centre), box, store))


class ImportTests(unittest.TestCase):
    def test_the_rules_and_the_pages_can_each_be_imported_first(self) -> None:
        rules = ("classic.goods", "classic.store", "week.game")
        pages = ("classic", "week", "day", "evening", "parts")
        for name in (*rules, *(f"drawing.{page}" for page in pages)):
            with self.subTest(name):
                command = [sys.executable, "-c", f"import arcanesupplies.{name}"]
                run = subprocess.run(command, capture_output=True, text=True)
                self.assertEqual(run.returncode, 0, run.stderr[-300:])


if __name__ == "__main__":
    unittest.main()
