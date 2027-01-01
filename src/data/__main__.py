"""Build the database from the pinned files. Two runs write the same tables.

Free space is checked before any file is parsed. A short disk refuses the run.
"""

import json
import os
import shutil
import sys
from pathlib import Path

from src.data.clean import letters
from src.data.load_gloss import join, rows as gloss_rows
from src.data.load_greek import read as read_greek
from src.data.load_greek import verses as greek_verses
from src.data.load_hebrew import margins, verses, word_count
from src.data.load_lexicon import entries
from src.data.names import names as name_list
from src.data.store import connect
from src.data.uses import content_ranks, use_rows
from src.data.versemap import differences, english_of

NEED = 64 * 1024 * 1024
PINS = json.loads(Path(__file__).with_name("pins.json").read_text(encoding="utf-8"))


class NoRoom(Exception):
    pass


def _pin(path):
    return next(row for row in PINS if row["path"] == path)


def sources(greek_root, morph_root):
    def pointed(root, path):
        row = _pin(path)
        return Path(root) / row["path"], row["sha256"]

    greek, greek_hash = pointed(greek_root, "SBLGNT/tsv/macula-greek-SBLGNT.tsv")
    tei = [pointed(greek_root, path) for path in ("SBLGNT/tei/04-john.xml", "SBLGNT/tei/02-mark.xml")]
    versemap, versemap_hash = pointed(morph_root, "wlc/VerseMap.xml")
    return {
        "greek": greek,
        "greek_hash": greek_hash,
        "tei": tei,
        "versemap": versemap,
        "versemap_hash": versemap_hash,
    }


def build(data, db_path, source, need=NEED):
    parent = Path(db_path).parent
    parent.mkdir(parents=True, exist_ok=True)
    free = shutil.disk_usage(parent).free
    if free < need:
        raise NoRoom(free)

    hebrew = verses(data)
    gloss = gloss_rows(data)
    joined = join(hebrew, gloss)
    greek = greek_verses(read_greek(source["greek"], source["greek_hash"], source["tei"]))
    mapping = differences(source["versemap"], source["versemap_hash"])
    lexicon = entries(data)
    name_numbers = set(name_list(hebrew))
    uses = use_rows(hebrew)
    ranks = {row["lemma"]: row["rank"] for row in content_ranks(hebrew, name_numbers)}
    counted = {}
    for row in uses:
        counted[row["lemma"]] = counted.get(row["lemma"], 0) + 1

    db = connect(db_path)
    db.execute("BEGIN IMMEDIATE")
    db.execute("DELETE FROM use")
    db.execute("DELETE FROM word")
    db.execute("DELETE FROM verse")
    db.execute("DELETE FROM lemma")
    _write(db, hebrew, greek, mapping, lexicon, name_numbers, uses, ranks, counted)
    db.commit()

    report = {
        "verses": len(hebrew),
        "words": word_count(hebrew),
        "margins": len(margins(data)),
        "greek_verses": len(greek),
        "gloss_rows": len(gloss),
        "gloss_matched": joined["matched"],
        "gloss_pieces": joined["pieces"],
        "unmatched_verses": len(joined["verses"]),
        "lemmas": len(lexicon),
        "uses": len(uses),
        "names": len(name_numbers),
        "links": db.execute("select count(*) c from link").fetchone()["c"],
        "verse_rows": db.execute("select count(*) c from verse").fetchone()["c"],
        "word_rows": db.execute("select count(*) c from word").fetchone()["c"],
        "lemma_rows": db.execute("select count(*) c from lemma").fetchone()["c"],
        "use_rows": db.execute("select count(*) c from use").fetchone()["c"],
    }
    db.close()
    lines = [f"{key} {report[key]}" for key in report]
    Path(db_path).with_suffix(".counts.txt").write_text("\n".join(lines) + "\n", encoding="utf-8")
    return report


def _write(db, hebrew, greek, mapping, lexicon, name_numbers, uses, ranks, counted):
    verse_rows = []
    word_rows = []
    for ref, words in hebrew:
        book, chapter, number = ref.split(".")
        verse_rows.append((ref, book, int(chapter), int(number), "hebrew", english_of(ref, mapping)))
        for position, word in enumerate(words, start=1):
            word_rows.append((
                ref, position, word["text"], letters(word["text"]),
                None, word["lemma"] or None, word["morph"] or None, None, None,
            ))
    for verse in greek:
        book, chapter, number = verse["id"].split(".")
        verse_rows.append((verse["id"], book, int(chapter), int(number), "greek", None))
        for position, word in enumerate(verse["words"], start=1):
            word_rows.append((
                verse["id"], position, word["text"] + word["after"], word["text"],
                None, word["lemma"] or None, word["morph"] or None, word["gloss"] or None, None,
            ))
    db.executemany(
        "INSERT INTO verse (id, book, chapter, number, plane, english_id) VALUES (?,?,?,?,?,?)",
        verse_rows,
    )
    db.executemany(
        "INSERT INTO word (verse, position, text, bare, sound, lemma, grammar, gloss, greek_lemma) VALUES (?,?,?,?,?,?,?,?,?)",
        word_rows,
    )
    db.executemany(
        "INSERT INTO lemma (number, language, form, sound, gloss, count, rank, name) VALUES (?,?,?,?,?,?,?,?)",
        [(
            row["number"], "hebrew", row["word"], row["sound"],
            row["senses"][0] if row["senses"] else "",
            counted.get(row["number"], 0),
            ranks.get(row["number"]),
            1 if row["number"] in name_numbers else 0,
        ) for row in lexicon],
    )
    db.executemany(
        "INSERT INTO use (lemma, verse, position) VALUES (?,?,?)",
        [(row["lemma"], row["verse"], row["position"]) for row in uses],
    )


def main(argv):
    data = argv[1] if len(argv) > 1 else os.environ.get("CT_DATA", "/tmp/ct-data")
    db_path = argv[2] if len(argv) > 2 else str(Path.home() / "hebrew-book" / "book.db")
    greek = argv[3] if len(argv) > 3 else "/tmp/srcget/macula-greek"
    morph = argv[4] if len(argv) > 4 else "/tmp/srcget/morphhb"
    report = build(data, db_path, sources(greek, morph))
    for key, value in report.items():
        print(f"{key} {value}")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
