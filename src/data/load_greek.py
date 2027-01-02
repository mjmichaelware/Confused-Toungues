"""The tagged Greek New Testament. Passages printed in double brackets are marked as doubtful."""

import collections
import csv
import functools
import itertools
import re

from src.data.books import from_macula
from src.data.clean import greek_letters
from src.data.fetch import opened

GreekWord = collections.namedtuple("GreekWord", "verse text after lemma number gloss morph kind normal")
SMALL = set("3588 2532 1161 1722 1519 1537 846 3739 1909 575 4314 2596 3756 3361 1063 3754 1487 1510 3326 1223 5259 4012 5613 2443 302 "
            "1473 4771 3956 1438 3778".split())
NUMERALS = set("1417 5140 5064 4002 1803 2033 3638 1767 1176 1427 1501 5144 5062 4004 1835 1440 3589 1540 1250 5145 5071 4001 1812 5507 "
               "5505 3461 4413 1208 5154 5067 3991 1623 1442 3590 1766 1182 1520 1733 1180 1178 3783 1367 5153 4000".split())
ENDINGS = set("α ας αν αι ων αις η ης ην ος ου ω ον οι οις ους ε ι ες εσι σι υς υν".split())


@functools.cache
def proper():
    """Dictionary words whose gloss the source nearly always writes with a capital: names, and God. Others are capital only where a sentence begins."""
    seen, capital = collections.Counter(), collections.Counter()
    with opened("SBLGNT/tsv/macula-greek-SBLGNT.tsv") as handle:
        for row in csv.DictReader(handle, delimiter="\t", quoting=csv.QUOTE_NONE):
            last = (row["english"] or row["gloss"] or "").split(" ")[-1]
            seen[row["lemma"]] += 1
            capital[row["lemma"]] += last[:1].isupper() and last != "I"
    return {w for w in seen if capital[w] > .6 * seen[w] and (seen[w] > 3 or w[:1].isupper())}


def _case(gloss, lemma):
    gloss = re.sub(r"^\*\s*|^[-?]$", "", gloss.strip())  # a star or a bare stroke stands where English has no word for it
    *before, last = gloss.split(" ")
    if lemma not in proper():
        last = last.capitalize() if lemma[:1].isupper() else last.lower()
    return re.sub(r"\bi\b", "I", " ".join([w.lower() for w in before] + [last]))


@functools.cache
def words():
    with opened("SBLGNT/tsv/macula-greek-SBLGNT.tsv") as handle:
        out = []
        for row in csv.DictReader(handle, delimiter="\t", quoting=csv.QUOTE_NONE):
            digits = re.match(r"\d+", row["strong"] or "")
            out.append(GreekWord(from_macula(row["ref"])[0], row["text"], row["after"] or "", row["lemma"], int(digits.group()) if digits else 0,
                                 _case(row["english"] or row["gloss"] or "", row["lemma"]), row["morph"] or "", row["class"] or "", row["normalized"] or ""))
        return out


@functools.cache
def verses():
    """[(verse id, [GreekWord])] in order."""
    return [(ref, list(group)) for ref, group in itertools.groupby(words(), key=lambda w: w.verse)]


@functools.cache
def doubtful():
    """Verse -> how many of its words stand between double brackets in the edition itself. In Mark 16:8 only the last part does."""
    found = collections.Counter()
    for path in ("SBLGNT/tei/02-mark.xml", "SBLGNT/tei/04-john.xml"):
        with opened(path) as handle:
            for span in re.findall("⟦(.*?)⟧", handle.read(), re.S):
                found.update(from_macula(ref)[0] for ref in re.findall(r'<w ref="([^"]+)"', span))
    return found


@functools.cache
def one_number():
    """Old number -> the one number kept for its dictionary word. Strong's list gives say, you and I several each."""
    lemmas = collections.defaultdict(collections.Counter)
    for w in words():
        if w.number:
            lemmas[str(w.number)][w.lemma] += 1
    groups = collections.defaultdict(list)
    for number, c in lemmas.items():
        groups[c.most_common(1)[0][0]].append((number in SMALL, number in NUMERALS, c.total(), number))
    return {number: max(group)[3] for group in groups.values() for *_, number in group}


@functools.cache
def stems():
    """Stem of every New Testament noun and adjective -> the numbers it can belong to."""
    out = collections.defaultdict(set)
    for w in words():
        form = greek_letters(w.normal)
        if w.number and w.kind in ("noun", "adj"):
            for k in range(1, 4):
                if form[-k:] in ENDINGS:
                    out[form[:-k]].add(str(w.number))
    return out
