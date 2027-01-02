"""Find the claim behind what a person said. People never say it the way the entry does."""

import collections
import math

from src.data.clean import fold
from src.lex import refs

COMMON = set("""a about all also am an and any anything are as at be because been being but by can come could did do does doing exactly for from get go going got had has have he her here him his
how i if in into is it its just like made make many may me mean means meaning more most must my never no not of off on only or our out over really said say saying says she should
so some somebody someone something than that the their them then there these they thing things this those to too true up us use used very was we well were what when where which who whom
why will with without would yes you your bible verse verses scripture text book passage christians christian people tell told call called actually literally basically
ok okay um uh hey yo dude honestly whats wheres hows whos thats theres heres isnt arent dont doesnt didnt wasnt werent cant couldnt wont wouldnt shouldnt havent hasnt ive youre theyre shes hes im
ill youll theyll gonna wanna gotta""".split())
SAME = {"devil": "satan", "lucifer": "lucifer", "kids": "child", "kid": "child", "children": "child", "childs": "child", "son": "son", "wives": "wife", "women": "woman", "men": "man",
        "gay": "homosexual", "gays": "homosexual", "homosexuality": "homosexual", "lesbian": "homosexual", "christ": "jesus", "yeshua": "jesus", "messianic": "messiah",
        "serpent": "snake", "serpents": "snake", "slave": "slavery", "slaves": "slavery", "burned": "burn", "burning": "burn", "spirits": "spirit", "ghosts": "ghost",
        "begotten": "begotten", "killed": "kill", "killing": "kill", "murder": "kill", "murdered": "kill", "slew": "kill", "die": "death", "died": "death", "dies": "death", "dead": "death", "dying": "death",
        "everlasting": "eternal", "eternity": "eternal", "forever": "eternal", "endless": "eternal", "aliens": "ufo", "alien": "ufo", "spaceship": "ufo", "saucer": "ufo",
        "cash": "money", "wealth": "rich", "wealthy": "rich", "riches": "rich", "giants": "giant", "angels": "angel", "angelic": "angel", "demons": "demon", "sins": "sin", "sinful": "sin", "sinned": "sin",
        "teaches": "teach", "pastor": "teach", "pastors": "teach", "preach": "teach", "preacher": "teach", "preachers": "teach", "church": "church", "churches": "church",
        "marry": "marriage", "married": "marriage", "dad": "father", "mom": "mother", "parents": "parent", "holiness": "holy", "believe": "faith", "believing": "faith", "belief": "faith"}


def tokens(text):
    """The telling words of a line, each in one shape. Falls back to every word when only common ones were typed."""
    said = fold(text.replace("’", "'").replace("'s ", " ")).split()
    return [s for w in said if w not in COMMON and (s := _shape(w)) not in COMMON] or [_shape(w) for w in said]


def _shape(word):
    if word in SAME:
        return SAME[word]
    for end, keep in (("ies", "y"), ("sses", "ss"), ("ing", ""), ("ed", ""), ("s", "")):
        if word.endswith(end) and len(word) - len(end) >= 4 - (end == "s") and not word.endswith("ss"):
            word = word[:-len(end)] + keep
            break
    word = SAME.get(word, word)
    return word[:-1] if word.endswith("e") and len(word) > 4 else word


def _lines(db):
    """number -> [token set of the claim line, and of each other wording]"""
    out = collections.defaultdict(list)
    for r in db.execute("SELECT number, claim AS text FROM claim UNION ALL SELECT claim, text FROM wording"):
        out[r["number"]].append(frozenset(tokens(r["text"])))
    return out


def find(db, text, top=3):
    """[{number, claim, score}], best first. A claim needs two telling words in common, or one that hardly any other claim has, or its own verse."""
    asked, lines = set(tokens(text)), _lines(db)
    held = collections.Counter(w for sets in lines.values() for w in set().union(*sets))
    worth = {w: math.log2(1 + len(lines) / held[w]) for w in held}
    places = {v for parsed, _, _ in refs.find_all(text) if parsed["verse"] for v in refs.verses(db, parsed)}
    at = collections.defaultdict(int)
    if places:
        marks = ",".join("?" * len(places))
        for r in db.execute(f"SELECT claim, min(place) AS place FROM claim_verse WHERE verse IN ({marks}) GROUP BY claim", sorted(places)):
            at[r["claim"]] = 9 if r["place"] == 0 else 5
    rare = math.log2(1 + len(lines))  # a word no claim has tells against a match on the words that are left
    full, score = sum(worth.get(w, rare) for w in asked) or 1, {}
    for number, sets in lines.items():
        best = 0
        for have in sets:
            both = asked & have
            if len(both) == 1 and have is sets[0] and held[next(iter(both))] <= 2 and len(asked) < 4:  # a word as rare as selah is enough by itself
                best = max(best, sum(worth[w] for w in both) / 2)
            if len(both) >= 2 or both and (len(asked) == 1 or len(have) <= 2 and held[next(iter(both))] <= 3 and worth[next(iter(both))] > .55 * full):
                got = sum(worth[w] for w in both)
                best = max(best, got * (got / full + got / (sum(worth[w] for w in have) or 1)) / 2)
        whole = asked & frozenset().union(*sets)
        spread = sum(worth[w] for w in whole) if len(whole) >= 2 else 0
        if best or at[number] or spread:
            score[number] = best + .35 * spread * spread / full + at[number]
    ranked = sorted(score, key=lambda n: (-score[n], n))[:top]
    names = dict(db.execute(f"SELECT number, claim FROM claim WHERE number IN ({','.join('?' * len(ranked))})", ranked).fetchall())
    return [{"number": n, "claim": names[n], "score": round(score[n], 1)} for n in ranked if score[n] >= 2]
