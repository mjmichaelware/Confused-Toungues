"""Turn a morphology code into named fields and a plain phrase.

Aramaic uses stem letters Hebrew does not. Any stem letter is kept,
so a real code does not fall through to 'unknown'.
"""

GENDER = {"m": "masculine", "f": "feminine", "b": "both", "c": "common", "x": "unspecified"}
NUMBER = {"s": "singular", "p": "plural", "d": "dual", "x": "unspecified"}
STATE = {"a": "absolute", "c": "construct", "d": "determined"}
PERSON = {"1": "first", "2": "second", "3": "third"}
NOUN_CLASS = {"c": "common", "g": "gentilic", "p": "proper", "x": "unspecified"}
ADJ_CLASS = {"a": "adjective", "c": "cardinal", "o": "ordinal"}
VERB_FORM = {
    "p": "perfect", "w": "wayyiqtol", "i": "imperfect", "r": "participle",
    "c": "imperative", "q": "sequential", "v": "infinitive", "s": "infinitive absolute",
    "j": "jussive", "a": "cohortative", "h": "infinitive absolute",
}
PARTICLE = {
    "d": "definite article", "o": "direct object", "n": "negative", "r": "relative",
    "i": "interrogative", "m": "particle", "a": "affirmation", "e": "exhortation",
    "j": "particle", "-": "particle",
}
PRONOUN = {"p": "personal", "d": "demonstrative", "f": "indefinite", "i": "interrogative", "r": "relative"}
SUFFIX = {"p": "pronominal", "d": "directional", "h": "paragogic", "n": "paragogic"}


def _named(kind, **fields):
    return {"kind": kind, **fields, "unknown": False}


def decode_part(code):
    if not code:
        return {"kind": "unknown", "unknown": True, "code": code}
    head, rest = code[0], code[1:]
    if head == "C" and code == "C":
        return _named("conjunction")
    if head == "D" and code == "D":
        return _named("adverb")
    if head == "R" and code in {"R", "Rd"}:
        return _named("preposition", definite=code == "Rd")
    if head == "T" and (code == "T" or (len(code) == 2 and rest in PARTICLE)):
        return _named("particle", role=PARTICLE.get(rest or "-", "particle"))
    if head == "N" and len(code) == 2 and rest in NOUN_CLASS:
        return _named("noun", noun_class=NOUN_CLASS[rest])
    if head == "N" and len(code) == 5 and code[1] in NOUN_CLASS and code[2] in GENDER and code[3] in NUMBER and code[4] in STATE:
        return _named("noun", noun_class=NOUN_CLASS[code[1]], gender=GENDER[code[2]], number=NUMBER[code[3]], state=STATE[code[4]])
    if head == "A" and len(code) == 5 and code[1] in ADJ_CLASS and code[2] in GENDER and code[3] in NUMBER and code[4] in STATE:
        return _named("adjective", adjective_class=ADJ_CLASS[code[1]], gender=GENDER[code[2]], number=NUMBER[code[3]], state=STATE[code[4]])
    if head == "P" and len(code) == 2 and rest in PRONOUN:
        return _named("pronoun", pronoun=PRONOUN[rest])
    if head == "P" and len(code) == 5 and code[1] in PRONOUN and (code[2] in PERSON or code[2] == "x") and code[3] in GENDER and code[4] in NUMBER:
        person = PERSON.get(code[2], "unspecified")
        return _named("pronoun", pronoun=PRONOUN[code[1]], person=person, gender=GENDER[code[3]], number=NUMBER[code[4]])
    if head == "S" and len(code) == 2 and rest in SUFFIX:
        return _named("suffix", suffix=SUFFIX[rest])
    if head == "S" and len(code) == 5 and code[1] in SUFFIX and code[2] in PERSON and code[3] in GENDER and code[4] in NUMBER:
        return _named("suffix", suffix=SUFFIX[code[1]], person=PERSON[code[2]], gender=GENDER[code[3]], number=NUMBER[code[4]])
    if head == "V" and len(code) == 3 and code[2] in VERB_FORM:
        return _named("verb", stem=code[1], form=VERB_FORM[code[2]])
    if head == "V" and len(code) == 6 and code[2] in VERB_FORM:
        # Participles carry gender, number, state. Finite verbs carry person, gender, number.
        if code[3] in GENDER and code[4] in NUMBER and code[5] in STATE:
            form = "passive participle" if code[2] == "s" else VERB_FORM[code[2]]
            return _named("verb", stem=code[1], form=form, gender=GENDER[code[3]], number=NUMBER[code[4]], state=STATE[code[5]])
        if code[3] in PERSON and code[4] in GENDER and code[5] in NUMBER:
            return _named("verb", stem=code[1], form=VERB_FORM[code[2]], person=PERSON[code[3]], gender=GENDER[code[4]], number=NUMBER[code[5]])
    return {"kind": "unknown", "unknown": True, "code": code}


def phrase(part):
    if part.get("unknown"):
        return "unknown"
    bits = [part["kind"]]
    for key in ("noun_class", "adjective_class", "pronoun", "suffix", "role", "form", "person", "gender", "number", "state"):
        if part.get(key):
            bits.append(part[key])
    if part.get("stem"):
        bits.append(f"stem {part['stem']}")
    if part.get("definite"):
        bits.append("definite")
    return " ".join(bits)


def decode_morph(morph):
    """One written word may hold several pieces. Each piece is decoded."""
    if not morph or morph[0] not in {"H", "A"}:
        return [{"kind": "unknown", "unknown": True, "code": morph or ""}]
    return [decode_part(code) for code in morph[1:].split("/") if code]
