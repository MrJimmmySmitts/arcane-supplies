"""Arcane Supplies as arcadeshell's screens show it: :data:`SPEC` and :data:`PHONE` (no toolkit).

One :class:`~arcadeshell.spec.GameSpec` for the desktop (the shop laid out wide)
and a copy for the phone (upright): the two modes, the drawing, and how to play.
An app that brings the game into its own (with its own key, name or level) makes
a copy with :func:`dataclasses.replace`.
"""

from __future__ import annotations

from dataclasses import replace

from arcadeshell.spec import GameSpec

from arcanesupplies.drawing.game import draw_game
from arcanesupplies.modes import MODES, make, make_tall
from arcanesupplies.week.layout import layout_for
from arcanesupplies.week.wares import SHELVES_FIRST

CONTROLS = (
    "By day: click a shelf to sell the customer what they want  ·  Haggle asks for more"
    "  ·  Rush restocks now, dearly  ·  keys: ← → pick a shelf, Enter sells, ↑ haggles,"
    " ↓ rushes, X turns away  ·  In the evening: click a shelf to change its ware, Order"
    " crates for the morning, Open for the next day"
)
"""How to play, on the desktop."""
TOUCH_HELP = (
    "Week: seven short days at a magic shop. Tap the shelf with what the customer at the"
    " front wants, to sell it at their offer; Haggle asks for more, but push past their"
    " limit and they leave.",
    "Customers are townsfolk, the mage guild or the town guard. Selling to them raises the"
    " shop in their eyes and brings more of them, paying more; keeping them waiting, or"
    " turning them away, does the opposite.",
    "In the evening, tap a shelf to change what's on it, and order crates for the morning"
    " (cheaper than a rush in the day). Then open for the next day.",
    "Some evenings a smuggler calls. Hooded strangers pay well for illicit wares, but each"
    " sale raises the heat, and a guard at the counter while it's high inspects the"
    " shelves. If the guard turns against you, they shut the shop.",
    "Classic: the old shop, a single day with bread, cheese, candles and rope.",
    "Weeks kept raise your level, which opens more shelves and dearer wares.",
)
"""How to play, on the phone."""

SPEC = GameSpec(
    key="arcanesupplies",
    name="Arcane Supplies",
    make=make,
    draw=draw_game,
    icon="🔮",
    ready="Click or press Enter to open the shop",
    variants=MODES,
    counter="MADE",
    over_banner=False,
    banner_at=layout_for(SHELVES_FIRST).banner_at,
    controls=CONTROLS,
    touch_help=TOUCH_HELP,
    touch_ready="Tap to open the shop",
    taps=True,
)
"""The magic shop laid out wide, the Week first."""
PHONE = replace(SPEC, make=make_tall, banner_at=layout_for(SHELVES_FIRST, tall=True).banner_at)
"""The shop upright, to fill a phone held the usual way."""
