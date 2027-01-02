"""The forms of a word that the text really has. Nothing is made by rule, so nothing is shown that is not there."""

import collections

from src.data.clean import letters, reading
from src.data.grammar import ARAMAIC_STEM, FORM, HEBREW_STEM, KIND, decode
from src.lex.sound import say

C = collections.Counter


def _stem(use):
    return (ARAMAIC_STEM if use.tongue == "A" else HEBREW_STEM).get(use.tag[1:2], use.tag[1:2])


def stems(uses):
    """A verb's uses by stem, commonest first. Rare stems keep their odd names."""
    return C(_stem(u) for u in uses if u.tag[:1] == "V" and len(u.tag) > 1).most_common()


def shapes(uses):
    return C(FORM.get(u.tag[2], u.tag[2]) for u in uses if u.tag[:1] == "V" and len(u.tag) > 2).most_common()


def kinds(uses):
    """The one or two parts of speech that carry at least a tenth of the uses."""
    return [KIND.get(k, k) for k, c in C(u.tag[:1] for u in uses).most_common(2) if c * 10 >= len(uses)]


def table(uses, ends):
    """[{stem, form, who, text, sound, times, more}] for a verb; the same with no stem for other words.

    ends holds the (verse, position, part) of pieces with another piece after them. Endings such as him and his hide the
    plain form, so a form without one is shown whenever the text has it.
    """
    groups = collections.defaultdict(lambda: (C(), C(), {}))
    for use in uses:
        part = decode(use.tag, use.tongue)
        stem, form = (part.get("stem", ""), part.get("form", "")) if part["kind"] == "verb" else ("", part["kind"])
        who = ", ".join(part[k] for k in ("person", "gender", "number", "state") if part.get(k))
        if not letters(use.text):
            continue
        plain, hidden, first = groups[stem, form, who]
        text = reading(use.text)
        (hidden if (use.verse, use.position, use.part) in ends else plain)[text] += 1
        first.setdefault(text, say(use.text, part["kind"] == "verb" and form == "perfect"))
    out = []
    for (stem, form, who), (plain, hidden, sound) in groups.items():
        text = (plain or hidden).most_common(1)[0][0]
        out.append({"stem": stem, "form": form, "who": who, "text": text, "sound": sound[text], "times": plain.total() + hidden.total(), "joined": not plain})
    size = C()
    for row in out:
        size[row["stem"]] += row["times"]
    return sorted(out, key=lambda r: (-size[r["stem"]], r["stem"], -r["times"], r["form"], r["who"]))
