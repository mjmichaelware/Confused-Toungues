"""The number of the data: one mark made from every row of the book and every sheet of the maps. Two phones that show the same number hold the same book."""

import hashlib
import json
from pathlib import Path

NAME = "data.txt"  # beside the links, which are made last


def tables(db):
    """Every table that holds something of its own, and its columns in the order that makes a row the only one of its kind. The search index is made from the others."""
    for (name,) in db.execute("SELECT name FROM sqlite_master WHERE type = 'table' AND name NOT LIKE 'sqlite_%' AND name NOT LIKE 'search%' ORDER BY name").fetchall():
        about = db.execute(f"PRAGMA table_info({name})").fetchall()
        yield name, [c[1] for c in about], [c[1] for c in sorted(about, key=lambda c: c[5]) if c[5]]


def plain(held):
    """Anything as text. A measured number is cut to six places, since the last digits of a logarithm differ from one phone to another."""
    if isinstance(held, float):
        return repr(round(held, 6))
    if isinstance(held, dict):
        return "{" + ",".join(f"{name!r}:{plain(inside)}" for name, inside in held.items()) + "}"
    if isinstance(held, (list, tuple)):
        return "[" + ",".join(map(plain, held)) + "]"
    return repr(held)


def count(db, folder):
    """Twelve letters and numbers for the whole of it"""
    whole = hashlib.sha256()
    for name, columns, key in tables(db):
        whole.update(name.encode())
        for row in db.execute(f"SELECT {', '.join(columns)} FROM {name} ORDER BY {', '.join(key)}"):
            whole.update(plain(tuple(row)).encode())
    for at in sorted(p for p in Path(folder).iterdir() if p.name != NAME):
        whole.update(at.name.encode() + (plain(json.loads(at.read_text(encoding="utf-8"))).encode() if at.suffix == ".json" else at.read_bytes()))
    return whole.hexdigest()[:12]


def write(db, folder):
    found = count(db, folder)
    (Path(folder) / NAME).write_text(found + "\n", encoding="utf-8")
    return found


def read(folder):
    """The number that was written when the data was made, or nothing"""
    try:
        return (Path(folder) / NAME).read_text(encoding="utf-8").strip()
    except FileNotFoundError:
        return ""
