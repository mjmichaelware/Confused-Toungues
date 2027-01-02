"""The first hundred verses: real ones, each adding as little as possible to what you have met."""

import collections
import json

from src.lex.words import Words

MANY, START, MOST_PER_BOOK = 100, 120, 9  # the commonest 120 words are met in the lessons
SHORTEST, LONGEST, RAREST, NEW = 4, 11, 800, 4
CENSUS = {3967, 505, 6242, 6240, 7970, 705, 2572, 8346, 7657, 8084, 8673}  # hundred, thousand, twenty and the like


def _pool(words):
    """(verse, its numbers, its length, its text) for every verse short and common enough, with one name at most and no Aramaic."""
    texts, mixed = collections.defaultdict(list), set()
    for r in words.db.execute("SELECT verse, text, grammar FROM word WHERE substr(grammar, 1, 1) IN ('H', 'A') ORDER BY verse, position"):
        texts[r["verse"]].append(r["text"])
        if r["grammar"][0] == "A":
            mixed.add(r["verse"])
    for verse, every in words.numbers.items():
        numbers = [n for n in every if n in words.rank]
        if SHORTEST <= words.length[verse] <= LONGEST and numbers and verse not in mixed and len(every) - len(numbers) <= 1 and not CENSUS & set(numbers) and all(words.rank[n] <= RAREST for n in numbers):
            yield verse, set(numbers), words.length[verse], " ".join(texts[verse])


def choose(words, many=MANY):
    """[(verse, its new words, commonest first)]: fewest new words, then the commonest of them, then the shortest verse, one from a chapter."""
    met, out, per, chapters, seen = set(words.order[:START]), [], collections.Counter(), set(), set()
    pool, rank = list(_pool(words)), words.rank
    while len(out) < many:
        best = None
        for verse, numbers, size, text in pool:
            chapter = verse.rsplit(".", 1)[0]
            new = numbers - met
            if per[verse.split(".")[0]] >= MOST_PER_BOOK or chapter in chapters or text in seen or len(new) > NEW or (not new and len(out) > 8):
                continue
            key = (len(new) or 1.5, sum(rank[n] for n in new) / max(1, len(new)) // 40, size, verse)
            if best is None or key < best[0]:
                best = (key, new, text)
        if not best:
            break
        (*_, verse), new, text = best
        met |= new
        per[verse.split(".")[0]] += 1
        chapters.add(verse.rsplit(".", 1)[0])
        seen.add(text)
        out.append((verse, sorted(new, key=rank.get)))
    return out


def build(db):
    words = Words(db)
    rows = [(place, verse, json.dumps([words.tag(n) for n in new], ensure_ascii=False)) for place, (verse, new) in enumerate(choose(words), 1)]
    db.executemany("INSERT INTO graded VALUES (?, ?, ?)", rows)
    return len(rows)


def verses(db):
    """[(verse, [its new words])] in order."""
    return [(r["verse"], json.loads(r["new"])) for r in db.execute("SELECT verse, new FROM graded ORDER BY place")]
