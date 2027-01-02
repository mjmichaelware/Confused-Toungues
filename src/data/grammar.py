"""Turn a grammar code into named fields and a plain phrase. The names follow the code list of the Open Scriptures project."""

GENDER = {"m": "masculine", "f": "feminine", "b": "masculine or feminine", "c": "either gender"}
NUMBER = {"s": "one", "p": "many", "d": "two"}
STATE = {"a": "standing alone", "c": "tied to the next word", "d": "with the built into it"}
PERSON = {"1": "first", "2": "second", "3": "third"}
FORM = {"p": "perfect", "q": "sequential perfect", "i": "imperfect", "w": "sequential imperfect", "h": "cohortative", "j": "jussive",
        "v": "imperative", "r": "participle", "s": "passive participle", "a": "infinitive absolute", "c": "infinitive construct"}
HEBREW_STEM = {"q": "qal", "N": "niphal", "p": "piel", "P": "pual", "h": "hiphil", "H": "hophal", "t": "hithpael", "o": "polel",
               "O": "polal", "r": "hithpolel", "m": "poel", "M": "poal", "k": "palel", "K": "pulal", "Q": "qal passive", "l": "pilpel",
               "L": "polpal", "f": "hithpalpel", "D": "nithpael", "j": "pealal", "i": "pilel", "u": "hothpaal", "c": "tiphil",
               "v": "hishtaphel", "w": "nithpalel", "y": "nithpoel", "z": "hithpoel"}
ARAMAIC_STEM = {"q": "peal", "Q": "peil", "u": "hithpeel", "p": "pael", "P": "ithpaal", "M": "hithpaal", "a": "aphel", "h": "haphel",
                "s": "saphel", "e": "shaphel", "H": "hophal", "i": "ithpeel", "t": "hishtaphel", "v": "ishtaphel", "w": "hithaphel",
                "o": "polel", "z": "ithpoel", "r": "hithpolel", "f": "hithpalpel", "b": "hephal", "c": "tiphel", "m": "poel",
                "l": "palpel", "L": "ithpalpel", "O": "ithpolel", "G": "ittaphal"}
KIND = {"A": "adjective", "C": "conjunction", "D": "adverb", "N": "noun", "P": "pronoun", "R": "preposition", "S": "suffix",
        "T": "particle", "V": "verb"}
TYPE = {"N": {"c": "common", "g": "people or place", "p": "name"},
        "A": {"a": "describing", "c": "counting number", "g": "people or place", "o": "ordering number"},
        "P": {"d": "pointing", "f": "indefinite", "i": "asking", "p": "personal", "r": "relative"},
        "R": {"d": "with the built in"},
        "S": {"d": "toward", "h": "lengthening he", "n": "lengthening nun", "p": "personal"},
        "T": {"a": "affirming", "d": "the", "e": "urging", "i": "asking", "j": "outcry", "m": "pointing", "n": "not",
              "o": "marks the object", "r": "relative"}}


def _shape(out, code, order):
    """Fill person, gender, number and state from the letters left over. x means the source does not say."""
    for field, names, letter in zip(*zip(*order), code):
        if letter != "x":
            if letter not in names:
                out["unknown"] = True
            out[field] = names.get(letter, letter)
    return out


WHO = (("person", PERSON), ("gender", GENDER), ("number", NUMBER))
WHAT = (("gender", GENDER), ("number", NUMBER), ("state", STATE))


def decode(tag, language="H"):
    """'Vqp3ms' -> {kind: verb, stem: qal, form: perfect, person: third, gender: masculine, number: one}"""
    out = {"kind": KIND.get(tag[:1], ""), "unknown": tag[:1] not in KIND}
    if tag[:1] == "V":
        stems = ARAMAIC_STEM if language == "A" else HEBREW_STEM
        out["stem"], out["form"] = stems.get(tag[1:2], ""), FORM.get(tag[2:3], "")
        out["unknown"] |= not out["stem"] or not out["form"]
        return _shape(out, tag[3:], WHAT if tag[2:3] in "rs" else WHO)
    if len(tag) > 1:
        out["type"] = TYPE.get(tag[0], {}).get(tag[1], "")
        out["unknown"] |= not out["type"] and tag[1] != "x"
    return _shape(out, tag[2:], WHO if tag[:1] in "PS" else WHAT)


def phrase(tag, language="H"):
    """A line a beginner can read: 'verb, qal perfect, third person, masculine, one'"""
    part = decode(tag, language)
    if part["unknown"]:
        return f"code {tag}, not known"
    first = f"{part['type']} {part['kind']}" if part.get("type") in ("common", "describing", "personal", "pointing", "relative", "asking") else part["kind"]
    if part["kind"] == "noun" and part.get("type") == "name":
        first = "name"
    bits = [first.replace("common noun", "noun").replace("describing adjective", "adjective")]
    if part.get("type") and bits[0] == part["kind"] and part["type"] not in ("common", "describing"):
        bits.append(part["type"])
    if part.get("stem"):
        bits.append(f"{part['stem']} {part['form']}")
    if part.get("person"):
        bits.append(f"{part['person']} person")
    bits += [part[key] for key in ("gender", "number", "state") if part.get(key)]
    return ", ".join(bits)
