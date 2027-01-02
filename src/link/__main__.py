"""python3 -m src.link finds every link, measures each kind against luck, and draws the four maps. Run it after python3 -m src.data."""

import contextlib
import json
import shutil
import sys
import time

from src.data import number
from src.data.fetch import home
from src.data.store import Busy, connect, writing
from src.link import bridge, chance, cross, keep, marker, mirror, phrase, score, sense, sets, tension, tiles, versions

SMALL_RARE = 20  # the New Testament has a third of the verses, so its telling words stand in a third as many
TRIES, LUCKY = 3, 2  # shuffles for the smaller tables, and for the two slowest tests
CUTS = (30, 40, 50, 60, 80)


def _codes(words, letter):
    return [f"{letter}{w}" for w in words]


def _proof(side, a, b, rare):
    """The telling words two verses share, rarest first."""
    count = side.count
    return sorted((w for w in side.sets[a] & side.sets[b] if 2 <= count[w] <= rare), key=lambda w: (count[w], w))


class Work:
    """Everything one run needs, and everything it finds. The steps run in the order of STEPS."""

    def __init__(self, db, folder):
        self.db, self.folder, self.numbers = db, folder, {}
        self.every = sets.Verses([r[0] for r in db.execute("SELECT id FROM verse ORDER BY place")], [])
        self.hebrew, (self.old, self.new) = sets.hebrew(db), sets.greek(db)
        for side in (self.hebrew, self.old, self.new):
            side.count = side.counts()
        whole = {**dict(zip(self.old.refs, self.old.sets)), **dict(zip(self.new.refs, self.new.sets))}
        self.luck = {"original": [], "greek": []}  # map -> the shuffles of each kind of link that is drawn on it
        self.keeper = keep.Keeper(db, {"H": dict(zip(self.hebrew.refs, self.hebrew.sets)), "G": whole})

    def hebrew_links(self):
        """Inside the Hebrew Bible, by rare Hebrew words."""
        side = self.hebrew
        self.inside = [(total, side.refs[a], side.refs[b], _proof(side, a, b, sets.RARE)) for a, b, shared, total in score.pairs(side) if shared >= 2]
        for total, a, b, words in self.inside:
            self.keeper.add(a, b, "verse", "H", total, _codes(words, "H"))
        self.numbers["hebrew"] = chance.table(side)
        real, fake = self.numbers["hebrew"]["real"], self.numbers["hebrew"]["shuffled"]
        self.numbers["lines"] = {"verse H": {str(cut): {"real": real[4 + k], "shuffled": fake[4 + k][1], "runs": chance.RUNS} for k, cut in enumerate(chance.BITS) if cut >= 30}}
        self.luck["original"].append(chance.lists(side)[1])

    def greek_links(self):
        """From the Hebrew Bible to the New Testament, and inside the New Testament, by Greek words."""
        old, new = self.old, self.new
        self.across, telling = list(cross.pairs(old, new)), cross.worth(old, new)
        for i, j, _, total in self.across:
            if total >= cross.CUTS[0]:
                self.keeper.add(old.refs[i], new.refs[j], "verse", "G", total, _codes(sorted((w for w in old.sets[i] & new.sets[j] if w in telling), key=lambda w: (-telling[w][2], w)), "G"))
        for a, b, shared, total in score.pairs(new, SMALL_RARE):
            if shared >= 2:
                self.keeper.add(new.refs[a], new.refs[b], "verse", "G", total, _codes(_proof(new, a, b, SMALL_RARE), "G"))
        over, inside = cross.lists(old, new), chance.lists(new, SMALL_RARE)
        self.numbers["across"] = self.numbers["lines"]["verse across"] = chance.lines(over, cross.CUTS)
        self.numbers["lines"]["verse G"] = chance.lines(inside, CUTS[:4])
        self.luck["original"] += [over[1], inside[1]]
        self.luck["greek"] += [over[1], inside[1]]
        self.numbers["sources"] = cross.by_book(self.across, new)

    def phrase_links(self):
        """The same words in the same order, in each of the three texts."""
        text = phrase.texts(self.db)
        for name, first, second, letter in (("word H", text["H"], None, "H"), ("word across", text["old"], text["new"], "G"), ("word G", text["new"], None, "G")):
            found = phrase.phrases(first, second)
            for (a, b), (bits, run) in found.items():
                self.keeper.add(a, b, "word", letter, bits, _codes(run, letter))
            luck = [[bits for bits, _ in (phrase.phrases(phrase.shuffled(first, seed)) if second is None else phrase.phrases(first, phrase.shuffled(second, seed))).values()] for seed in range(LUCKY)]
            self.numbers["lines"][name] = chance.lines(([bits for bits, _ in found.values()], luck), (0,))
            self.luck["original"].append(luck)

    def passage_links(self):
        """Stretches between the scribes' marks that answer each other in two verses or more."""
        parts, side = keep.passages(self.db), self.hebrew
        found, luck = keep.join([x[:3] for x in self.inside], parts), []
        for (i, j), rows in found.items():
            share = len(rows) / min(len(parts[i]), len(parts[j]))
            kind = "twice told" if share >= .6 else "shared phrase" if share >= .35 else "echo"
            self.keeper.add(parts[i][0], parts[j][0], "passage", "H", sum(r[0] for r in rows), [f"{a}={b}" for _, a, b in rows], kind, min((self.keeper.ask(a, b) for _, a, b in rows), key=(1, 2, 0).index))
        for seed in range(TRIES):
            dealt = chance.deal(side, seed)
            luck.append([sum(r[0] for r in rows) for rows in keep.join([(total, side.refs[a], side.refs[b]) for a, b, shared, total in score.pairs(dealt) if shared >= 2], parts).values()])
        self.numbers["passages"] = {"count": len(parts)}
        self.numbers["lines"]["passage H"] = chance.lines(([sum(r[0] for r in rows) for rows in found.values()], luck), (0,))
        self.luck["original"].append(luck)

    def side_proofs(self):
        """Roots and near words: measured, and kept out of the score."""
        dealt = [chance.deal(self.hebrew, seed) for seed in range(LUCKY)]
        self.numbers["roots"] = phrase.root_scorer(phrase.roots(self.db, self.hebrew), sum(phrase.roots(self.db, d) for d in dealt) / LUCKY)
        main = sense.partners(self.db)
        self.numbers["near_words"] = {"words": len(main), "real": sense.count(self.hebrew, main), "shuffled": sum(sense.count(d, main) for d in dealt) / LUCKY}

    def mirrors(self):
        self.numbers |= mirror.table(mirror.runs_of(self.db))
        self.numbers["chapters"] = mirror.chapters(self.hebrew)

    def poles(self):
        """The twelve axes: which agree with the hand marks, every mark, and the pairs that hold opposite poles on shared ground."""
        found = marker.calibrate(self.db)
        self.numbers["axes"], self.marks = found, marker.marks(self.db)
        seen = tension.tensions(self.db, {name for name, row in found.items() if row["on"]})
        self.numbers["tensions"] = {"count": len(seen), "strongest": seen[:100]}

    def maps(self):
        """One square for each language. Every link in the table is on the first; the words behind a dot of the others are kept beside them."""
        place, ask, refs = self.every.place, self.keeper.ask, self.every.refs
        rows = [tiles.Dot(place[a], place[b], bits, tiles.TONGUES[language], tiles.PLANES.index(plane), known) for a, b, plane, language, bits, _, known, _ in self.keeper.rows.values()]
        self.numbers["maps"], self.drawn = {"original": self._map("original", rows, {})}, []
        start, old, new = len(self.old.refs), self.old, self.new
        telling = cross.worth(old, new)
        greek = [(a, b, t, _proof(old, a, b, sets.RARE)) for a, b, k, t in score.pairs(old) if k >= 2] \
            + [(i, start + j, t, sorted((w for w in old.sets[i] & new.sets[j] if w in telling), key=lambda w: (-telling[w][2], w))) for i, j, _, t in self.across if t >= cross.CUTS[0]] \
            + [(start + a, start + b, t, _proof(new, a, b, SMALL_RARE)) for a, b, k, t in score.pairs(new, SMALL_RARE) if k >= 2]
        found = chance.lists(old)
        self.luck["greek"].append(found[1])
        made = {"greek": ([(a, b, t, _codes(words, "G")) for a, b, t, words in greek], chance.lines(found, CUTS))}
        for name, plane in (("latin", "latin"), ("english", "kjv")):
            side, printed = versions.side(self.db, plane)
            side.count, found = side.counts(), chance.lists(side)
            self.luck[name] = [found[1]]
            made[name] = [(a, b, t, [[printed[refs[a]][w], printed[refs[b]][w]] for w in _proof(side, a, b, sets.RARE)]) for a, b, k, t in score.pairs(side) if k >= 2], chance.lines(found, CUTS)
        for name, (links, lines) in made.items():
            dots = [tiles.Dot(a, b, t, tiles.TONGUES.get(name, 1), tiles.PLANES.index("verse"), int(ask(refs[a], refs[b]))) for a, b, t, _ in links]
            self.numbers["maps"][name] = self._map(name, dots, lines) | {"sunk": tiles.sunk(rows, dots)}
            self.drawn += [(name, refs[a], refs[b], round(t, 2), json.dumps(words, ensure_ascii=False, separators=(",", ":")), dot.listed) for (a, b, t, words), dot in zip(links, dots)]

    def _map(self, name, dots, lines):
        """Write one square, and say what stands at each height of it with what luck makes there."""
        return {"levels": tiles.write(self.folder, name, dots, len(self.every.refs)), "lines": lines, "falls": chance.falls([dot.bits for dot in tiles.strongest(dots)], self.luck[name])}

    def bridges(self):
        """Last, since a bridge also looks in the table of links."""
        self.numbers["bridge"] = bridge.luck(bridge.Finder(self.db))

    def save(self):
        self.numbers["stored"] = self.keeper.write()
        self.db.execute("DELETE FROM drawn")
        self.db.executemany("INSERT INTO drawn VALUES (?,?,?,?,?,?)", self.drawn)
        self.db.execute("DELETE FROM held")
        self.db.executemany("INSERT OR IGNORE INTO held VALUES (?,?,?,?,?)", [(m.axis, m.verse, m.position, m.pole, m.named) for m in self.marks])


STEPS = (("Hebrew links", Work.hebrew_links), ("Greek links", Work.greek_links), ("phrases", Work.phrase_links), ("passages", Work.passage_links), ("roots and near words", Work.side_proofs),
         ("mirrors", Work.mirrors), ("opposites", Work.poles), ("maps", Work.maps), ("saving", Work.save), ("bridges", Work.bridges))


def build(path=None, say=print):
    """Do every step in a new folder and one transaction. What was there before stays until all of it is done."""
    folder, new, old = (home() / name for name in ("links", "links.new", "links.old"))
    for left in (new, old):
        shutil.rmtree(left, ignore_errors=True)
    new.mkdir(parents=True)
    with contextlib.closing(connect(path)) as db:
        if not db.execute("SELECT 1 FROM verse LIMIT 1").fetchone():
            raise SystemExit("The book is not built yet. Run: python3 -m src.data")
        with writing(db):
            work = Work(db, new)
            for name, step in STEPS:
                start = time.time()
                step(work)
                say(f"  {name}: {time.time() - start:.0f} s")
            (new / "numbers.json").write_text(json.dumps(work.numbers, ensure_ascii=False, indent=1), encoding="utf-8")
        number.write(db, new)
        if folder.exists():
            folder.rename(old)
        new.rename(folder)
        shutil.rmtree(old, ignore_errors=True)
        db.execute("PRAGMA wal_checkpoint(TRUNCATE)")
    return work.numbers


def main():
    start = time.time()
    try:
        found = build()
    except (Busy, OSError) as err:
        print(f"Stopped. {err}", file=sys.stderr)
        return 1
    for name, table in found["lines"].items():
        first = next(iter(table.values()))
        print(f"{name}: {first['real']:,} links. {chance.odds(first['real'], first['shuffled'], first['runs'])}")
    print(f"Done in {(time.time() - start) / 60:.1f} minutes. {sum(found['stored'].values()):,} links kept. Numbers: {home() / 'links' / 'numbers.json'}. Data: {number.read(home() / 'links')}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
