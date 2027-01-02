"""Pointed Hebrew to plain English letters, by rule, in the classroom (Modern Israeli) sound system."""
import re
import unicodedata

LETTER = dict(zip("אבגדהוזחטיךכלםמןנסעףפץצקרשת", ["", "v", "g", "d", "h", "v", "z", "ch", "t", "y", "kh", "kh", "l", "m", "m", "n", "n", "s", "",
                                                     "f", "f", "ts", "ts", "q", "r", "sh", "t"]))
HARD = {"ב": "b", "כ": "k", "ך": "k", "פ": "p", "ף": "p"}
VOWEL = {"\u05B1": "e", "\u05B2": "a", "\u05B3": "o", "\u05B4": "i", "\u05B5": "e", "\u05B6": "e", "\u05B7": "a", "\u05B8": "a",
         "\u05B9": "o", "\u05BA": "o", "\u05BB": "u", "\u05C7": "o"}
SHEWA, DAGESH, SIN, QAMATS, PATACH, METEG = "\u05B0", "\u05BC", "\u05C2", "\u05B8", "\u05B7", "\u05BD"
ONCE = {"sh", "ts", "ch", "kh", ""}
FIXED = {"יהוה": "YHWH", "ירושלם": "yerushalayim"}


def letters(word):
    """[(letter, marks)]"""
    out = []
    for c in unicodedata.normalize("NFD", word):
        if "א" <= c <= "ת":
            out.append([c, ""])
        elif out and unicodedata.combining(c):
            out[-1][1] += c
    return out


def own_vowel(marks):
    return next((m for m in marks if m in VOWEL), None)


def say(word, past=False):
    """'בְּרֵאשִׁ֖ית' -> 'bereshit'. Keep the chant marks in the input: they help tell a from o.
    past=True for a simple past verb, where qamats before a silent shewa is always a."""
    ls = letters(word)
    bare = "".join(c for c, _ in ls)
    for k, v in FIXED.items():
        if bare.endswith(k):
            return (say_letters(ls[:-len(k)]) + "-" if len(bare) > len(k) else "") + v
    return say_letters(ls, past)


def say_letters(ls, past=False):
    out, prev_vowel, prev_shewa = [], False, False
    for i, (c, m) in enumerate(ls):
        last, v = i == len(ls) - 1, own_vowel(m)
        nxt = ls[i + 1] if not last else None
        if c == "ו" and not prev_vowel and i and SHEWA not in ls[i - 1][1]:
            if DAGESH in m and not v and SHEWA not in m:
                out.append("u"); prev_vowel, prev_shewa = True, False
                continue
            if v in ("\u05B9", "\u05BA") and DAGESH not in m:
                out.append("o"); prev_vowel, prev_shewa = True, False
                continue
        if c == "ו" and not i and DAGESH in m and not v:
            out.append("u"); prev_vowel = True
            continue
        if c == "י" and not v and SHEWA not in m and prev_vowel and DAGESH not in m:
            if out[-1][-1:] in "ie" and out[-1]:
                continue  # silent yod that only marks the long vowel
            if nxt and nxt[0] == "ו" and not own_vowel(nxt[1]) and DAGESH not in nxt[1]:
                continue  # the ending -av
        s = LETTER[c]
        if c == "ש" and SIN in m:
            s = "s"
        if c == "ה" and last and not v and DAGESH not in m:
            s = "h" if out and out[-1][-1:] in "aeo" else ""
        hard = DAGESH in m
        if hard and c in HARD:
            s = HARD[c]
        if hard and prev_vowel and s not in ONCE and c != "ה" and not (last and not v):
            s += s
        if last and v == PATACH and c in "חעה" and i:
            out.append("a" + s); break
        sound = VOWEL.get(v, "")
        if not past and v == QAMATS and nxt and SHEWA in nxt[1] and DAGESH not in nxt[1] and METEG not in m and not re.search("[\u0591-\u05AE]", m) and i + 1 < len(ls) - 1:
            sound = "o"
        if SHEWA in m and not last:
            vocal = not i or prev_shewa or (hard and prev_vowel) or (nxt[0] == c and DAGESH not in nxt[1])  # halelu, hineni
            sound = "e" if vocal else ""
            prev_vowel, prev_shewa = False, not vocal
        elif v:
            prev_vowel, prev_shewa = True, False
        elif nxt and nxt[0] == "ו" and re.search("[\u05B9\u05BA\u05BC]", nxt[1]):
            prev_vowel = prev_shewa = False
        elif c not in "אה" or hard:
            prev_vowel = prev_shewa = False
        out.append(s + sound)
    r = "".join(out)
    return "kol" if re.fullmatch("kal", r) and ls[0][0] == "כ" and len(ls) == 2 else r


if __name__ == "__main__":
    for w in "בְּרֵאשִׁ֖ית בָּרָ֣א אֱלֹהִ֑ים הַשָּׁמַ֖יִם וְהָאָֽרֶץ תֹ֙הוּ֙ וָבֹ֔הוּ וְר֣וּחַ וַיֹּ֥אמֶר חָכְמָ֖ה שַׁבָּ֥ת יְהוָ֥ה מִזְמ֥וֹר כָּל מַלְכֵי נִשְׁמַ֖ת חַיָּ֑ה וַֽיְהִי דְּבָרָי֙ו עָשָׂ֔ה צַדִּיק תְּשׁ֣וּקָתֵ֔ךְ יִמְשָׁל מִצְוֺת עָוֺ֗ן בֵּית רֹעִ֗י וּבֵ֥ין גָּדוֹל שִׁוָּה נְבִיאִים אֵלָ֔יו יוֹם כֹּהֵן מַזְבֵּ֛חַ שָׁמְר֥וּ לָ֑יְלָה הַמִּצְרִ֗ים סוּסָיו".split():
        print(w, say(w), end="   ")
