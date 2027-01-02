"""One way to open the database: write-ahead log, foreign keys on, rows by name, one writer."""

import contextlib
import os
import sqlite3
import time
from pathlib import Path

from src.data.fetch import home

SCHEMA, NUMBER = Path(__file__).with_name("schema.sql"), 9
MINE, MINE_NUMBER = Path(__file__).with_name("mine.sql"), 3
STEPS = {1: ("ALTER TABLE met ADD COLUMN gap INTEGER NOT NULL DEFAULT 0",), 2: ("DROP TABLE IF EXISTS event",)}  # what turns each older version of the person's own file into the next one; nothing had written to event


WAIT = "Another program is already writing to the book. Wait for it to finish."


class Busy(Exception):
    """Another program is writing."""


class OldTables(Exception):
    """The file was made by an older version of these tables."""


def book_path():
    return home() / "book.db"


def mine(path=None):
    """What belongs to the person, in a file of its own. Building the book again never touches it, and a newer program brings it along."""
    path = Path(path or os.environ.get("HEBREW_BOOK_MINE") or home() / "mine.db")
    if path.exists():
        _bring_along(path)
    return connect(path, tables=MINE, number=MINE_NUMBER, wait=3)  # two pages of one person may write close together


def _bring_along(path):
    """Change an older file of the person's step by step, all or nothing. It is never thrown away and made again."""
    with contextlib.closing(sqlite3.connect(path, timeout=.2, isolation_level=None)) as db:
        known = db.execute("SELECT count(*) FROM sqlite_master WHERE name = 'schema_meta'").fetchone()[0]
        found = db.execute("SELECT number FROM schema_meta").fetchone()[0] if known else MINE_NUMBER
        if found < MINE_NUMBER:
            with writing(db):
                for number in range(found, MINE_NUMBER):
                    for step in STEPS[number]:
                        db.execute(step)
                db.execute("UPDATE schema_meta SET number = ?", (MINE_NUMBER,))


def _write_ahead(db, wait):
    """Turn the write-ahead log on. SQLite does not wait its turn for this one step, so it is waited for here."""
    until = time.monotonic() + wait
    while True:
        try:
            return db.execute("PRAGMA journal_mode = WAL")
        except sqlite3.OperationalError as err:
            if time.monotonic() > until:
                raise Busy(WAIT) from err
            time.sleep(.01)


def connect(path=None, readonly=False, tables=SCHEMA, number=NUMBER, wait=.2):
    path = Path(path or book_path())
    if readonly:
        if not path.exists():
            raise SystemExit("The book is not built yet. Run: python3 -m src.data")
        db = sqlite3.connect(f"{path.resolve().as_uri()}?mode=ro", uri=True, timeout=5, check_same_thread=False)
        db.row_factory = sqlite3.Row
        if db.execute("SELECT number FROM schema_meta").fetchone()[0] != number:
            db.close()
            raise SystemExit("The book was built by an older version of this program. Run: python3 -m src.data")
        return db
    path.parent.mkdir(parents=True, exist_ok=True)
    db = sqlite3.connect(path, timeout=wait, isolation_level=None, check_same_thread=False)
    db.row_factory = sqlite3.Row
    db.execute("PRAGMA foreign_keys = ON")
    _write_ahead(db, wait)
    if db.execute("SELECT count(*) FROM sqlite_master WHERE name = 'schema_meta'").fetchone()[0]:
        found = db.execute("SELECT number FROM schema_meta").fetchone()[0]
        if found != number:
            db.close()
            raise OldTables(f"{path} has tables of version {found}; this program needs {number}")
    try:
        db.executescript(f"BEGIN IMMEDIATE;\n{tables.read_text(encoding='utf-8')}\nCOMMIT;")  # all at once, so that nobody who opens the file at the same moment finds half of it
    except sqlite3.OperationalError as err:
        if db.in_transaction:
            db.execute("ROLLBACK")
        if "locked" not in str(err):
            raise
        raise Busy(WAIT) from err
    return db


@contextlib.contextmanager
def writing(db):
    """All of a change or none of it. A second writer is refused at once, in words."""
    try:
        db.execute("BEGIN IMMEDIATE")
    except sqlite3.OperationalError as err:
        raise Busy(WAIT) from err
    try:
        yield db
    except BaseException:
        db.execute("ROLLBACK")
        raise
    db.execute("COMMIT")


def by_section(rows):
    """Rows of (section, number, name) as [[section, [[number, name]]]], for a page that lists them all."""
    out = {}
    for section, *rest in rows:
        out.setdefault(section, []).append(rest)
    return [[section, held] for section, held in out.items()]


def setting(mine, name, default=""):
    """One choice of the person's, or the default when they never chose."""
    row = mine.execute("SELECT value FROM setting WHERE name = ?", (name,)).fetchone()
    return row["value"] if row else default


def choose(mine, name, value):
    with writing(mine):
        mine.execute("INSERT INTO setting VALUES (?1, ?2) ON CONFLICT (name) DO UPDATE SET value = ?2", (name, value))
