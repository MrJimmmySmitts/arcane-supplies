"""The game on its own, as arcadeshell's screens see it: a :class:`Keeper` (no toolkit).

It's the ``GameHost`` both screens are given: the shopkeeper's level from its
experience, the mode last picked, the best score to beat, and each finished
game noted in the save (:mod:`arcanesupplies.save`), which is written at once.
What it says goes to ``tell`` (the screen's status bar, or a message on the
phone).
"""

from __future__ import annotations

from collections.abc import Callable
from pathlib import Path
from typing import TYPE_CHECKING, Any

from arcanesupplies.classic.store import Store
from arcanesupplies.ledger import note
from arcanesupplies.progress import Progress
from arcanesupplies.save import RANKING, load, store
from arcanesupplies.shopkeeper import Shopkeeper
from arcanesupplies.week.game import Week
from arcanesupplies.words import finished_text

if TYPE_CHECKING:
    from arcadekit.core import ArcadeGame
    from arcadeshell.spec import GameSpec
    from recordkit.board import Board
    from sketchkit.palette import Palette


class Keeper:
    """The save, kept for the screens; ``changed`` hears of each game noted."""

    def __init__(
        self,
        path: Path,
        colours: Palette,
        tell: Callable[[str], None],
        changed: Callable[[], None] = lambda: None,
    ) -> None:
        """Read the save at ``path`` (a damaged one is put aside, and ``tell`` hears why)."""
        self.path = path
        self.colours = colours
        self.tell = tell
        self.changed = changed
        self.save, problem = load(path)
        if problem:
            tell(problem)

    @property
    def progress(self) -> Progress:
        """Return the shopkeeper's experience and level."""
        return Progress(self.save.xp)

    def player(self, spec: GameSpec[Any]) -> Shopkeeper:
        """Return the shopkeeper: their level."""
        del spec
        return Shopkeeper(self.progress.level)

    def variant(self, spec: GameSpec[Any]) -> str:
        """Return the mode last picked."""
        del spec
        return self.save.mode

    def remember_variant(self, spec: GameSpec[Any], variant: str) -> None:
        """Remember ``variant`` as the mode picked."""
        if variant in (key for key, _name in spec.variants):
            self.save.mode = variant
            store(self.path, self.save)

    def records(self, spec: GameSpec[Any], variant: str) -> Board:
        """Return the top 10 scores at ``variant`` (the mode)."""
        del spec
        return self.save.records.board(variant, RANKING)

    def finished(self, spec: GameSpec[Any], game: ArcadeGame, variant: str) -> str:
        """Note a finished game and write the save; return what to say about it."""
        del spec, variant
        if not isinstance(game, Store | Week):
            return ""
        done = note(self.save, game)
        store(self.path, self.save)
        self.changed()
        return finished_text(done)

    def prize_earned(self, spec: GameSpec[Any]) -> str | None:
        """Keep no prizes: on its own, the game has none (its spec earns none)."""
        del spec
        return None

    def say(self, message: str) -> None:
        """Tell the player ``message``."""
        self.tell(message)
