"""The game on a phone: arcadeshell's game screen, on a page of its own (Flet).

:class:`PhoneHost` is the screen's host: a :class:`~arcanesupplies.keeper.Keeper` for
the save, on the page, with beside the title the shopkeeper's level and **Records**.
The theme follows the phone's light or dark mode. The game pauses when the app
goes to the background. Run it with ``flet run`` on ``mobile/src`` (or the APK).
"""

from __future__ import annotations

import contextlib
from pathlib import Path
from typing import TYPE_CHECKING, Any

import flet as ft
from arcadeshell.flet.help import show_help
from arcadeshell.flet.screen import GameScreen

from arcanesupplies.keeper import Keeper
from arcanesupplies.palette import DARK, LIGHT
from arcanesupplies.save import NAME, save_dir
from arcanesupplies.spec import PHONE
from arcanesupplies.words import keeper_text, record_lines

if TYPE_CHECKING:
    from arcadeshell.spec import GameSpec


class PhoneHost(Keeper):
    """The game's keeper on a phone's page: arcadeshell's ``FletHost``."""

    def __init__(self, page: ft.Page, path: Path) -> None:
        """Keep the save at ``path`` for the screen on ``page``, in the phone's light or dark."""
        self.page = page
        self.shopkeeper = ft.Text("", size=12)
        light = page.platform_brightness == ft.Brightness.LIGHT
        super().__init__(path, LIGHT if light else DARK, self.say, self.show_keeper)

    def say(self, message: str) -> None:
        """Show ``message`` at the bottom of the screen."""
        self.page.show_dialog(ft.SnackBar(ft.Text(message)))

    def extras(self, spec: GameSpec[Any]) -> list[ft.Control]:
        """Return the shopkeeper's level and Records, for beside the title."""
        del spec
        self.show_keeper()
        records = ft.TextButton("Records", on_click=lambda _e: self.show_records())
        return [self.shopkeeper, records]

    def show_keeper(self) -> None:
        """Show the shopkeeper's level and experience."""
        self.shopkeeper.value = keeper_text(self.progress)
        with contextlib.suppress(RuntimeError):  # not on the page yet
            self.shopkeeper.update()

    def show_records(self) -> ft.AlertDialog:
        """Pop up the best scores, the best day and the weeks kept; return the pop-up."""
        return show_help(self.page, "Records", record_lines(self.save))


def build(page: ft.Page, path: Path | None = None, seed: int | None = None) -> GameScreen:
    """Put the game on ``page`` (the save at ``path``, or the phone's), and start it."""
    page.title = "Arcane Supplies"
    host = PhoneHost(page, path or save_dir() / NAME)
    page.bgcolor = host.colours.bg
    screen = GameScreen(host, PHONE, seed)
    page.add(ft.SafeArea(ft.Container(screen.control, padding=12, expand=True), expand=True))

    def lifecycle(event: ft.AppLifecycleStateChangeEvent) -> None:
        if event.state == ft.AppLifecycleState.RESUME:
            screen.start()
        elif event.state in (ft.AppLifecycleState.PAUSE, ft.AppLifecycleState.HIDE):
            screen.stop()

    page.on_app_lifecycle_state_change = lifecycle
    screen.start()
    return screen


def main(page: ft.Page) -> None:
    """Flet's entry point: the game, full screen."""
    build(page)
