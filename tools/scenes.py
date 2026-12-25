"""The scenes ``task record`` plays (see ``alloengine.recording``): shops of every sort.

Whole weeks and classic days kept by a hand that sells, haggles, blunders, orders and buys from the
smuggler, by key and by click, wide and upright, at every level that opens something; a click on
and just beside every shelf and button, by day and in the evening; every inspection; every note
the shop can say; and who comes in to shops of every standing.
"""

from __future__ import annotations

import random
import sys
from collections.abc import Callable, Iterator
from dataclasses import fields
from functools import partial
from pathlib import Path
from typing import cast

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "tests"))

from alloengine.recording import Look, Scene
from arcadekit.core import STEPS_A_SECOND, Control
from sketchkit.sketch import Sketch
from test_drawing import Recorder

from arcanesupplies.classic.layout import Box
from arcanesupplies.classic.store import GOODS, Good, Store
from arcanesupplies.drawing.game import draw_game
from arcanesupplies.drawing.said import said
from arcanesupplies.modes import CLASSIC, WEEK, make
from arcanesupplies.palette import DARK, LIGHT
from arcanesupplies.shopkeeper import Shopkeeper
from arcanesupplies.week.customers import Customer, arrive, weights
from arcanesupplies.week.day import CAUGHT_HEAT, DISTRUST, WARY, WATCHING, Note
from arcanesupplies.week.game import DAYS, Week
from arcanesupplies.week.shop import START_STOCK, Shop
from arcanesupplies.week.smuggler import Offer
from arcanesupplies.week.wares import FACTIONS, WARES, Faction, Ware

Game = Store | Week
LEVELS = (1, 2, 3, 4, 5, 6, 7)  # each opens a ware or a shelf
SAID_EVERY, SEEN_EVERY = 12, 180  # steps
LONG = 12 * 60 * STEPS_A_SECOND  # more than a week lasts
BESIDE = 0.05  # how far off a box's edge a click just misses it


def _key(ware: Ware | Good | None) -> str | None:
    return ware.key if ware is not None else None


def state(game: Game) -> str:
    """Return all that's going on, as a player would meet it."""
    said_of: list[object] = [
        game.phase.name, game.score, game.seconds, game.picked, game.random.getstate()[1][-1],
    ]  # fmt: skip
    if isinstance(game, Store):
        said_of += [
            game.coin, game.stars, game.served, game.visitors, game.closed, game.showing,
            _key(game.note_good), game.note_coin,
            {good.key: count for good, count in game.stock.items()},
            {good.key: at for good, at in game.arriving.items()},
            [(c.good.key, c.offer, c.limit, c.patience, c.most) for c in game.queue],
        ]  # fmt: skip
        return repr(said_of)
    shop, day = game.shop, game.day
    said_of += [
        game.number, game.evening, game.takings, game.trusted, game.shut,
        game.offer and (game.offer.ware.key, game.offer.count, game.offer.price),
        game.note and game.note.name, _key(game.note_ware), game.note_coin,
        shop.coin, shop.heat, {f.key: at for f, at in shop.standing.items()},
        [_key(ware) for ware in shop.shelves], {w.key: count for w, count in shop.stock.items()},
        {w.key: count for w, count in shop.ordered.items()},
        day.seconds, day.served, day.visitors, day.taken, day.done,
        day.showing and day.showing.name, _key(day.note_ware), day.note_coin,
        {w.key: at for w, at in day.arriving.items()},
        [(c.faction.key, _key(c.ware), c.offer, c.limit, c.patience, c.most, c.inspected)
         for c in day.queue],
    ]  # fmt: skip
    return repr(said_of)


def seen(game: Game, *, dark: bool = False) -> Look:
    """Return what's drawn of ``game``."""
    sketch = Recorder(DARK if dark else LIGHT)
    draw_game(cast(Sketch, sketch), game)
    return Look(repr(sketch.marks))


# ----- whole games -----


class Hand:
    """Someone keeping the shop, by key or by click: mostly well, sometimes not."""

    def __init__(self, game: Game, seed: int, *, clicks: bool, crooked: bool) -> None:
        """Keep ``game``; a ``crooked`` hand buys from the smuggler and never turns to the law."""
        self.game = game
        self.random = random.Random(seed)
        self.clicks = clicks
        self.crooked = crooked

    def act(self) -> None:
        """Do one thing the moment calls for."""
        game = self.game
        if isinstance(game, Week) and game.evening:
            self._evening(game)
        else:
            self._serve(game)

    def _serve(self, game: Game) -> None:
        shelves: list[Ware | None] | list[Good]
        if isinstance(game, Week):
            front, shelves = game.day.front, game.shop.shelves
            wants: Ware | Good | None = front.ware if front is not None else None
        else:
            served, shelves = game.front, list(GOODS)
            wants = served.good if served is not None else None
        chance = self.random.random()
        if chance < 0.08:
            self._do(self.random.randrange(len(shelves)), "sell")
        elif chance < 0.18:
            self._do(self.random.randrange(len(shelves)), "crate")
        elif chance < 0.3:
            self._press("haggle")
        elif wants is None or wants not in shelves:
            if self.random.random() < 0.4:
                self._press("away")
        else:
            at = [_key(ware) for ware in shelves].index(wants.key)
            self._do(at, "sell")

    def _evening(self, game: Week) -> None:
        chance = self.random.random()
        shelf = self.random.randrange(len(game.shop.shelves))
        if self.crooked and game.offer is not None and chance < 0.6:
            self._press("buy")
        elif self.crooked and game.shop.contraband == 0 and any(
            game.shop.stock[ware] for ware in WARES if ware.illicit
        ):  # fmt: skip
            self._do(shelf, "change")
        elif chance < 0.25:
            self._do(shelf, "change")
        elif chance < 0.7:
            self._do(shelf, "crate")
        else:
            self._press("open")

    def _do(self, shelf: int, what: str) -> None:
        """Do ``what`` at ``shelf``: click it, or its button, or go to it by the keys."""
        game = self.game
        if self.clicks:
            boxes = game.layout.orders if what == "crate" else game.layout.shelves
            game.point(*boxes[shelf].middle, alt=what == "change" and self.random.random() < 0.3)
            return
        while game.picked != shelf:
            _tap(game, Control.RIGHT if self.random.random() < 0.7 else Control.LEFT)
        _tap(game, {"sell": Control.ACTION, "crate": Control.DOWN, "change": Control.UP}[what])

    def _press(self, what: str) -> None:
        """Press one of the shop's other buttons, or its key."""
        if self.clicks:
            box: Box = getattr(self.game.layout, what)
            self.game.point(*box.middle)
            return
        keys = {"haggle": Control.UP, "away": Control.ALT, "buy": Control.ALT}
        _tap(self.game, keys.get(what, Control.ACTION))


def _tap(game: Game, control: Control) -> None:
    game.press(control)
    game.release(control)


def kept(
    seed: int, mode: str, level: int = 1, *, tall: bool = False, clicks: bool = False,
    crooked: bool = False, idle: float = 0.0,
) -> Iterator[str | Look]:  # fmt: skip
    """Keep a shop from opening to closing (``idle``: how often the hand does nothing)."""
    game = make(seed, mode, Shopkeeper(level), tall=tall)
    hand = Hand(game, seed, clicks=clicks, crooked=crooked)
    yield state(game)
    yield seen(game)
    game.start()
    for step in range(LONG):
        if game.over:
            break
        if step % 60 == 0 and hand.random.random() >= idle:
            hand.act()
            yield state(game)
        game.step()
        if step % SAID_EVERY == 0:
            yield state(game)
        if step % SEEN_EVERY == 0:
            yield seen(game, dark=step % (2 * SEEN_EVERY) == 0)
    yield state(game)
    yield seen(game)
    yield seen(game, dark=True)


# ----- clicks -----


def _boxes(game: Game) -> dict[str, Box]:
    found: dict[str, Box] = {}
    for part in fields(game.layout):
        value = getattr(game.layout, part.name)
        if isinstance(value, Box):
            found[part.name] = value
        elif isinstance(value, tuple) and value and isinstance(value[0], Box):
            found |= {f"{part.name} {at}": box for at, box in enumerate(value)}
    return found


def _around(box: Box) -> Iterator[tuple[float, float]]:
    """Give the middle of ``box``, points just inside each edge, and points just outside."""
    across, down = box.middle
    yield across, down
    right, bottom = box.left + box.width, box.top + box.height
    for off in (BESIDE, -BESIDE):
        yield box.left + off, down
        yield right - off, down
        yield across, box.top + off
        yield across, bottom - off


def _busy_day(level: int, *, tall: bool) -> Week:
    game = Week(3, level, tall=tall)
    game.start()
    ware = game.shop.shelves[0]
    assert ware is not None
    game.day.queue = [
        Customer(ware.faction, ware, ware.price, ware.price * 2, 9.0, 12.0),
        Customer(Faction.GUARD, None, 0, 0, 3.0, 4.0),
    ]
    game.shop.coin = 200
    return game


def _busy_evening(level: int, *, tall: bool) -> Week:
    game = _busy_day(level, tall=tall)
    game.evening = True
    game.offer = Offer(Ware.DUST, 3, 30)
    return game


def _busy_store(_level: int, *, tall: bool) -> Store:
    game = make(3, CLASSIC, tall=tall)
    assert isinstance(game, Store)
    game.start()
    for _ in range(9 * STEPS_A_SECOND):
        game.step()
    game.coin = 200
    return game


def clicked(shop: Callable[..., Game], level: int, *, tall: bool) -> Iterator[str | Look]:
    """Click on and just beside everything in the shop, each on a shop of its own."""
    game = shop(level, tall=tall)
    yield seen(game)
    yield seen(game, dark=True)
    for name, box in _boxes(game).items():
        for at, (x, y) in enumerate(_around(box)):
            for alt in (False, True):
                game = shop(level, tall=tall)
                game.point(x, y, alt=alt)
                yield f"{name} {at} {alt}: {state(game)}"
        yield seen(game)


# ----- the guard, the notes, and who comes in -----


def inspected(heat: int, standing: int, *, crooked: bool, coin: int = 200) -> Iterator[str | Look]:
    """Have a guard reach the counter, with and without anything to find."""
    for wants in (None, Ware.OIL):
        game = _busy_day(3, tall=False)
        game.shop.heat = heat
        game.shop.coin = coin
        game.shop.standing[Faction.GUARD] = standing
        if crooked:
            game.shop.shelves[1] = Ware.DUST
            game.shop.stock[Ware.DUST] = START_STOCK
        price = wants.price if wants is not None else 0
        game.day.queue = [Customer(Faction.GUARD, wants, price, price, 3.0, 4.0)]
        yield seen(game)
        for step in range(5 * STEPS_A_SECOND):
            if game.over:
                break
            game.step()
            if step % SAID_EVERY == 0:
                yield state(game)
        yield seen(game)
        yield state(game)


def every_note() -> Iterator[str | Look]:
    """Say everything the shop can, by day and in the evening."""
    for note in Note:
        for ware in (None, Ware.CRYSTAL):
            yield said(note, ware, 7)
        for shop in (_busy_day, _busy_evening):
            game = shop(1, tall=False)
            game.note = game.day.note = note
            game.day._note_until = 1.0
            yield seen(game)


def ended(number: int, guard: int, *, tall: bool) -> Iterator[str | Look]:
    """Close the last day, or have the guard shut the shop, and see what's said of the week."""
    game = _busy_day(5, tall=tall)
    game.number = number
    game.takings = [12, -3, 40][: number - 1]
    game.shop.standing[Faction.GUARD] = guard
    game.day.seconds = 89.9
    for _ in range(30):
        game.step()
        yield state(game)
    yield seen(game)


def opened(mode: str, control: Control | None) -> Iterator[str | Look]:
    """Open the shop on a key, or a click on its first shelf, which does nothing more."""
    game = make(1, mode)
    if control is None:
        game.point(*game.layout.shelves[0].middle)
    else:
        _tap(game, control)
    yield state(game)
    yield seen(game)


def skint() -> Iterator[str | Look]:
    """Try to buy from the smuggler, and to order, with next to nothing in the till."""
    game = _busy_evening(3, tall=False)
    game.shop.coin = 5
    for control in (Control.ALT, Control.DOWN):
        _tap(game, control)
        yield state(game)
        yield seen(game)


def comers(level: int) -> Iterator[str]:
    """Say who comes in, wanting and offering what, to shops of many standings and heats."""
    for standing in (0, 25, 50, 70, 100):
        for heat in (0, 40, 100):
            for illicit in (False, True):
                shop = Shop(level)
                shop.standing = dict.fromkeys(FACTIONS, standing)
                shop.heat = heat
                if illicit:
                    shop.shelves[0] = Ware.RELIC
                    shop.stock[Ware.RELIC] = 2
                drawn = random.Random(standing + heat)
                likely = {faction.key: weight for faction, weight in weights(shop).items()}
                yield repr((standing, heat, illicit, likely))
                for _ in range(40):
                    c = arrive(drawn, shop, 10.0)
                    yield repr((c.faction.key, _key(c.ware), c.offer, c.limit, c.patience))


HEATS = (0, CAUGHT_HEAT, WARY - 1, WARY, WATCHING - 1, WATCHING, 100)

SCENES: dict[str, Scene] = {
    **{f"week {seed}, level {LEVELS[seed % 7]}, {how}":
       partial(kept, seed, WEEK, LEVELS[seed % 7], tall=tall, clicks=clicks, crooked=crooked)
       for seed, (how, tall, clicks, crooked) in enumerate((
           ("keys", False, False, False), ("clicks", False, True, False),
           ("upright, taps", True, True, False), ("crooked, keys", False, False, True),
           ("crooked, clicks", False, True, True), ("crooked, upright", True, True, True),
           ("upright, keys", True, False, False)) * 2)},
    "week, no one serving": partial(kept, 2, WEEK, 3, idle=0.93),
    "week, slow and crooked": partial(kept, 8, WEEK, 6, crooked=True, idle=0.5),
    **{f"classic {seed}, {how}": partial(kept, seed, CLASSIC, tall=tall, clicks=clicks)
       for seed, (how, tall, clicks) in enumerate((
           ("keys", False, False), ("clicks", False, True), ("upright, taps", True, True)) * 3)},
    "classic, no one serving": partial(kept, 2, CLASSIC, idle=0.98),
    **{f"clicks by {when}, level {level}, {'upright' if tall else 'wide'}":
       partial(clicked, shop, level, tall=tall)
       for when, shop in (("day", _busy_day), ("evening", _busy_evening))
       for level in (1, 3, 5, 7) for tall in (False, True)},
    **{f"clicks in the classic, {'upright' if tall else 'wide'}":
       partial(clicked, _busy_store, 1, tall=tall) for tall in (False, True)},
    **{f"inspected at heat {heat}, standing {standing}, {'crooked' if crooked else 'honest'}":
       partial(inspected, heat, standing, crooked=crooked)
       for heat in HEATS for standing in (10, DISTRUST - 1, DISTRUST, 60)
       for crooked in (False, True)},
    "inspected, and too poor for the fine": partial(inspected, 100, 60, crooked=True, coin=30),
    "every note": every_note,
    "an evening with an empty till": skint,
    **{f"{mode} opened by {control.name.lower() if control else 'a click'}":
       partial(opened, mode, control)
       for mode in (WEEK, CLASSIC) for control in (None, Control.ACTION, Control.DOWN)},
    **{f"day {number} ends, the guard at {guard}, {'upright' if tall else 'wide'}":
       partial(ended, number, guard, tall=tall)
       for number in (1, 2, DAYS) for guard in (0, 1, 50) for tall in (False, True)},
    **{f"who comes in at level {level}": partial(comers, level) for level in LEVELS},
}  # fmt: skip
"""Every scene, by its name."""
