"""What the magic shop says about what just happened (no toolkit)."""

from __future__ import annotations

from arcanesupplies.week.day import Note
from arcanesupplies.week.wares import Ware


def said(note: Note | None, ware: Ware | None, coin: int) -> str:
    """Return the words for ``note`` about ``ware`` and ``coin`` ("" for none)."""
    if note is None:
        return ""
    name = ware.label.lower() if ware is not None else "that"
    words = {
        Note.SOLD: f"Sold the {name} for {coin}c",
        Note.HAGGLED: f"They'll pay {coin}c",
        Note.HUFF: "Too much! They left without buying",
        Note.WRONG: f"Not that: they want {name}",
        Note.NOT_STOCKED: f"No {name} out: turn them away, or rush a crate",
        Note.NO_ONE: "No one's asking for anything",
        Note.TURNED_AWAY: "Turned away",
        Note.WALKED: "A customer gave up and walked out",
        Note.MOVED_ON: "The guard moves on",
        Note.ORDERED: f"Ordered a crate of {name} for {coin}c",
        Note.ON_WAY: f"A crate of {name} is on its way",
        Note.FULL: f"There's no room for more {name}",
        Note.BROKE: f"That costs {coin}c",
        Note.CANT: "Nothing to order for that shelf",
        Note.CAUGHT: f"The guard found contraband! Taken, and fined {coin}c",
        Note.CLEAN: "The guard looked around and found nothing",
    }
    return words[note]
