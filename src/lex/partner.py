"""What stood opposite a word in translation: the Greek behind it, the Hebrew behind a Greek word, and the English it was split into."""

import collections
import re

from src.data.clean import greek_letters
from src.data.load_greek import SMALL

C = collections.Counter
SMALL_GREEK = {int(n) for n in SMALL}
SMALL_OK = {259, 1931, 589, 3605, 6213, 120}  # one, he, I, all, do, man: here a small Greek word is the true partner
SMALL_ENGLISH = set("""the a an of to and his my your their her our its he she i they you it we will has had have having was were is are be been being
shall may let in with from not by for on at as do does did would should could must might who whom which that this these those them him me us one ones thing
things yourself himself themselves myself itself herself yourselves ourselves am said""".split())


def plain(gloss, keep=False):
    """'he had blessed' -> 'blessed'. Empty when only small words remain. keep leaves capitals, for names."""
    line = re.sub(r"\[.*?\]|\(.*?\)|[^A-Za-z\- ]", " ", gloss if keep else gloss.lower())
    return " ".join(w for w in line.split() if w.lower() not in SMALL_ENGLISH)


def _real(n, number):
    return number not in SMALL_GREEK or n in SMALL_OK


class Partners:
    def __init__(self, words):
        self.words = words
        self.behind, self.shown = collections.defaultdict(C), collections.defaultdict(C)
        for n, number, greek in words.db.execute("SELECT lemma, greek_lemma, greek FROM piece p JOIN verse v ON v.id = p.verse "
                                                 "WHERE lemma > 0 AND greek_lemma IS NOT NULL ORDER BY place, part"):
            self.behind[number][n] += 1
            self.shown[number][greek] += 1

    def form(self, number):
        row = self.words.greek.get(number)
        return row["form"] if row else self.shown[number].most_common(1)[0][0]

    def greek(self, n, top=3, least=2):
        """{partners: [{number, form, times, percent}], other: {percent, forms}, none, places}: the Greek that stands where this word stood.

        `other` are Greek words outside the numbered list. `none` counts places with no Greek at all: a gap is not a zero.
        """
        rows = self.words.pieces[n]
        numbered = C(p.greek_lemma for p in rows if p.greek_lemma and _real(n, p.greek_lemma))
        loose = C(p.greek.lower() for p in rows if not p.greek_lemma and greek_letters(p.greek))
        total = numbered.total() + loose.total()
        return {"partners": [{"number": g, "form": self.form(g), "times": k, "percent": round(100 * k / total)} for g, k in numbered.most_common(top) if k >= least],
                "other": {"percent": round(100 * loose.total() / total) if total else 0, "forms": [f for f, _ in loose.most_common() if f.isalpha()][:2]},
                "none": sum(not greek_letters(p.greek) for p in rows), "places": len(rows)}

    def hebrew(self, number, top=6, least=2):
        """The Hebrew words one Greek word stands for. More than one, and the Greek has merged them."""
        found = self.behind[number]
        return [{"number": n, "times": k, "percent": round(100 * k / found.total())} for n, k in found.most_common(top) if k >= least and n in self.words.lemma]

    def english(self, n, top=5):
        """[(gloss, times, percent)] with small words taken out, so that 'he blessed' and 'blessed' are one. Empty for words that are all small words."""
        found = C(e for p in self.words.pieces[n] if (e := plain(p.gloss)))
        return [(e, k, round(100 * k / found.total())) for e, k in found.most_common(top)]
