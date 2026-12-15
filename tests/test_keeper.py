"""Tests for the keeper: a finished game noted, the words, and what the screens are given."""

from __future__ import annotations

import tempfile
import unittest
from pathlib import Path

from arcadeshell.records import record_text
from records_help import bests, book, top

from arcanesupplies.classic.store import Store
from arcanesupplies.keeper import Keeper
from arcanesupplies.ledger import note
from arcanesupplies.modes import CLASSIC, MODES, WEEK, make
from arcanesupplies.palette import DARK
from arcanesupplies.progress import STEP, TOP, Progress, level_for, xp_earned, xp_for
from arcanesupplies.save import NAME, Save, read
from arcanesupplies.shopkeeper import Shopkeeper
from arcanesupplies.spec import SPEC
from arcanesupplies.week.game import DAYS, TRUSTED_AT, Week
from arcanesupplies.week.wares import SHELF_LEVELS, Faction
from arcanesupplies.words import finished_text, keeper_text, record_lines


def week(score: int, takings: list[int], *, shut: bool = False, trusted: int = 0) -> Week:
    """Return a week over: ``score`` made over ``takings``, shut early or not."""
    game = Week(1)
    game.start()
    game.takings = list(takings)
    for faction in (Faction.GUILD, Faction.TOWNSFOLK)[:trusted]:
        game.shop.standing[faction] = TRUSTED_AT
    if shut:
        game.shop.standing[Faction.GUARD] = 0
    game.end()
    game.score = score
    return game


def classic(score: int) -> Store:
    """Return a classic day over, with ``score``."""
    game = Store(1)
    game.start()
    game.score = score
    game.end()
    return game


class ModesTests(unittest.TestCase):
    def test_the_week_first_and_the_classic_beside_it(self) -> None:
        self.assertEqual(MODES, ((WEEK, "Week"), (CLASSIC, "Classic")))
        self.assertIsInstance(make(1, CLASSIC, Shopkeeper(5)), Store)
        made = make(1, WEEK, Shopkeeper(5))
        assert isinstance(made, Week)
        self.assertEqual((made.level, len(made.shop.shelves)), (5, 5))
        self.assertIsInstance(make(1, "anything else"), Week)


class ProgressTests(unittest.TestCase):
    def test_days_and_trust_earn_experience_and_the_classic_none(self) -> None:
        self.assertEqual(xp_earned(week(50, [10] * DAYS, trusted=2)), DAYS + 2)
        self.assertEqual(xp_earned(classic(400)), 0)

    def test_levels_come_from_experience_up_to_the_last_shelf(self) -> None:
        self.assertEqual(TOP, SHELF_LEVELS[-1])
        self.assertEqual([xp_for(n) for n in (0, 1, 2, 3)], [0, 0, STEP, 3 * STEP])
        self.assertEqual((level_for(STEP - 1), level_for(STEP)), (1, 2))
        self.assertEqual(level_for(10**9), TOP)
        self.assertEqual(Progress(xp_for(TOP)).into, (0, 0))


class LedgerTests(unittest.TestCase):
    def test_a_week_notes_its_score_its_best_day_and_a_week_kept(self) -> None:
        save = Save()
        done = note(save, week(300, [40, 90, 60, 50, 30, 20, 10]))
        self.assertTrue(done.new_best, "a first week")
        self.assertEqual((done.days, done.xp, save.xp), (DAYS, DAYS, DAYS))
        self.assertEqual((bests(save), save.played), ({WEEK: 300}, {WEEK: 1}))
        self.assertEqual((save.best_day, save.weeks), (90, 1))
        cut = note(save, week(100, [20, 120], shut=True))
        self.assertFalse(cut.new_best)
        self.assertTrue(cut.shut)
        self.assertEqual((bests(save)[WEEK], save.best_day, save.weeks), (300, 120, 1))

    def test_a_classic_day_has_its_own_best_and_teaches_nothing(self) -> None:
        save = Save()
        done = note(save, classic(250))
        self.assertEqual((done.mode, done.days, done.xp, save.xp), (CLASSIC, 0, 0, 0))
        self.assertEqual((bests(save), save.best_day), ({CLASSIC: 250}, 0))


class WordsTests(unittest.TestCase):
    def test_what_a_finished_game_says(self) -> None:
        save = Save(xp=STEP - 3)
        first = finished_text(note(save, week(800, [100] * 3)))
        self.assertEqual(
            first, "A week's trading done: made 800c, your best yet! +3 XP. You reached level 2!"
        )
        shut = finished_text(note(save, week(100, [10, 20], shut=True)))
        self.assertEqual(
            shut, "The guard shut the shop on day 2: made 100c. Your best is 800c. +2 XP."
        )
        self.assertEqual(finished_text(note(save, classic(70))), "Made 70c, your best yet!")

    def test_the_shopkeeper_and_the_records(self) -> None:
        self.assertEqual(keeper_text(Progress(STEP + 1)), f"Shopkeeper 2 · 1/{2 * STEP} XP")
        self.assertIn("every shelf", keeper_text(Progress(xp_for(TOP))))
        save = Save(
            records=book({WEEK: 1500}), played={WEEK: 4, CLASSIC: 1}, best_day=180, weeks=3
        )
        self.assertEqual(
            record_lines(save),
            (
                "Week: best 1,500c, 4 weeks",
                "Classic: best 0c, 1 days",
                "Best day's takings: 180c",
                "Weeks kept to the end: 3",
            ),
        )


class KeeperTests(unittest.TestCase):
    def setUp(self) -> None:
        self._dir = tempfile.TemporaryDirectory()
        self.addCleanup(self._dir.cleanup)
        self.path = Path(self._dir.name) / NAME
        self.told: list[str] = []
        self.changes = 0

        def changed() -> None:
            self.changes += 1

        self.keeper = Keeper(self.path, DARK, self.told.append, changed)

    def test_it_gives_the_screens_the_shopkeeper_the_mode_and_the_best(self) -> None:
        self.assertEqual(self.keeper.player(SPEC), Shopkeeper(1))
        self.assertEqual(self.keeper.variant(SPEC), WEEK)
        self.assertEqual(record_text(self.keeper.records(SPEC, WEEK), 0), "0")
        self.assertIs(self.keeper.colours, DARK)
        self.assertIsNone(self.keeper.prize_earned(SPEC), "no prizes on its own")

    def test_a_mode_picked_is_remembered_and_a_strange_one_is_not(self) -> None:
        self.keeper.remember_variant(SPEC, CLASSIC)
        self.assertEqual(read(self.path).mode, CLASSIC)
        self.keeper.remember_variant(SPEC, "tetris")
        self.assertEqual(read(self.path).mode, CLASSIC)

    def test_a_finished_game_is_written_at_once_and_said(self) -> None:
        self.keeper.save.xp = STEP - 1
        said = self.keeper.finished(SPEC, week(600, [100, 100]), WEEK)
        self.assertIn("your best yet!", said)
        self.assertIn("level 2", said)
        self.assertEqual(self.changes, 1)
        self.assertEqual(bests(read(self.path)), {WEEK: 600})
        self.assertEqual(self.keeper.player(SPEC).level, 2)
        self.assertEqual(top(self.keeper.records(SPEC, WEEK)), 600)
        self.keeper.say("hello")
        self.assertEqual(self.told, ["hello"])

    def test_a_game_of_another_kind_is_not_noted(self) -> None:
        self.assertEqual(self.keeper.finished(SPEC, object(), WEEK), "")  # type: ignore[arg-type]
        self.assertEqual(self.changes, 0)

    def test_a_damaged_save_is_said_and_set_aside(self) -> None:
        self.path.write_text("{oops", encoding="utf-8")
        Keeper(self.path, DARK, self.told.append)
        self.assertIn("damaged", self.told[-1])


if __name__ == "__main__":
    unittest.main()
