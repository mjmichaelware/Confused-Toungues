"""Two bits for each axis of a verse: absent, pole A, pole B, or both. Words set them, and each mark keeps the word that set it."""

import collections
import re

from src.data.grammar import decode
from src.link.axes.index import axes, hand

NOT = (3808, 408, 1077, 1115, 369)  # the words for not and there is not
Mark = collections.namedtuple("Mark", "axis verse position pole named")  # named is the word's own pole; pole is what the verse says once not is read
ENOUGH = 90  # percent of agreement an axis needs


def _passes(rule, gloss, tag, before):
    english = set(re.findall("[a-z]+", gloss.lower()))
    return ((not rule.get("only") or not english.isdisjoint(rule["only"])) and english.isdisjoint(rule.get("never", ()))
            and (not rule.get("stems") or decode(tag).get("stem") in rule["stems"]) and not (rule.get("not_after") and before.startswith(rule["not_after"])))


def marks(db, verse=None, every=None):
    """Every mark in the Hebrew Bible, or in one verse. Not in front of a verb turns its pole around; in front of a noun it does not."""
    rules = collections.defaultdict(list)
    for name, axis in (every or axes()).items():
        for pole, side in enumerate(axis["poles"]):
            for word in side["words"]:
                rules[word["word"]].append((name, pole, word))
    asked, where = list(rules), " AND u.verse = ?" if verse else ""
    rows = db.execute("SELECT u.verse, u.position, u.lemma, u.tag, w.gloss, b.lemma AS lemma_before, (SELECT tag FROM use c WHERE c.language = 'H' AND c.verse = u.verse "
                      "AND c.position = u.position - 1 ORDER BY part DESC LIMIT 1) AS before FROM use u JOIN word w ON w.verse = u.verse AND w.position = u.position "
                      f"LEFT JOIN word b ON b.verse = u.verse AND b.position = u.position - 1 WHERE u.language = 'H' AND u.lemma IN ({','.join('?' * len(asked))}){where}",
                      (*asked, *([verse] if verse else [])))
    out = []
    for r in rows:
        for name, pole, rule in rules[r["lemma"]]:
            if _passes(rule, r["gloss"], r["tag"], r["before"] or ""):
                turned = r["tag"][:1] == "V" and r["lemma_before"] in NOT
                out.append(Mark(name, r["verse"], r["position"], pole ^ turned, pole))
    return sorted(out, key=lambda m: (m.verse, m.axis, m.position))


def bits(found):
    """{verse: {axis: 1, 2 or 3}}: 1 for pole A, 2 for pole B, 3 for both. An axis that is not there is absent."""
    out = collections.defaultdict(dict)
    for m in found:
        out[m.verse][m.axis] = out[m.verse].get(m.axis, 0) | 1 << m.pole
    return dict(out)


def calibrate(db, every=None, by_hand=None):
    """{axis: verses where either saw it, verses where both say the same, percent, on}. Verses where neither sees an axis are left out: agreeing on nothing proves nothing."""
    every, by_hand = every or axes(), by_hand or hand()
    said = {"A": 1, "B": 2, "AB": 3}
    out = {name: {"touched": 0, "same": 0, "differ": []} for name in every}
    for verse, seen in by_hand["verses"].items():
        found = bits(marks(db, verse, every)).get(verse, {})
        for name, row in out.items():
            mine, theirs = said.get(seen.get(name), 0), found.get(name, 0)
            if mine or theirs:
                row["touched"] += 1
                row["same"] += mine == theirs
                if mine != theirs:
                    row["differ"].append([verse, mine, theirs])
    for row in out.values():
        row["percent"] = round(100 * row["same"] / row["touched"]) if row["touched"] else 0
        row["on"] = row["percent"] >= ENOUGH
    return out
