"""One way to open the database: write-ahead log, foreign keys on, rows by name, one writer."""

import contextlib
import sqlite3
from pathlib import Path

from src.data.fetch import home

SCHEMA, NUMBER = Path(__file__).with_name("schema.sql"), 4
MINE, MINE_NUMBER = Path(__file__).with_name("mine.sql"), 1


WAIT = "Another program is already writing to the book. Wait for it to finish."


class Busy(Exception):
    """Another program is writing."""


class OldTables(Exception):
    """The file was made by an older version of these tables."""


def book_path():
    return home() / "book.db"


def mine(path=None):
    """What belongs to the person, in a file of its own. Building the book again never touches it."""
    return connect(path or home() / "mine.db", tables=MINE, number=MINE_NUMBER)


def connect(path=None, readonly=False, tables=SCHEMA, number=NUMBER):
    path = Path(path or book_path())
    if readonly:
        if not path.exists():
            raise SystemExit("The book is not built yet. Run: python3 -m src.data")
        db = sqlite3.connect(f"{path.resolve().as_uri()}?mode=ro", uri=True, timeout=5, check_same_thread=False)
        db.row_factory = sqlite3.Row
        return db
    path.parent.mkdir(parents=True, exist_ok=True)
    db = sqlite3.connect(path, timeout=.2, isolation_level=None)
    db.row_factory = sqlite3.Row
    db.execute("PRAGMA foreign_keys = ON")
    db.execute("PRAGMA journal_mode = WAL")
    if db.execute("SELECT count(*) FROM sqlite_master WHERE name = 'schema_meta'").fetchone()[0]:
        found = db.execute("SELECT number FROM schema_meta").fetchone()[0]
        if found != number:
            db.close()
            raise OldTables(f"{path} has tables of version {found}; this program needs {number}")
    try:
        db.executescript(tables.read_text(encoding="utf-8"))
    except sqlite3.OperationalError as err:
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
