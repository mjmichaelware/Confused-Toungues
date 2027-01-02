"""Atom Q-06: people type anything. Nonsense is thrown at every reader of typed words, and none may break or hang.

python3 -m tests.refs_fuzz 100000 throws as many as you like at each of the quick ones.
"""

import concurrent.futures
import datetime
import os
import random
import sys
import tempfile
import time
import unittest
from pathlib import Path

from src.claim import find as claims
from src.claim import packet, plain
from src.data.store import connect, mine
from src.learn import speech_in
from src.lex import refs, search, sound
from src.serve import person, routes
from src.serve.device import share

SEEDS = ["Gen 1:1", "1 Cor 13:4-7", "psalm 23", "Song of Solomon 2:1; 3", "ii kings 2:23-24", "jn3:16", "Genesis 51:99", "מֶה־הָיָה", "בְּרֵאשִׁית", "λόγος", "ἐν ἀρχῇ", "H6763", "G0", "tohu", "“the LORD is my shepherd”",
         "https://x.example/?a=1&b=2", "%27 OR 1=1 --", "<script>", "\x00", "\u202e", "\ufeff", "9" * 40, "٣:١٦", "3：16", "👀", "e\u0301" * 9, "\u05b0" * 30, "-", ":", "1:1:1:1", "Gen.1.1-Rev.22.21", "\n\t", "a" * 300, "NULL", "1e999", "{}", "[[["]
KINDS = ["word", "claim", "lesson", "chapter", "verse", "find", "ask", "map", "bridge", "pairs", "visions", "river", "uses", "exhibit", "read", "train", "learn", "card", "about", "letters"]
MANY = 100_000
SLOWEST = 2  # seconds for one piece of nonsense


def nonsense(luck):
    """One thing somebody might type, paste or send"""
    way = luck.random()
    if way < .5:
        text = luck.choice(SEEDS)
        for _ in range(luck.randint(0, 4)):
            at, ch = luck.randint(0, len(text)), luck.choice([chr(luck.randint(1, 0x6FF)), luck.choice(" :.-,;0123456789"), luck.choice(SEEDS)[:12], ""])
            text = text[:at] + ch + text[at + luck.randint(0, 2):]
        return text
    if way < .8:
        return " ".join(luck.choice(SEEDS) for _ in range(luck.randint(1, 5)))
    return "".join(chr(luck.choice([luck.randint(1, 0x2FF), luck.randint(0x370, 0x6FF), luck.randint(0x1F00, 0x1FFF), luck.randint(0x2000, 0x2FFF), luck.randint(0x10000, 0x1F9FF)])) for _ in range(luck.randint(0, 40)))


def _page(db, text, luck):
    with_address = {luck.choice(KINDS): text, luck.choice(KINDS): luck.choice(SEEDS)}
    routes.answer(db, "/", with_address)


def _record(db, text, luck):
    routes.answer(db, f"/data/{luck.choice(KINDS)}/{text}.json", {})


def _change(db, text, luck, own):
    sent = {key: luck.choice([text, luck.randint(-5, 400), None, True, [text], "Gen.1.1"]) for key in ("verse", "text", "number", "key", "name", "day", "chapter", "part", "method", "said")}
    routes.own(db, own, "/mine/" + luck.choice(list(person.CHANGE)), {}, sent, datetime.date(2030, 1, 7))


# name: (share of the tries, what it does). The quick ones get nearly all of them.
READERS = {
    "a reference": (.45, lambda db, text, luck, own: refs.parse(text)),
    "references in a text": (.2, lambda db, text, luck, own: [refs.verses(db, place) for place, *_ in refs.find_all(text)[:5]]),
    "the sound of a word": (.15, lambda db, text, luck, own: (sound.say(text), sound.syllables(text), sound.say_greek(text))),
    "a shared message": (.15, lambda db, text, luck, own: share.words(text)),
    "what you said aloud": (.02, lambda db, text, luck, own: speech_in.verse(db, "Gen.1.1", text)),
    "the search box": (.006, lambda db, text, luck, own: (search.words(db, text), search.verses(db, text))),
    "the question box": (.006, lambda db, text, luck, own: (claims.find(db, text), plain.text(packet.for_text(db, text)))),
    "the address of a page": (.006, lambda db, text, luck, own: _page(db, text, luck)),
    "the address of a record": (.006, lambda db, text, luck, own: _record(db, text, luck)),
    "a change to your part": (.006, lambda db, text, luck, own: _change(db, text, luck, own)),
}
MAY = (routes.NotHere,)  # a plain no, said in words


def storm(seed, tries):
    """(how many were thrown, [(reader, text, what went wrong)])"""
    luck, bad, done = random.Random(seed), [], 0
    with tempfile.TemporaryDirectory() as folder:
        db, own = connect(readonly=True), mine(Path(folder) / "mine.db")
        for name, (portion, read) in READERS.items():
            for _ in range(max(1, round(tries * portion))):
                text, began = nonsense(luck), time.monotonic()
                done += 1
                try:
                    read(db, text, luck, own)
                except MAY:
                    pass
                except Exception as err:  # any other ending is a fault of ours, whatever was typed
                    bad.append((name, text, f"{type(err).__name__}: {err}"))
                if time.monotonic() - began > SLOWEST:
                    bad.append((name, text, "too slow"))
        db.close()
        own.close()
    return done, bad


def throw(tries=MANY, seed=None):
    seed = random.randrange(10 ** 6) if seed is None else seed
    jobs = max(2, os.cpu_count() or 2)
    with concurrent.futures.ProcessPoolExecutor(jobs) as pool:
        found = list(pool.map(storm, range(seed, seed + jobs), [tries // jobs + 1] * jobs))
    return seed, sum(n for n, _ in found), [row for _, bad in found for row in bad]


class Storm(unittest.TestCase):
    def test_Q06_no_crash_in_100_000_tries(self):
        seed, thrown, bad = throw()
        self.assertGreaterEqual(thrown, MANY)
        self.assertEqual(bad[:5], [], f"{len(bad)} of {thrown} broke; the same ones come again with seed {seed}")


if __name__ == "__main__":
    print(throw(int(sys.argv[1]) if len(sys.argv) > 1 else MANY, int(sys.argv[2]) if len(sys.argv) > 2 else None))
