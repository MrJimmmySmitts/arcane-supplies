"""The game's save: the shopkeeper's experience, the best scores, the best day (no toolkit).

It's a small JSON file on the device, kept with savekit: written whole each
time, and checked before it's used. A file too big, not JSON, of another shape
or with a number out of range is refused, put aside as ``save.json.damaged``
(so nothing is lost), and the shopkeeper starts afresh. Where it's kept:
:func:`save_dir`.
"""

from __future__ import annotations

import sys
from collections.abc import Mapping
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

from recordkit.book import RecordBook
from recordkit.entry import Entry
from recordkit.ranking import Ranking
from savekit import check, jsonfile, place
from savekit.check import DamagedError

from arcanesupplies.modes import MODES, WEEK

VERSION = 1
NAME = "save.json"
MOST_BYTES = 64 * 1024  # a save is a few hundred bytes
MOST_NUMBER = 10**12  # far beyond any count, score or experience
LONGEST = 16  # rows in any of its tables
MODE_KEYS = tuple(key for key, _name in MODES)


@dataclass
class Save:
    """Everything the game keeps between games; scores and counts by mode."""

    xp: int = 0
    mode: str = WEEK  # the mode last picked
    records: RecordBook = field(default_factory=RecordBook)  # a top 10 of scores by mode
    played: dict[str, int] = field(default_factory=dict)
    best_day: int = 0  # the most coin made in a day of a week
    weeks: int = 0  # weeks kept to the end (not shut early)

    def to_dict(self) -> dict[str, Any]:
        """Return the save as JSON can hold it."""
        return {
            "version": VERSION,
            "xp": self.xp,
            "mode": self.mode,
            "records": self.records.to_dict(),
            "played": dict(self.played),
            "best_day": self.best_day,
            "weeks": self.weeks,
        }

    @classmethod
    def from_dict(cls, data: object) -> Save:
        """Return the save ``data`` holds, checked.

        Raises:
            DamagedError: if it isn't a save of this version, with numbers in range.
        """
        if not isinstance(data, dict):
            raise DamagedError("not a save")
        if data.get("version") != VERSION:
            raise DamagedError(f"version {data.get('version')!r}, not {VERSION}")
        return cls(
            xp=check.whole(data.get("xp", 0), "xp", MOST_NUMBER),
            mode=check.choice(data.get("mode", WEEK), "mode", MODE_KEYS),
            records=_records(data),
            played=_by_mode(data, "played"),
            best_day=check.whole(data.get("best_day", 0), "best_day", MOST_NUMBER),
            weeks=check.whole(data.get("weeks", 0), "weeks", MOST_NUMBER),
        )


def _by_mode(data: Mapping[str, Any], name: str) -> dict[str, int]:
    counts = check.counts(data, name, LONGEST, MOST_NUMBER)
    for key in counts:
        check.choice(key, "mode", MODE_KEYS)
    return counts


RANKING = Ranking.HIGHEST
"""How the records rank: by score, any game that scored."""


def best(save: Save, mode: str) -> int:
    """Return the best score in ``mode`` (0 before the first game that scored)."""
    top = save.records.board(mode, RANKING).best
    return 0 if top is None else top.score


def _records(data: Mapping[str, Any]) -> RecordBook:
    """Return the records ``data`` holds, or the best scores an older save kept instead."""
    if "records" in data:
        book = RecordBook.from_dict(data["records"])
        for key in book.boards:
            check.choice(key, "mode", MODE_KEYS)
        return book
    book = RecordBook()
    for mode, score in _by_mode(data, "best").items():
        book.note(mode, Entry(score, 0.0), RANKING)
    return book


def read(path: Path) -> Save:
    """Return the save at ``path`` (a new one if there's none).

    Raises:
        DamagedError: if it's there but can't be read as a save.
    """
    data = jsonfile.read(path, MOST_BYTES)
    return Save() if data is None else Save.from_dict(data)


def load(path: Path) -> tuple[Save, str]:
    """Return the save at ``path``, and ``""``; or, if it's damaged, a new one and why.

    A damaged save is moved aside (``save.json.damaged``), never deleted.
    """
    save, why = jsonfile.load(path, Save.from_dict, Save, MOST_BYTES)
    if why:
        return save, f"The save was damaged ({why}), so the shopkeeper starts afresh."
    return save, ""


def store(path: Path, save: Save) -> None:
    """Write ``save`` to ``path`` whole (making its folder if needed)."""
    jsonfile.write(path, save.to_dict())


def save_dir(environ: Mapping[str, str] | None = None, platform: str = sys.platform) -> Path:
    """Return the folder the save is kept in on this device.

    ``ARCANESUPPLIES_HOME`` wins (for trying the game out with a throwaway save);
    then the phone's app storage; then ``%APPDATA%/ArcaneSupplies`` on Windows, or
    ``$XDG_DATA_HOME/arcanesupplies`` (by default ``~/.local/share/arcanesupplies``)
    elsewhere (:func:`savekit.place.save_dir`).
    """
    return place.save_dir(
        "ARCANESUPPLIES_HOME", "ArcaneSupplies", "arcanesupplies", environ, platform
    )
