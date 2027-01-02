"""Pointed Hebrew to plain English letters, by rule, in the classroom (modern Israeli) way, and the syllables of a word."""

import functools
import re
import unicodedata

LETTER = dict(zip("אבגדהוזחטיךכלםמןנסעףפץצקרשת", ["", "v", "g", "d", "h", "v", "z", "ch", "t", "y", "kh", "kh", "l", "m", "m", "n", "n", "s", "",
                                                     "f", "f", "ts", "ts", "q", "r", "sh", "t"]))
HARD = {"ב": "b", "כ": "k", "ך": "k", "פ": "p", "ף": "p"}
VOWEL = {"\u05B1": "e", "\u05B2": "a", "\u05B3": "o", "\u05B4": "i", "\u05B5": "e", "\u05B6": "e", "\u05B7": "a", "\u05B8": "a",
         "\u05B9": "o", "\u05BA": "o", "\u05BB": "u", "\u05C7": "o"}
QUICK = set("\u05B0\u05B1\u05B2\u05B3")
SHEWA, DAGESH, SIN, QAMATS, PATACH, METEG = "\u05B0", "\u05BC", "\u05C2", "\u05B8", "\u05B7", "\u05BD"
CHANT = re.compile("[\u0591-\u05AE]")
ONCE = {"sh", "ts", "ch", "kh", ""}
FIXED = {"יהוה": "YHWH", "ירושלם": "yerushalayim"}
GREEK = dict(zip("αβγδεζηθικλμνξοπρσςτυφχψω", "a b g d e z e th i k l m n x o p r s s t u ph ch ps o".split()))


def marked(word):
    """[[letter, its marks]]"""
    out = []
    for ch in unicodedata.normalize("NFD", word):
        if "א" <= ch <= "ת":
            out.append([ch, ""])
        elif out and unicodedata.combining(ch):
            out[-1][1] += ch
    return out


def own_vowel(marks):
    return next((m for m in marks if m in VOWEL), None)


@functools.lru_cache(maxsize=100000)
def say(word, past=False):
    """'בְּרֵאשִׁ֖ית' -> 'bereshit'. Keep the chant marks in the input: they help tell a from o.
    past is for a simple past verb, where the T-shaped vowel before a silent shewa is always a."""
    pairs = marked(word)
    bare = "".join(ch for ch, _ in pairs)
    for letters, sound in FIXED.items():
        if bare.endswith(letters):
            return (_say(pairs[:-len(letters)]) + "-" if len(bare) > len(letters) else "") + sound
    return _say(pairs, past)


def say_word(text, morph):
    """A whole written word with its joined pieces together, told by its grammar code which verbs are simple past."""
    return say(text.replace("/", ""), any(tag[:1] == "V" and tag[2:3] == "p" for tag in morph[1:].split("/")))


def _is_vowel_vav(pairs, i, prev_vowel):
    """'u' or 'o' when a vav is only a vowel sign, else ''."""
    ch, marks = pairs[i]
    if ch != "ו":
        return ""
    if not i:
        return "u" if DAGESH in marks and not own_vowel(marks) else ""
    if prev_vowel or SHEWA in pairs[i - 1][1]:
        return ""
    if DAGESH in marks and not own_vowel(marks) and SHEWA not in marks:
        return "u"
    return "o" if own_vowel(marks) in ("\u05B9", "\u05BA") and DAGESH not in marks else ""


def _before_its_twin(ch, marks, after):
    """A shewa between two of the same letter is always heard: halelu, hineni."""
    return bool(after) and SHEWA in marks and after[0] == ch and DAGESH not in after[1]


def _say(pairs, past=False):
    out, prev_vowel, prev_shewa = [], False, False
    for i, (ch, marks) in enumerate(pairs):
        last, vowel = i == len(pairs) - 1, own_vowel(marks)
        after = pairs[i + 1] if not last else None
        sign = _is_vowel_vav(pairs, i, prev_vowel)
        if sign:
            out.append(sign)
            prev_vowel, prev_shewa = True, False
            continue
        if ch == "י" and not vowel and SHEWA not in marks and prev_vowel and DAGESH not in marks:
            if out[-1][-1:] in "ie" and out[-1]:
                continue  # silent yod that only marks the long vowel
            if after and after[0] == "ו" and not own_vowel(after[1]) and DAGESH not in after[1]:
                continue  # the ending -av
        sound = "s" if ch == "ש" and SIN in marks else LETTER[ch]
        if ch == "ה" and last and not vowel and DAGESH not in marks:
            sound = "h" if out and out[-1][-1:] in "aeo" else ""
        hard = DAGESH in marks
        sound = HARD.get(ch, sound) if hard else sound
        if hard and prev_vowel and sound not in ONCE and ch != "ה" and not (last and not vowel):  # nothing follows at, so its t is heard once
            sound += sound
        if last and vowel == PATACH and ch in "חעה" and i:
            out.append("a" + sound)
            break
        spoken = VOWEL.get(vowel, "")
        if (not past and vowel == QAMATS and after and SHEWA in after[1] and DAGESH not in after[1] and METEG not in marks
                and not CHANT.search(marks) and i + 1 < len(pairs) - 1):
            spoken = "o"
        if SHEWA in marks and not last:
            vocal = not i or prev_shewa or (hard and prev_vowel) or _before_its_twin(ch, marks, after)
            spoken = "e" if vocal else ""
            prev_vowel, prev_shewa = False, not vocal
        elif vowel:
            prev_vowel, prev_shewa = True, False
        elif after and after[0] == "ו" and re.search("[\u05B9\u05BA\u05BC]", after[1]):
            prev_vowel = prev_shewa = False
        elif ch not in "אה" or hard:
            prev_vowel = prev_shewa = False
        out.append(sound + spoken)
    line = "".join(out)
    return "kol" if line == "kal" and pairs[0][0] == "כ" and len(pairs) == 2 else line


def syllables(word):
    """[(Hebrew letters and marks, 'open' or 'closed')]. A quick vowel rides with the syllable after it, never alone."""
    pairs, groups, prev_vowel = marked(word), [], False
    for i, (ch, marks) in enumerate(pairs):
        last, vowel, sign = i == len(pairs) - 1, own_vowel(marks), _is_vowel_vav(pairs, i, prev_vowel)
        quick = any(m in QUICK for m in marks)
        text = ch + marks
        after = pairs[i + 1] if not last else None
        if sign and i:  # the vowel of the letter before it
            groups[-1]["text"] += text
            groups[-1]["full"] = prev_vowel = True
            continue
        double = DAGESH in marks and prev_vowel and ch not in "אהחער" and not (last and not vowel)
        if double:
            groups[-1]["closed"] = True
        starts = (vowel and not quick) or bool(sign) or (after and _is_vowel_vav(pairs, i + 1, False) and not vowel and not quick)
        vocal = quick and not last and (marks.find(SHEWA) < 0 or not i or double or (groups and groups[-1]["closed"]) or _before_its_twin(ch, marks, after))
        furtive = last and vowel == PATACH and ch in "חעה" and i
        if (starts and not furtive) or vocal:
            if groups and not groups[-1]["full"]:  # a quick vowel waiting for its syllable
                groups[-1]["text"] += text
                groups[-1]["full"] = bool(starts)
            else:
                groups.append({"text": text, "full": bool(starts), "closed": False})
        elif groups:
            groups[-1]["text"] += text
            silent = (ch in "אה" and DAGESH not in marks and not quick) or (ch == "י" and prev_vowel and not quick and not (after and after[0] == "ו"))
            closes = not silent or furtive
            if ch == "י" and silent and VOWEL.get(own_vowel(_vowel_before(pairs, i)), "") in ("a", "o", "u"):
                closes = True  # a real y after another vowel, as in chai
            groups[-1]["closed"] |= bool(closes)
        else:
            groups.append({"text": text, "full": False, "closed": False})
        prev_vowel = bool(vowel and not quick) or bool(sign)
    return [(g["text"], "closed" if g["closed"] else "open") for g in groups]


def _vowel_before(pairs, i):
    return next((marks for _, marks in reversed(pairs[:i]) if own_vowel(marks)), "")


def say_greek(word):
    """Greek to plain letters in the schoolroom way: 'λόγος' -> 'logos', 'υἱός' -> 'huios'."""
    text = unicodedata.normalize("NFD", word.lower())
    rough = "\u0314" in text[:4]
    bare = "".join(ch for ch in text if ch in GREEK)
    out = []
    for i, ch in enumerate(bare):
        before, after = bare[i - 1] if i else "", bare[i + 1] if i + 1 < len(bare) else ""
        if ch == "γ" and after and after in "γκξχ":
            out.append("n")
        elif ch == "υ" and not (before and before in "αεοη"):
            out.append("y" if after != "ι" else "u")
        else:
            out.append(GREEK[ch])
    line = "".join(out)
    return ("rh" + line[1:] if line[:1] == "r" else "h" + line) if rough else line
