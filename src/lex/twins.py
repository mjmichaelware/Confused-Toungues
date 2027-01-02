"""Words a beginner mixes up: the same letters with other vowels, and words one look-alike letter apart."""

from src.data.clean import letters

PAIRS = ["בכ", "דר", "הח", "חת", "וי", "וז", "גנ", "טמ", "סמ", "עצ", "שת", "כנ", "הת"]  # look alike, or sound alike in class


def same_letters(words, n, top=3):
    return [x for x in words.spelled[letters(words.lemma[n]["form"])] if x != n][:top]


def look_alikes(words, n, top=3):
    """One letter swapped for its twin. Swapping any letter would give thousands that nobody confuses."""
    key, found = letters(words.lemma[n]["form"]), set()
    for i, ch in enumerate(key):
        for pair in PAIRS:
            if ch in pair:
                found.update(words.spelled.get(key[:i] + pair.replace(ch, "") + key[i + 1:], ()))
    return sorted(found, key=words.rank.get)[:top]
