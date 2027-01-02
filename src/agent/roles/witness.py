"""The Witness holds every sentence of a draft against the facts it names. It would rather drop a true sentence than pass a false one; what is left without words is still told by the facts themselves."""

import re

from src.claim import tone
from src.data.books import all_books
from src.data.clean import fold, greek_letters, letters

GLUE = set("""a an the this that these those them him me us and or but of in on at to for from by with as it its is are was were be been being has have had do does did i you he she they we his her their there here
which who whom whose where when what how than then so also other another same each both two one word words verse verses line text hebrew greek english aramaic bible testament old new king james web version
translation translations translates translated means meaning mean meant say says said reads read stands stand stood uses use used using occurs occur appears appear found comes written book books chapter time times
plain literally literal root""".split())
FLAT = set("not never no none nothing nowhere nobody only always every all without cannot can't doesn't isn't don't didn't wasn't aren't neither nor".split())
SHAPED = set("most more fewer less least first last best better greatest earliest oldest latest before after older younger".split())
ABSENT = re.compile(r"\b(?:verse|text|line|hebrew|greek|king james)(?: here)? (?:does not|doesn't|never) (?:say|says|name|names|mention|mentions|have|has|use|uses)(?: (?:an?|the|any|word))* (?P<what>[\w' -]+?)[.!]?$|"
                    r"^(?:an?|the|any)?\s*(?P<what2>[\w' -]+?) (?:is|are) not (?:in|named in|mentioned in) (?:the|this) (?:verse|text|line)[.!]?$", re.I)
MEANS = re.compile(r"\b(?:means?|meaning|meant|is the word for|is translated|is a word for)\b(?P<what>[^.;]*)", re.I)
PLACE = re.compile(r"\b((?:[1-3] )?(?:Song of Solomon|[A-Z][a-z]+)) (\d{1,3}):(\d{1,3})(?:-(\d{1,3}))?")
NUMBER = re.compile(r"\d[\d,]*(?:\.\d+)?")
SPELLED = {w: n for n, w in enumerate("zero one two three four five six seven eight nine ten eleven twelve".split())}
BOOKS = sorted((b.english for b in all_books()), key=len, reverse=True)
BOOK = re.compile(rf"\b(?:{'|'.join(map(re.escape, BOOKS))}|Psalm)\b")


def _stem(word):
    for end in ("ing", "ied", "ed", "es", "s", "d"):
        if word.endswith(end) and len(word) - len(end) >= 3:
            return word[:-len(end)].rstrip("e")
    return word.rstrip("e") if len(word) > 3 else word


def _words(text):
    return [w for w in re.findall(r"[a-z]+(?:'[a-z]+)?", text.lower().replace("’", "'"))]


def _tellings(text):
    """The words of a line that say something, in order, each in one shape."""
    return [_stem(w) for w in fold(text).split() if w not in GLUE and not w.isdecimal()]


def _names(w):
    """Every way a sentence may name this word."""
    return {fold(w["sound"]).replace(" ", "")} - {""}


def _in_row(asked, line):
    """True when these words stand in this order in the line."""
    left = iter(line)
    return all(w in left for w in asked)


class Facts:
    """The cited facts of one packet, ready to be asked."""

    def __init__(self, packet, ids):
        self.verses = [v for v in packet["verses"] if v["id"] in ids]
        self.words = [w for w in packet["words"] if w["id"] in ids]
        self.links = [x for x in packet["links"] if x["id"] in ids]
        self.named = {name: w for w in packet["words"] for name in _names(w)}  # a word of the packet that is named and not cited is caught too
        self.titles = {v["title"] for v in self.verses} | {t for x in self.links for t in x["titles"]}
        self.lines = [_tellings(line) for v in self.verses for line in (*v["versions"].values(), " ".join(g for *_, g in v["words"]))]
        self.sounds = {fold(sound).replace(" ", "") for v in self.verses for _, _, sound, *_ in v["words"]}
        self.partners = {fold(sound).replace(" ", ""): (w, percent) for w in self.words for _, sound, percent in w["partners"]}
        self.glosses = {s for w in self.words for s in _tellings(w["gloss"])}


def problem(packet, sentence):
    """Why this sentence may not be shown, or an empty text when every part of it stands in the facts it names."""
    text, ids = sentence["text"].replace("’", "'"), sentence["ids"]
    known = Facts(packet, ids)
    if len(known.verses) + len(known.words) + len(known.links) != len(ids):
        return "It names a fact that is not there."
    if said := tone.voice(text) + tone.sameness(text) + tone.college(text):
        return f"The book does not talk like that: {said[0]}."
    return _places(text, known) or _letters(text, known) or _missing(text, known, packet) or _numbers(text, known) or _meaning(text, known) or _rest(text, known)


def _places(text, known):
    for book, chapter, verse, _ in PLACE.findall(text):
        name = f"{'Psalms' if book == 'Psalm' else book} {chapter}:{verse}"
        if name not in known.titles:
            return f"{name} is not among its facts."
    return ""


def _letters(text, known):
    """Hebrew and Greek letters in the sentence have to stand in a cited word or verse."""
    have = {letters(w["word"]) for w in known.words} | {letters(t) for v in known.verses for t, *_ in v["words"]} | {greek_letters(w["word"]) for w in known.words} | {greek_letters(t) for v in known.verses for t, *_ in v["words"]}
    have |= {greek_letters(form) or letters(form) for w in known.words for form, *_ in w["partners"]}
    for run in re.findall(r"[֐-׿]+|[Ͱ-Ͽἀ-῿]+", text):
        if (letters(run) or greek_letters(run)) not in have:
            return f"{run} is not among its facts."
    return ""


def _missing(text, known, packet):
    """Words such as not and only are checked and never passed on trust. 'The verse does not say apple' is looked up."""
    hard = [w for w in _words(text) if w in FLAT]
    if not hard:
        return ""
    found = ABSENT.search(text)
    if found and known.verses and len(hard) == 1:
        what = _tellings(found["what"] or found["what2"])
        here = {w for line in known.lines for w in line} | known.sounds
        if what and not any(w in here for w in what):
            return ""
        return "The verse does say that." if what else "It does not say what is missing."
    if hard == ["all"] or hard == ["only"]:
        for w in known.words:
            if len(w["books"]) == 1 and w["books"][0][0] in text:
                return ""
    for v in known.verses:  # a verse's own 'not', quoted with the words around it
        for line in v["versions"].values():
            if all(any(part in fold(line) for part in _around(text, w)) for w in hard):
                return ""
    return f"Nothing in its facts proves the word {hard[0]}."


def _around(text, word):
    """The runs of four words that hold this one."""
    every = fold(text).split()
    return [" ".join(every[max(0, i - k):max(0, i - k) + 4]) for i, w in enumerate(every) if w == fold(word) for k in range(4) if len(every[max(0, i - k):max(0, i - k) + 4]) == 4]


def _numbers(text, known):
    """Each number has to be the one that belongs to the word, the book or the partner it stands beside."""
    line = re.sub(r"(\d[\d,]*) of (?:its|the|these) (\d[\d,]*) uses (?:are |were )?in ", r"\2 uses, \1 in ", PLACE.sub(" ", text))  # 10 of its 18 uses are in
    for w, n in SPELLED.items():
        if n > 1:
            line = re.sub(rf"\b{w}\b(?= (?:times|uses|books|percent))", str(n), line, flags=re.I)
    books = [(m.start(), m.end(), "Psalms" if m[0] == "Psalm" else m[0]) for m in BOOK.finditer(line)]
    spots = [(m.start(), m.end(), float(m[0].replace(",", ""))) for m in NUMBER.finditer(line)]
    line = line.lower()
    names = sorted((m.start(), name) for name in known.named for m in re.finditer(rf"\b{re.escape(name)}\b", line))
    for start, end, value in spots:
        before = [name for at, name in names if at < start]
        owner = known.named[before[-1]] if before else known.named[names[0][1]] if names else known.words[0] if len(known.words) == 1 else None
        if line[end:].lstrip().startswith(("%", "percent")):
            near = [known.partners[name] for name in known.partners if re.search(rf"\b{re.escape(name)}\b", line)]
            if not any(percent == value for _, percent in near) or len(near) > 1 and not _beside(line, start, value, known):
                return f"{value:g} percent is not in its facts."
            continue
        if not owner or owner not in known.words:
            return f"Nothing says whose number {value:g} is."
        after = next((name for at, _, name in books if at >= end and re.fullmatch(r"\s*(?:(?:of them|times|uses|are|is)\s+)*(?:in|from)\s+(?:the )?(?:book of )?", line[end:at])), None)
        ahead = next((name for at, stop, name in books if stop <= start and re.fullmatch(r"[\s(,:]*(?:has|with|have|holds)?\s*", line[stop:start])), None)
        if after or ahead:
            if not any(n == value for book, n in owner["books"] if book in (after, ahead)):
                return f"{value:g} is not its number in {after or ahead}."
        elif not re.match(r"\s*(?:uses?|times?)\b", line[end:]) and not re.search(r"(?:used|appears|occurs|found|comes|count is|counts?|stands)\s*(?:about )?$", line[:start]):
            return f"Nothing says what {value:g} counts."
        elif value != owner["count"]:
            return f"{value:g} is not the count of {owner['sound']}."
    for _, _, name in books:
        told = any(_stem(fold(name)) in row for row in known.lines)  # John and Jonah are people too
        if not told and not any(name == book for w in known.words for book, _ in w["books"]) and not any(t.startswith(name) for t in known.titles):
            return f"{name} is not among its facts."
    if re.search(r"\bmost(?:ly)?\b", line) and not any(books and w["books"] and books[0][2] == w["books"][0][0] for w in known.words):
        return "Nothing in its facts proves the word most."
    return ""


def _beside(line, start, value, known):
    """With several partners in one sentence, a percent belongs to the name right before it."""
    before = [(m.start(), percent) for name, (_, percent) in known.partners.items() for m in re.finditer(rf"\b{re.escape(name)}\b", line[:start])]
    return bool(before) and max(before)[1] == value


def _meaning(text, known):
    """'tsela means side': what stands after has to be in that word's own gloss or among its partners."""
    for found in MEANS.finditer(text):
        before = [name for name in _words(PLACE.sub(" ", text[:found.start()])) if name in known.named]
        here = [w for v in known.verses for w in v["words"] if fold(w[2]).replace(" ", "") in _words(text[:found.start()])]
        if not before and not here:
            return "It does not say which word it is about."
        allowed = {s for w in here for s in _tellings(w[4])} | (set(_tellings(known.named[before[-1]]["gloss"])) | _names(known.named[before[-1]]) if before else set())
        if before and known.named[before[-1]] not in known.words:
            return f"{before[-1]} is not among its facts."
        what = _tellings(BOOK.sub(" ", PLACE.sub(" ", re.split(r",| and (?:it|is|has|stands|appears)\b| with \d|\d", found["what"])[0])))
        if not what or any(w not in allowed for w in what):
            return "That is not the meaning its facts give."
    return ""


def _rest(text, known):
    """Every other telling word has to stand in the cited facts, and what retells a verse keeps the order of the verse."""
    if ABSENT.search(text):
        return ""
    line = BOOK.sub(" ", PLACE.sub(" ", MEANS.sub(" ", text)))
    own = known.sounds | set(known.partners) | {name for w in known.words for name in _names(w)}
    linked = {"share", "rare", "tie", "tied", "luck", "link", "linked"} if known.links else set()
    told = []
    for raw in fold(line).split():
        if raw in GLUE or raw.isdecimal() or raw in own or _stem(raw) in {_stem(x) for x in linked} or raw in FLAT or raw == "most" or raw == "percent" and known.partners or raw in SPELLED:
            continue
        if raw in SHAPED and not any(_stem(raw) in row for row in known.lines):
            return f"Nothing in its facts proves the word {raw}."
        told.append(_stem(raw))
    here = {w for row in known.lines for w in row}
    for w in told:
        if w not in here and w not in known.glosses:
            return f"The word {w} is not in its facts."
    retold = [w for w in told if w in here]
    if len(retold) > 1 and not any(_in_row(retold, row) for row in known.lines):
        return "It tells the verse in another order."
    return ""


def check(packet, draft):
    """(sentences that stand, [(sentence, why it does not)])"""
    good, bad = [], []
    for sentence in draft:
        why = problem(packet, sentence)
        bad.append((sentence["text"], why)) if why else good.append(sentence)
    return good, bad
