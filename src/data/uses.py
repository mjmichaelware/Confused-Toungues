"""Every count comes from one list of uses.

A use is one lemma in one verse at one position. Names are left out
of the rank list. The share is of naming, doing and describing words.
"""

from src.data.load_hebrew import split_word


def use_rows(verses):
    rows = []
    for ref, words in verses:
        for position, word in enumerate(words, start=1):
            pieces, _ = split_word(word)
            seen = set()
            for piece in pieces:
                lemma = piece["lemma"]
                if not lemma or lemma in seen:
                    continue
                seen.add(lemma)
                rows.append({
                    "lemma": lemma,
                    "verse": ref,
                    "position": position,
                    "tag": piece["tag"],
                })
    return rows


def count_for(rows, number):
    return sum(1 for row in rows if row["lemma"] == number)


def content_ranks(verses, name_numbers):
    """Non-name nouns, verbs and adjectives, most used first."""
    counts = {}
    for _, words in verses:
        for word in words:
            pieces, _ = split_word(word)
            for piece in pieces:
                lemma = piece["lemma"]
                if not lemma or lemma in name_numbers:
                    continue
                if piece["tag"][:1] not in "NVA":
                    continue
                counts[lemma] = counts.get(lemma, 0) + 1
    ordered = sorted(counts.items(), key=lambda item: (-item[1], item[0]))
    total = sum(counts.values())
    running = 0
    ranked = []
    for rank, (lemma, count) in enumerate(ordered, start=1):
        running += count
        ranked.append({
            "lemma": lemma,
            "count": count,
            "rank": rank,
            "share": running / total if total else 0,
        })
    return ranked
