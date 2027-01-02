"""Fill every table from the pinned files. One function for each table; the order is at the bottom."""

import collections

from src.data import load_crosslist, load_english, load_gloss, load_greek, load_latin
from src.data.books import all_books
from src.data.clean import fold, full, greek_letters, letters
from src.data.load_hebrew import aramaic, margins, split_word, verses
from src.data.load_lexicon import entries
from src.data.names import names
from src.data.uses import ranked, uses
from src.data.versemap import english_of
from src.lex.sound import say_greek, say_word


def _put(db, table, rows, batch=20000):
    """Insert an endless row source without holding it in memory. Returns how many went in."""
    count, held = 0, []
    for row in rows:
        held.append(row)
        if len(held) == batch:
            count += _flush(db, table, held)
            held = []
    return count + (_flush(db, table, held) if held else 0)


def _flush(db, table, rows):
    db.executemany(f"INSERT INTO {table} VALUES ({','.join('?' * len(rows[0]))})", rows)
    return len(rows)


def load_verses(db):
    def rows():
        place = 0
        for ref, words in verses():
            place += 1
            book, chapter, number = ref.split(".")
            yield ref, place, book, int(chapter), int(number), "aramaic" if aramaic(words) else "hebrew", english_of(ref), ""
        doubt = load_greek.doubtful()
        for ref, words in load_greek.verses():
            place += 1
            book, chapter, number = ref.split(".")
            yield ref, place, book, int(chapter), int(number), "greek", ref, ["", "doubtful", "doubtful end"][(ref in doubt) + (0 < doubt[ref] < len(words))]
    return _put(db, "verse", rows())


def main_piece(word):
    """The number a written word is listed under: its last noun, verb or adjective, or else its last number."""
    pieces = [p for p in split_word(word) if p.number]
    strong = [p for p in pieces if p.tag[:1] in "NVA"]
    return (strong or pieces or [None])[-1]


def load_hebrew_words(db):
    """Words, and beside them the MACULA pieces that fall inside each one."""
    text, unmatched, pieces, matched = dict(verses()), [], 0, 0

    def piece_rows():
        nonlocal pieces, matched
        for ref, group in load_gloss.by_verse():
            inside, missed = {}, False
            for part, (row, position) in enumerate(load_gloss.joined(text[ref], group), 1):
                pieces += 1
                matched += position is not None
                missed |= position is None
                inside.setdefault(position, []).append(row)
                yield (ref, part, position, row.number, row.text, row.sound, row.gloss, row.greek,
                       int(row.greek_number) if row.greek_number else None, row.stem, row.morph, row.pos)
            if missed:
                unmatched.append(ref)
            word_rows.extend(_word_rows(ref, text.pop(ref), inside))
            if len(word_rows) > 20000:
                _flush(db, "word", word_rows)
                word_rows.clear()

    word_rows = []
    _put(db, "piece", piece_rows())
    for ref, words in text.items():  # verses with no glosses at all, if any
        word_rows.extend(_word_rows(ref, words, {}))
    if word_rows:
        _flush(db, "word", word_rows)
    return {"pieces": pieces, "matched": matched, "unmatched": unmatched}


def _gap(after):
    """What stands after a word. A comma or a bar is followed by a space, which one source leaves out; the joining line is not."""
    return after + " " if after[-1:] not in " ־—" else after or " "


def _word_rows(ref, words, inside):
    for position, word in enumerate(words, 1):
        rows, main = inside.get(position, []), main_piece(word)
        partner = next((r.greek_number for r in rows if main and r.number == main.number and r.greek_number), None)
        yield (ref, position, full(word.text), letters(word.text), _gap(word.after), say_word(word.text, word.morph), main.number if main else None, word.morph,
               " ".join(r.gloss for r in rows if r.gloss), int(partner) if partner else None)


def load_greek_words(db):
    def words():
        for ref, group in load_greek.verses():
            for position, w in enumerate(group, 1):
                yield ref, position, w.text, greek_letters(w.text), _gap(w.after), say_greek(w.text), w.number or None, w.morph, w.gloss, None

    def found():
        for ref, group in load_greek.verses():
            for position, w in enumerate(group, 1):
                if w.number:
                    yield "G", w.number, ref, position, 1, w.text, w.morph, "G"
    _put(db, "word", words())
    return _put(db, "use", found())


def load_uses(db):
    return _put(db, "use", (("H", n, u.verse, u.position, u.part, u.text, u.tag, u.language) for n, us in uses().items() for u in us))


def load_lemmas(db):
    """Hebrew words with rank and running share; Greek words with their dictionary form."""
    order, total, running = {n: i for i, n in enumerate(ranked(), 1)}, sum(len(uses()[n]) for n in ranked()), {}
    so_far = 0
    for n in ranked():
        so_far += len(uses()[n])
        running[n] = so_far / total

    def hebrew():
        for n, e in entries().items():
            yield ("H", n, e["word"], "", (e["senses"] or [""])[0], len(uses().get(n, ())), order.get(n), running.get(n),
                   int(n in names()), e["root"], e["renderings"])

    def greek():
        seen = {}
        for w in load_greek.words():
            if w.number:
                forms, glosses = seen.setdefault(w.number, (collections.Counter(), collections.Counter()))
                forms[w.lemma] += 1
                glosses[w.gloss.strip("[]. ")] += 1
        for n, (forms, glosses) in seen.items():
            form = forms.most_common(1)[0][0]
            yield "G", n, form, say_greek(form), glosses.most_common(1)[0][0], forms.total(), None, None, 0, None, ""
    return _put(db, "lemma", hebrew()) + _put(db, "lemma", greek())


def load_margins(db):
    return _put(db, "margin", ((ref, at, full(written), full(read)) for ref, at, written, read in margins()))


def load_versions(db):
    """Every version, and a word index over the English ones with old spellings folded to new."""
    texts = {"kjv": load_english.verses(), "latin": load_latin.verses(), **{code: load_english.modern(code) for code in load_english.MODERN}}
    books = {book.osis for book in all_books()}  # the King James file also holds the Apocrypha
    texts = {code: {ref: text for ref, text in lines.items() if ref.split(".")[0] in books} for code, lines in texts.items()}
    done = sum(_put(db, "version", ((code, ref, text) for ref, text in lines.items())) for code, lines in texts.items())
    _put(db, "search", ((fold(load_english.plain(text)), ref, code) for code, lines in texts.items() if code != "latin" for ref, text in lines.items()))
    return done


def load_listed(db):
    return _put(db, "listed", ((a, b, c, votes) for (a, b, c), votes in load_crosslist.links().items()))


TABLES = ("path", "lesson", "contrast", "claim_word", "claim_verse", "wording", "claim", "page", "search", "listed", "version", "margin", "piece", "use", "word", "held", "link", "lemma", "verse")  # children before parents, for emptying
