"""A copy of your part of the book, and the way back from it. A copy that was never opened is only a hope, so each one is opened and counted."""

import contextlib
import datetime
import sqlite3
from pathlib import Path

from src.data.store import MINE, OldTables, mine

KEPT, FOLDER = 7, "copies"  # how many nightly copies, and where
ONLY = "This file is not a copy of your part of the book."


class NotACopy(ValueError):
    """The file cannot be taken back."""


def counts(db):
    """{table: rows}"""
    names = [r[0] for r in db.execute("SELECT name FROM sqlite_master WHERE type = 'table' AND name NOT LIKE 'sqlite_%' ORDER BY name")]
    return {name: db.execute(f'SELECT count(*) FROM "{name}"').fetchone()[0] for name in names}


def copy(own, to):
    """One whole copy under its own name only when it opens and holds as many rows. Returns the counts."""
    to.parent.mkdir(parents=True, exist_ok=True)
    part = to.with_name(to.name + ".part")
    part.unlink(missing_ok=True)
    with contextlib.closing(sqlite3.connect(part)) as new:
        own.backup(new)
        new.execute("PRAGMA journal_mode = DELETE")  # one file, with nothing beside it
    found = look(part)
    if found != counts(own):
        part.unlink()
        raise NotACopy("The copy came out with other counts. Nothing was kept.")
    part.replace(to)
    return found


def _ours():
    """{(kind, name): text} of everything that belongs in the file."""
    with contextlib.closing(sqlite3.connect(":memory:")) as db:
        db.executescript(MINE.read_text(encoding="utf-8"))
        return {(r[0], r[1]): r[2] for r in db.execute("SELECT type, name, sql FROM sqlite_master")}


def look(path):
    """The counts of a copy. Refuses a file that is broken, that is something else, or that has more in it than the book put there."""
    try:
        with contextlib.closing(sqlite3.connect(f"{path.resolve().as_uri()}?mode=ro", uri=True)) as db:
            if db.execute("PRAGMA integrity_check").fetchone()[0] != "ok":
                raise NotACopy("This copy is damaged.")
            ours, held = _ours(), {(r[0], r[1]): r[2] for r in db.execute("SELECT type, name, sql FROM sqlite_master")}
            if ("table", "met") not in held or any(k not in ours or k[0] in ("trigger", "view") and held[k] != ours[k] for k in held):
                raise NotACopy(ONLY)
            return counts(db)
    except sqlite3.DatabaseError as err:
        raise NotACopy(ONLY) from err


def nightly(own, folder, day):
    """The copy for one night. The oldest is dropped only after the new one was opened and counted."""
    found = copy(own, folder / FOLDER / f"{day}.db")
    for old in every(folder)[KEPT:]:
        old.unlink()
    return found


def every(folder):
    """The nightly copies, newest first."""
    return sorted((folder / FOLDER).glob("????-??-??.db"), reverse=True)


def restore(own, sent, folder):
    """Take a copy back. What stands now is kept beside it first. Returns (counts, name of the file with what stood before)."""
    given = folder / FOLDER / "sent.db"
    given.parent.mkdir(parents=True, exist_ok=True)
    given.write_bytes(sent)
    try:
        look(given)
        before = folder / FOLDER / f"before {datetime.datetime.now():%Y-%m-%d %H.%M.%S}.db"
        copy(own, before)
        try:
            with contextlib.closing(mine(given)) as back:  # brings an older copy along to the tables of today
                back.backup(own)
                found = counts(back)
        except OldTables as err:
            raise NotACopy("This copy was made by a newer version of the book. Bring the book up to date first.") from err
        if counts(own) != found:
            raise NotACopy("The copy did not come over whole. What stood before is in " + before.name)
        return found, before.name
    finally:
        for name in ("sent.db", "sent.db-wal", "sent.db-shm"):
            Path(given.with_name(name)).unlink(missing_ok=True)
