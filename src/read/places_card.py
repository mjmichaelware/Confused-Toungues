"""Where a place was, or where people think it was. Every spot comes with how sure the writers on it are, and a place nobody has found says so."""

import json
import math

CENTER = (35.2342, 31.7767)  # Jerusalem
SURE, LIKELY, SMALL = 90, 50, 10  # out of 100
WINDS = ("north", "northeast", "east", "southeast", "south", "southwest", "west", "northwest")
# A few fixed points to see the others by.
MARKS = (("Jerusalem", 35.2342, 31.7767), ("Hebron", 35.1, 31.5333), ("Joppa", 34.75, 32.05), ("Damascus", 36.3, 33.51), ("Tyre", 35.195, 33.27), ("Gaza", 34.45, 31.5),
         ("Sea of Galilee", 35.59, 32.82), ("Dead Sea", 35.48, 31.5), ("Nineveh", 43.15, 36.36), ("Babylon", 44.42, 32.54), ("Memphis", 31.25, 29.85), ("Rome", 12.49, 41.89),
         ("Athens", 23.72, 37.98), ("Ephesus", 27.34, 37.94), ("Antioch", 36.16, 36.2))


def _from_center(east, north):
    """'9 km south of Jerusalem'"""
    radians = [math.radians(x) for x in (*CENTER, east, north)]
    x, y = (radians[2] - radians[0]) * math.cos((radians[1] + radians[3]) / 2), radians[3] - radians[1]
    far = 6371 * math.hypot(x, y)
    return "at Jerusalem" if far < 2 else f"{far:,.0f} km {WINDS[round(math.degrees(math.atan2(x, y)) / 45) % 8]} of Jerusalem"


def _standing(sure, several):
    return "Nearly everyone agrees on this spot." if sure >= SURE else "Most writers think it was here, but not all." if sure >= LIKELY else "Nobody is sure. This is the leading guess" + (" of several." if several else ".")


def card(db, code):
    """Every place a word names, the one met most first, each with the verses it is meant in. An empty list when it names none."""
    found = {}
    for r in db.execute("SELECT p.*, a.verse FROM place_at a JOIN place p ON p.id = a.place JOIN verse v ON v.id = a.verse WHERE a.language = ? AND a.lemma = ? ORDER BY v.place", (code[0], int(code[1:]))):
        found.setdefault(r["id"], (r, []))[1].append(r["verse"])
    return [_one(row, verses) for row, verses in sorted(found.values(), key=lambda x: -len(x[1]))]


def _one(row, verses):
    spots = [{"says": says, "now": now, "east": east, "north": north, "sure": sure, "from": _from_center(east, north) if east is not None else ""} for says, now, east, north, sure in json.loads(row["spots"])]
    best = spots[0] if spots else None
    known = best is not None and best["east"] is not None
    return {"name": row["name"], "kind": row["kind"], "verses": verses, "known": known, "line": _standing(best["sure"], len(spots) > 1) if known else "Unknown. Nobody has found it.",
            "spots": [s for s in spots if s["sure"] >= SMALL or s is best][:4], "marks": near(best["east"], best["north"]) if known else []}


def near(east, north, many=4):
    """The fixed points to draw beside a spot: Jerusalem, and the nearest others."""
    others = sorted((m for m in MARKS[1:]), key=lambda m: math.hypot(m[1] - east, m[2] - north))
    return [MARKS[0], *others[:many - 1]]
