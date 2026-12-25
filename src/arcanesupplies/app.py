"""Arcane Supplies as an app of its own: arcadeshell's :class:`~arcadeshell.app.App`.

The window and the phone's screen are arcadeshell's: this says what's particular to the game
in them, over the save its :class:`~arcanesupplies.keeper.Keeper` keeps.
"""

from __future__ import annotations

from dataclasses import replace

from arcadeshell.app import App

from arcanesupplies.keeper import Keeper
from arcanesupplies.palette import DARK, LIGHT
from arcanesupplies.save import NAME, save_dir
from arcanesupplies.spec import PHONE, SPEC
from arcanesupplies.words import keeper_text, record_lines

APP: App[Keeper] = App(
    title="Arcane Supplies",
    name="arcanesupplies",
    spec=SPEC,
    light=LIGHT,
    dark=DARK,
    make_host=Keeper,
    save_path=lambda: save_dir() / NAME,
    level_text=lambda keeper: keeper_text(keeper.progress),
    record_lines=lambda keeper: record_lines(keeper.save),
    records_tip="Your best scores, the best day and the weeks kept",
)
"""Arcane Supplies, standing alone on the desktop, the shop laid out wide."""
PHONE_APP = replace(APP, spec=PHONE)
"""The same on the phone, the shop upright."""
