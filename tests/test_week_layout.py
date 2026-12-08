"""Tests for where the week's parts sit: every shelf count, wide and upright, fits and is clear."""

from __future__ import annotations

import unittest

from arcanesupplies.classic.layout import Box
from arcanesupplies.week.layout import SPOTS, WeekLayout, layout_for
from arcanesupplies.week.wares import SHELF_LEVELS, SHELVES_FIRST

COUNTS = range(SHELVES_FIRST, SHELVES_FIRST + len(SHELF_LEVELS) + 1)


def overlap(a: Box, b: Box) -> bool:
    return (
        a.left < b.left + b.width
        and b.left < a.left + a.width
        and a.top < b.top + b.height
        and b.top < a.top + a.height
    )


def day_parts(layout: WeekLayout) -> list[tuple[str, Box]]:
    parts = [("counter", layout.counter), ("deal", layout.deal),
             ("standings", layout.standings)]  # fmt: skip
    parts += [(f"shelf {n}", box) for n, box in enumerate(layout.shelves)]
    parts += [(f"order {n}", box) for n, box in enumerate(layout.orders)]
    return parts + [(f"spot {n}", box) for n, box in enumerate(layout.spots)]


def evening_parts(layout: WeekLayout) -> list[tuple[str, Box]]:
    parts = [("standings", layout.standings), ("summary", layout.summary),
             ("smuggler", layout.smuggler), ("open", layout.open)]  # fmt: skip
    parts += [(f"shelf {n}", box) for n, box in enumerate(layout.shelves)]
    return parts + [(f"order {n}", box) for n, box in enumerate(layout.orders)]


def inside(inner: Box, outer: Box) -> bool:
    return (
        outer.left <= inner.left
        and inner.left + inner.width <= outer.left + outer.width
        and outer.top <= inner.top
        and inner.top + inner.height <= outer.top + outer.height
    )


class WeekLayoutTests(unittest.TestCase):
    def test_every_count_fits_above_the_status_and_nothing_overlaps(self) -> None:
        for tall in (False, True):
            for count in COUNTS:
                layout = layout_for(count, tall=tall)
                self.assertEqual((len(layout.shelves), len(layout.spots)), (count, SPOTS))
                for parts in (day_parts(layout), evening_parts(layout)):
                    for at, (name, box) in enumerate(parts):
                        with self.subTest(tall=tall, count=count, part=name):
                            self.assertGreaterEqual(min(box.left, box.top), 0)
                            self.assertLessEqual(box.left + box.width, layout.width)
                            self.assertLessEqual(box.top + box.height, layout.rule)
                            for other, box2 in parts[at + 1 :]:
                                self.assertFalse(overlap(box, box2), f"{name} and {other}")
                self.assertTrue(inside(layout.haggle, layout.deal))
                self.assertTrue(inside(layout.away, layout.deal))
                self.assertTrue(inside(layout.buy, layout.smuggler))
                self.assertLess(layout.rule, layout.height)

    def test_upright_is_taller_than_wide_and_for_touch(self) -> None:
        for count in COUNTS:
            tall, wide = layout_for(count, tall=True), layout_for(count)
            self.assertGreater(tall.height, tall.width)
            self.assertLess(wide.height, wide.width)
            self.assertEqual((tall.touch, wide.touch), (True, False))
        self.assertIs(layout_for(4), layout_for(4), "worked out once")


if __name__ == "__main__":
    unittest.main()
