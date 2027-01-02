"""python3 -m src.data : download the sources, build the book, prove the counts, write where it all came from.

Safe to run again. Finished downloads are kept, and the tables are replaced in one step or not at all.
"""

import json
import shutil
import sys
import time

from src.claim import store as claims
from src.data import accents, fetch, load_all, load_crosslist, load_greek, report
from src.data.load_hebrew import margins, verses, word_count
from src.data.load_lexicon import broken_roots, entries
from src.data.names import names
from src.data.store import Busy, OldTables, book_path, connect, writing
from src.data.uses import coverage, uses
from src.learn import contrast
from src.learn import store as lessons
from src.lex import page
from src.read import chapter, graded

ROOM = 700 * 1024 * 1024  # what the finished database and its log need at most


class NoRoom(Exception):
    """Not enough free space, found out before anything is written."""


def check_room(folder, need=ROOM):
    folder.mkdir(parents=True, exist_ok=True)
    free = shutil.disk_usage(folder).free
    if free < need:
        raise NoRoom(f"This needs {need // 2**20:,} MB free and there is {free // 2**20:,} MB. Free some space and run it again.")


def build(path=None, say=print, need=ROOM):
    """Fill the tables in one transaction. Returns the counts."""
    path = path or book_path()
    check_room(path.parent, need)
    try:
        db = connect(path)
    except OldTables:  # made by an older program; everything in it is made again below
        for old in path.parent.glob(path.name + "*"):
            old.unlink()
        db = connect(path)
    with writing(db):
        db.execute("PRAGMA defer_foreign_keys = ON")
        for table in load_all.TABLES:
            db.execute(f"DELETE FROM {table}")
        out = {}
        for name, step in (("verses", load_all.load_verses), ("gloss", load_all.load_hebrew_words), ("greek uses", load_all.load_greek_words),
                           ("hebrew uses", load_all.load_uses), ("words of the dictionary", load_all.load_lemmas), ("margin", load_all.load_margins),
                           ("King James and Latin", load_all.load_versions), ("public cross-references", load_all.load_listed),
                           ("claims", claims.build), ("word pages", page.build), ("places", load_all.load_places), ("pairs", contrast.build),
                           ("lessons", lessons.build), ("reading order", chapter.order), ("chapter pages", chapter.build), ("first hundred verses", graded.build)):
            start = time.time()
            out[name] = step(db)
            say(f"  {name}: {time.time() - start:.0f} s")
    db.execute("PRAGMA wal_checkpoint(TRUNCATE)")
    db.execute("PRAGMA optimize")
    db.close()
    return counts(out["gloss"])


def counts(gloss):
    """What was measured while loading, from the sources and not from the tables."""
    marks, cover = accents.count_marks(), coverage()
    return {
        "Hebrew verses": len(verses()), "Hebrew words": word_count(), "Margin readings": len(margins()),
        "Dictionary entries": len(entries()), "Roots that point nowhere": len(broken_roots()),
        "Names": len(names()), "Numbers in use": len(uses()),
        "Gloss pieces": gloss["pieces"], "Gloss pieces matched, percent": round(100 * gloss["matched"] / gloss["pieces"], 2),
        "Verses with an unmatched piece": len(gloss["unmatched"]),
        "Greek verses": len(load_greek.verses()), "Greek verses marked doubtful": len(load_greek.doubtful()),
        "Public cross-references": len(load_crosslist.links()), "Pairs in that list": len(load_crosslist.pairs()),
        "Share of words the 500 commonest cover, percent": cover["table"][500]["words"],
        "Prose verses with one main rest, percent": marks["percent"],
    }


def main():
    try:
        return run()
    except (NoRoom, Busy, fetch.HashMismatch, OSError) as err:
        print(f"Stopped. {err}", file=sys.stderr)
        return 1


def run():
    start = time.time()
    check_room(fetch.home(), ROOM + sum(row["bytes"] for row in fetch.PINS if not fetch.place(row).exists()))
    print("Getting the sources. About 250 MB once, then never again.")
    fetch.fetch_all()
    print("Building the book.")
    found = build()
    page = report.write(found)
    (fetch.home() / "counts.json").write_text(json.dumps(found, ensure_ascii=False, indent=1), encoding="utf-8")
    print("\n".join(f"{name}: {value:,}" if isinstance(value, int) else f"{name}: {value}" for name, value in found.items()))
    print(f"Done in {(time.time() - start) / 60:.1f} minutes. Database: {book_path()}. Sources: {page}")
    print("Next, find the links between verses. Run: python3 -m src.link")


if __name__ == "__main__":
    sys.exit(main())
