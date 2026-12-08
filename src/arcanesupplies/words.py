"""What the game says: a finished week, the shopkeeper's level, the records (no toolkit)."""

from __future__ import annotations

from arcanesupplies.ledger import Finished
from arcanesupplies.modes import CLASSIC, WEEK
from arcanesupplies.progress import Progress
from arcanesupplies.save import Save


def finished_text(done: Finished) -> str:
    """Return what's said when a week, or a classic day, ends."""
    if done.mode == CLASSIC:
        said = f"Made {done.score:,}c"
    elif done.shut:
        said = f"The guard shut the shop on day {done.days}: made {done.score:,}c"
    else:
        said = f"A week's trading done: made {done.score:,}c"
    if done.new_best:
        said += ", your best yet!"
    else:
        said += f". Your best is {done.best_before:,}c."
    if done.xp:
        said += f" +{done.xp} XP."
    if done.levelled:
        said += f" You reached level {done.level_after}!"
    return said


def keeper_text(progress: Progress) -> str:
    """Return the shopkeeper's level and how far into the next: ``Shopkeeper 3 · 4/6 XP``."""
    if progress.top:
        return f"Shopkeeper {progress.level} · every shelf and ware open"
    into, needed = progress.into
    return f"Shopkeeper {progress.level} · {into}/{needed} XP"


def record_lines(save: Save) -> tuple[str, ...]:
    """Return the best scores, games played, the best day and the weeks kept, a line each."""
    weeks = save.played.get(WEEK, 0)
    classic = save.played.get(CLASSIC, 0)
    return (
        f"Week: best {save.best.get(WEEK, 0):,}c, {weeks:,} weeks",
        f"Classic: best {save.best.get(CLASSIC, 0):,}c, {classic:,} days",
        f"Best day's takings: {save.best_day:,}c",
        f"Weeks kept to the end: {save.weeks:,}",
    )
