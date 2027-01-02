"""Turn a Greek form code into a plain phrase. The codes are Robinson's: V-AAI-3S is a verb, aorist, active, a statement, he or she."""

import re

KIND = {"N": "noun", "A": "adjective", "T": "the", "P": "personal pronoun", "R": "relative pronoun", "C": "pronoun, each other", "D": "pointing pronoun", "K": "pronoun, as many as", "I": "asking pronoun",
        "X": "pronoun, someone or something", "Q": "asking pronoun, how many", "F": "pronoun, oneself", "S": "pronoun, my or your", "V": "verb", "ADV": "adverb", "CONJ": "joining word", "COND": "if", "PRT": "particle",
        "PREP": "preposition", "INJ": "outcry", "ARAM": "Aramaic word in Greek letters", "HEB": "Hebrew word in Greek letters"}
CASE = {"N": "doing it", "G": "of", "D": "to or by", "A": "done to", "V": "called to"}
NUMBER, GENDER = {"S": "one", "P": "many"}, {"M": "masculine", "F": "feminine", "N": "neither gender"}
TENSE = {"P": "present", "I": "imperfect", "F": "future", "A": "aorist", "R": "perfect", "L": "pluperfect"}
VOICE = {"A": "active", "M": "middle", "P": "passive", "E": "middle or passive", "D": "middle in form", "O": "passive in form", "N": "middle or passive in form"}
MOOD = {"I": "statement", "S": "may or might", "O": "wish", "M": "command", "N": "the act, to do", "P": "participle", "R": "participle"}
LAST = {"N": "says no", "C": "more", "S": "most", "K": "run together with and", "PRI": "name that never changes", "NUI": "number that never changes", "LI": "letter", "OI": "foreign word"}
CODE = re.compile(r"V-2?([PIFARLX])([AMPEDONX])([ISOMNPR])(?:-([123])([SP])|-([NGDAV])([SP])([MFN]))?(?:-ATT)?")


def phrase(code):
    """'V-2AAI-3S' -> 'verb, aorist, active, statement, third person, one'. A code outside the list is given back as it is."""
    verb = CODE.fullmatch(code)
    if verb:
        tense, voice, mood, person, number, case, many, gender = verb.groups()
        bits = ["verb", TENSE.get(tense), VOICE.get(voice), MOOD[mood], person and {"1": "first", "2": "second", "3": "third"}[person] + " person", NUMBER.get(number), CASE.get(case), NUMBER.get(many), GENDER.get(gender)]
        return ", ".join(x for x in bits if x)
    kind, *rest = code.split("-")
    if kind not in KIND or kind == "V":
        return code
    bits = [KIND[kind]]
    for part in rest:
        shape = re.fullmatch(r"([123])?([SP])?([NGDAV])([SP])([MFN])?", part)
        if shape:
            person, _, case, number, gender = shape.groups()
            bits += [person and {"1": "first", "2": "second", "3": "third"}[person] + " person", CASE[case], NUMBER[number], GENDER.get(gender)]
        elif part in LAST or (part == "I" and kind in ("ADV", "PRT")):
            bits.append(LAST.get(part, "asks"))
    return ", ".join(x for x in bits if x)
