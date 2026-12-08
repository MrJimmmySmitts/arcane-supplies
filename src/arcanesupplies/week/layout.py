"""Where everything sits in the magic shop, by day and in the evening (no toolkit).

A layout is a value worked out from the number of shelves (3 to 6) and whether
it's wide (the computer) or upright (a phone): the week reads clicks from it,
and the drawing draws it. Wide, the shelves run along the top, the queue along
the bottom, the deal and the standings to the right. Upright, the shelves sit in
up to two rows of three, then the counter, the deal, the standings, the queue and
the status. In the evening the deal's place holds Open shop, the queue's the
day's summary and the smuggler.
"""

from __future__ import annotations

import math
from dataclasses import dataclass
from functools import cache

from arcanesupplies.classic.layout import Box

SPOTS = 5  # places in the queue
SHELF_WIDE = 5.6  # a shelf's height, wide
SHELF_TALL = 3.2  # and upright


@dataclass(frozen=True)
class WeekLayout:
    """The shop's size, and the place of each of its parts."""

    width: float
    height: float
    shelves: tuple[Box, ...]
    orders: tuple[Box, ...]  # each shelf's crate button (a rush by day)
    counter: Box
    deal: Box
    haggle: Box
    away: Box
    spots: tuple[Box, ...]
    standings: Box  # the three factions' bars and the heat
    rule: float  # the line over the status
    till: tuple[float, float]
    note: tuple[float, float]
    clock: tuple[float, float]
    summary: Box  # the evening: the day just gone
    smuggler: Box  # the evening: the smuggler's offer
    buy: Box
    open: Box  # the evening: open the shop for the next day
    banner_at: float
    touch: bool = False


def _shelves(count: int, top: float, width: float, rows: int, height: float) -> list[Box]:
    left = top
    across = math.ceil(count / rows)
    pitch = width / across
    return [
        Box(left + (i % across) * pitch, top + (i // across) * (height + 2.0), pitch - 0.5, height)
        for i in range(count)
    ]


def _wide(count: int) -> WeekLayout:
    width, height = 32.0, 20.0
    shelves = _shelves(count, 1.0, 30.5, 1, SHELF_WIDE)
    status = 19.0
    deal = Box(22.4, 9.0, 8.6, 4.6)
    spots = tuple(Box(1.5 + i * 4.1, 11.0, 3.4, 5.4) for i in range(SPOTS))
    return WeekLayout(
        width,
        height,
        tuple(shelves),
        tuple(Box(box.left + 0.3, 7.0, box.width - 0.6, 1.4) for box in shelves),
        counter=Box(1.0, 9.3, 20.0, 0.8),
        deal=deal,
        haggle=Box(22.7, 11.7, 3.9, 1.5),
        away=Box(26.8, 11.7, 3.9, 1.5),
        spots=spots,
        standings=Box(22.4, 14.1, 8.6, 3.9),
        rule=status - 0.9,
        till=(3.6, status),
        note=(width / 2, status),
        clock=(width - 3.6, status),
        summary=Box(1.0, 10.6, 10.0, 7.0),
        smuggler=Box(11.6, 10.6, 10.0, 7.0),
        buy=Box(12.6, 15.4, 8.0, 1.6),
        open=Box(23.4, 10.2, 6.6, 2.4),
        banner_at=13.7,
    )


def _tall(count: int) -> WeekLayout:
    width = 20.0
    rows = 1 if count <= 4 else 2
    shelves = _shelves(count, 0.6, 19.3, rows, SHELF_TALL)
    orders = tuple(Box(box.left + 0.1, box.top + box.height + 0.2, box.width - 0.2, 1.5)
                   for box in shelves)  # fmt: skip
    top = max(box.top + box.height for box in orders) + 0.6
    deal = Box(0.6, top + 0.9, 18.8, 4.6)
    button = deal.top + 2.6
    queue = top + 9.8
    status = queue + 6.6
    return WeekLayout(
        width,
        status + 1.8,
        tuple(shelves),
        orders,
        counter=Box(0.6, top, 18.8, 0.6),
        deal=deal,
        haggle=Box(1.4, button, 8.2, 1.7),
        away=Box(10.4, button, 8.2, 1.7),
        spots=tuple(Box(0.8 + i * 3.8, queue, 3.4, 5.4) for i in range(SPOTS)),
        standings=Box(0.6, top + 5.8, 18.8, 3.6),
        rule=status - 0.9,
        till=(3.4, status),
        note=(10.0, status + 1.2),
        clock=(16.4, status),
        summary=Box(0.6, queue - 0.2, 9.0, 5.6),
        smuggler=Box(10.4, queue - 0.2, 9.0, 5.6),
        buy=Box(11.0, queue + 3.6, 7.8, 1.7),
        open=Box(4.0, deal.top + 1.0, 12.0, 2.4),
        banner_at=queue + 2.7,
        touch=True,
    )


@cache
def layout_for(shelves: int, *, tall: bool = False) -> WeekLayout:
    """Return the layout for a shop of ``shelves`` shelves, upright (``tall``) or wide."""
    return _tall(shelves) if tall else _wide(shelves)
