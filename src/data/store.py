"""One connection. Write-ahead log, foreign keys on, rows by name."""

import sqlite3
from pathlib import Path

SCHEMA = Path(__file__).with_name("schema.sql")


class Busy(Exception):
    pass


def home_path():
    return Path.home() / "hebrew-book" / "book.db"


def connect(path=None):
    path = Path(path) if path is not None else home_path()
    path.parent.mkdir(parents=True, exist_ok=True)
    db = sqlite3.connect(path, timeout=0.2)
    db.row_factory = sqlite3.Row
    db.execute("PRAGMA foreign_keys = ON")
    db.execute("PRAGMA journal_mode = WAL")
    db.executescript(SCHEMA.read_text(encoding="utf-8"))
    return db


def write_lock(db):
    try:
        db.execute("BEGIN IMMEDIATE")
    except sqlite3.OperationalError as err:
        raise Busy("a second writer is refused") from err
