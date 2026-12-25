"""The game in arcadeshell's window and phone screen: what's its own in them (opened unseen)."""

from __future__ import annotations

import os
import tempfile
import unittest
from pathlib import Path
from unittest import mock

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")  # no windows pop up

try:
    from PySide6.QtCore import Qt
    from PySide6.QtTest import QTest
    from PySide6.QtWidgets import QApplication, QMessageBox
except ImportError:  # the desktop is optional
    QApplication = None  # type: ignore[assignment,misc]
try:
    import flet as ft
except ImportError:  # the phone's screen is optional on the desktop
    ft = None  # type: ignore[assignment]

from records_help import bests, book

from arcanesupplies.app import APP
from arcanesupplies.classic.store import Store
from arcanesupplies.modes import CLASSIC, WEEK
from arcanesupplies.palette import DARK, LIGHT
from arcanesupplies.progress import xp_for
from arcanesupplies.save import NAME, Save, read, store
from arcanesupplies.week.game import Week


class AppCase(unittest.TestCase):
    def setUp(self) -> None:
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.path = Path(folder.name) / NAME
        store(self.path, Save(xp=xp_for(2) + 1, records=book({WEEK: 1_250})))
        home = mock.patch.dict(os.environ, {"ARCANESUPPLIES_HOME": folder.name})
        home.start()
        self.addCleanup(home.stop)

    def finish(self, game: object) -> None:
        """End ``game``, a week with a new best."""
        assert isinstance(game, Week)
        game.start()
        game.takings = [100, 90]
        game.score = 1_300
        game.end()


@unittest.skipIf(QApplication is None, "PySide6 isn't installed")
class WindowTests(AppCase):
    def setUp(self) -> None:
        super().setUp()
        from arcadeshell.qt.app import GameWindow

        self.app = QApplication.instance() or QApplication([])
        self.window = GameWindow(APP, APP.save_path(), seed=1)
        self.addCleanup(self.window.close)
        self.window.show()
        self.app.processEvents()
        self.page = self.window.page

    def test_it_opens_on_the_week_with_the_shopkeeper_and_the_best(self) -> None:
        game = self.page.view.game
        assert isinstance(game, Week)
        self.assertEqual(game.level, 2, "the shopkeeper's level")
        self.assertGreater(game.width, game.height, "laid out wide")
        self.assertIn("Arcane Supplies", self.page.title.text())
        self.assertEqual(self.window.level.text(), "Shopkeeper 2 · 1/4 XP")
        self.assertEqual(self.page.bar.best.text(), "1,250")
        self.assertIs(self.window.host.colours, DARK)

    def test_a_finished_week_is_kept_and_said(self) -> None:
        self.finish(self.page.view.game)
        self.page.view.tick(0.1)
        self.assertIn("your best yet!", self.window.statusBar().currentMessage())
        self.assertEqual(bests(read(self.path))[WEEK], 1_300)
        self.assertEqual(self.window.level.text(), "Shopkeeper 2 · 3/4 XP")

    def test_a_mode_is_remembered(self) -> None:
        self.page.pick(CLASSIC)
        self.assertEqual(read(self.path).mode, CLASSIC)
        self.assertIsInstance(self.page.view.game, Store)
        self.assertEqual(self.page.bar.best.text(), "0")

    def test_records_and_the_theme(self) -> None:
        with mock.patch.object(QMessageBox, "exec", return_value=0):
            box = self.window.show_records()
        self.assertIn("Week: best 1,250c", box.text())
        self.window.theme.click()
        self.assertIs(self.window.host.colours, LIGHT)
        self.assertFalse(self.page.view.grab().isNull(), "it draws in the light theme")

    def test_esc_closes_it(self) -> None:
        QTest.keyPress(self.page, Qt.Key.Key_Escape)
        self.assertFalse(self.window.isVisible())

    def test_main_runs_the_window(self) -> None:
        from arcanesupplies.desktop import main as desktop

        with mock.patch.object(desktop, "run", return_value=0) as run:
            self.assertEqual(desktop.main(["--seed", "2"]), 0)
        run.assert_called_once_with(APP, ["--seed", "2"])


@unittest.skipIf(ft is None, "Flet isn't installed")
class PhoneTests(AppCase):
    def open(self, *, light: bool = False) -> mock.MagicMock:
        """Open the game on a stand-in page, as Flet would; return the page."""
        from arcanesupplies.phone.app import main

        page = mock.MagicMock()
        page.platform_brightness = ft.Brightness.LIGHT if light else ft.Brightness.DARK
        self.phone = main(page)
        return page

    def test_it_goes_straight_to_the_game_with_the_shopkeeper_and_the_best(self) -> None:
        page = self.open()
        self.assertEqual((page.title, page.bgcolor), ("Arcane Supplies", DARK.bg))
        self.assertIsNone(self.phone.menu)
        screen = self.phone.screen
        assert screen is not None
        self.assertIsInstance(screen.play.game, Week)
        self.assertEqual(self.phone.host.level.value, "Shopkeeper 2 · 1/4 XP")
        self.assertEqual(screen.record_text(), "1,250")
        page.show_dialog.assert_not_called()
        self.assertIs(self.phone.host.show_records(), page.show_dialog.call_args.args[0])

    def test_both_modes_are_upright(self) -> None:
        self.open()
        screen = self.phone.screen
        assert screen is not None
        for mode in (WEEK, CLASSIC):
            game = screen.play.spec.make(1, mode, None)
            self.assertGreater(game.height, game.width, mode)

    def test_a_finished_week_is_kept_and_said(self) -> None:
        page = self.open()
        screen = self.phone.screen
        assert screen is not None
        self.finish(screen.play.game)
        screen.frame(1 / 60)
        self.assertEqual(bests(read(self.path)), {WEEK: 1_300})
        self.assertEqual(self.phone.host.level.value, "Shopkeeper 2 · 3/4 XP")
        shown = [call.args[0] for call in page.show_dialog.call_args_list]
        self.assertTrue(any(isinstance(said, ft.SnackBar) for said in shown), "said")

    def test_a_light_phone_gets_the_light_theme(self) -> None:
        self.assertEqual(self.open(light=True).bgcolor, LIGHT.bg)


if __name__ == "__main__":
    unittest.main()
