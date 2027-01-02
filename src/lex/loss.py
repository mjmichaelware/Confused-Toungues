"""How much a translation loses, in bits: what it merges, and what it scatters."""

import collections
import math

from src.data.load_greek import SMALL
from src.lex.partner import plain

C = collections.Counter
LEAST = 15  # below this many uses, small counts make the loss look smaller than it is


def entropy(counter):
    total = counter.total()
    return -sum(v / total * math.log2(v / total) for v in counter.values() if v)


def side(pairs):
    """pairs of (Hebrew word, what stands for it). lost: the bits still missing about the Hebrew when you know the translation."""
    hebrew, other, both = C(a for a, _ in pairs), C(b for _, b in pairs), C(pairs)
    h, t, j = entropy(hebrew), entropy(other), entropy(both)
    held = collections.defaultdict(C)
    for a, b in pairs:
        held[b][a] += 1
    return {"words": len(pairs), "hebrew_lemmas": len(hebrew), "target_words": len(other), "hebrew_bits": round(h, 2), "kept_bits": round(h + t - j, 2),
            "lost_bits": round(j - t, 2), "lost_percent": round(100 * (j - t) / h, 1),
            "best_guess_percent": round(100 * sum(c.most_common(1)[0][1] for c in held.values()) / len(pairs), 1),
            "targets_serving_2_or_more_hebrew": sum(sum(v >= 3 for v in c.values()) >= 2 for c in held.values())}


def whole(db):
    """The two headline measures, over nouns, verbs and adjectives that are not names."""
    small = {int(n) for n in SMALL}
    rows = db.execute("SELECT p.lemma, p.greek_lemma, p.gloss FROM piece p JOIN verse v ON v.id = p.verse WHERE p.kind IN ('noun', 'verb', 'adjective') "
                      "AND p.lemma IS NOT NULL AND substr(p.tag, 1, 2) != 'Np' ORDER BY v.place, p.part").fetchall()
    return {"greek": side([(a, g) for a, g, _ in rows if g and g not in small]), "english": side([(a, e) for a, _, gloss in rows if (e := plain(gloss))]),
            "content_words": len(rows)}


def scatter(partners, n):
    """How widely one Hebrew word is spread in English: {renderings, bits}, or None when it is used too little to say.

    0 bits is always the same word. Different tenses of one English verb are counted as one.
    """
    found = C()
    for gloss, times, _ in partners.english(n, 10 ** 6):
        found[_stem(gloss)] += times
    if found.total() < LEAST:
        return None
    return {"renderings": len(found), "bits": round(entropy(found), 2)}


ODD = {"said": "say", "went": "go", "gave": "give", "given": "give", "came": "come", "made": "make", "took": "take", "taken": "take", "saw": "see", "seen": "see",
       "knew": "know", "known": "know", "spoke": "speak", "spoken": "speak", "sent": "send", "built": "build", "kept": "keep", "left": "leave", "men": "man",
       "gone": "go", "ate": "eat", "eaten": "eat", "brought": "bring", "found": "find", "stood": "stand", "sat": "sit", "fell": "fall", "children": "child"}


def _stem(gloss):
    out = []
    for word in gloss.split():
        word = ODD.get(word, word)
        for end in ("ies", "ied", "ing", "ed", "es", "s"):
            if word.endswith(end) and len(word) - len(end) >= 3 and not word.endswith("ss"):
                word = word[:-len(end)] + ("y" if end in ("ies", "ied") else "")
                break
        out.append(word.rstrip("e"))
    return " ".join(out)
