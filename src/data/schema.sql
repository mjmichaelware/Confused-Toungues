-- The book: everything here is made from the sources and can be made again. What belongs to the person is in mine.sql.
-- Applied again, nothing changes.
-- Foreign keys are off by default in SQLite; the opener turns them on.

CREATE TABLE IF NOT EXISTS schema_meta (id INTEGER PRIMARY KEY CHECK (id = 1), number INTEGER NOT NULL);
INSERT OR IGNORE INTO schema_meta (id, number) VALUES (1, 9);

-- plane is hebrew, aramaic or greek. mark says doubtful for verses the Greek edition prints in double brackets, and doubtful end where only the last words are.
CREATE TABLE IF NOT EXISTS verse (
  id TEXT PRIMARY KEY, place INTEGER NOT NULL, book TEXT NOT NULL, chapter INTEGER NOT NULL, number INTEGER NOT NULL,
  plane TEXT NOT NULL, english_id TEXT NOT NULL, mark TEXT NOT NULL DEFAULT ''
);

-- One row for each written word. after is what stands between it and the next: a joining line, a bar, the end of the verse.
CREATE TABLE IF NOT EXISTS word (
  verse TEXT NOT NULL REFERENCES verse (id), position INTEGER NOT NULL, text TEXT NOT NULL, bare TEXT NOT NULL,
  after TEXT NOT NULL DEFAULT ' ', sound TEXT NOT NULL DEFAULT '', lemma INTEGER, grammar TEXT NOT NULL DEFAULT '',
  gloss TEXT NOT NULL DEFAULT '', greek_lemma INTEGER, PRIMARY KEY (verse, position)
) WITHOUT ROWID;

-- language is H for Hebrew and Aramaic numbers, G for Greek. rank and share are empty for names. senses is the line of the 1890 dictionary, kept as it stands.
CREATE TABLE IF NOT EXISTS lemma (
  language TEXT NOT NULL, number INTEGER NOT NULL, form TEXT NOT NULL, sound TEXT NOT NULL DEFAULT '', gloss TEXT NOT NULL DEFAULT '',
  count INTEGER NOT NULL DEFAULT 0, rank INTEGER, share REAL, name INTEGER NOT NULL DEFAULT 0, root INTEGER,
  renderings TEXT NOT NULL DEFAULT '', senses TEXT NOT NULL DEFAULT '', PRIMARY KEY (language, number)
) WITHOUT ROWID;

-- The only place counts come from: one row for each number, verse, word and piece.
CREATE TABLE IF NOT EXISTS use (
  language TEXT NOT NULL, lemma INTEGER NOT NULL, verse TEXT NOT NULL REFERENCES verse (id), position INTEGER NOT NULL,
  part INTEGER NOT NULL, text TEXT NOT NULL, tag TEXT NOT NULL, tongue TEXT NOT NULL,
  PRIMARY KEY (language, lemma, verse, position, part)
) WITHOUT ROWID;

-- Filled by python3 -m src.link. plane is word, verse or passage. shared holds the proof: words, or pairs of verses for a passage.
-- listed is 1 when the public list has the pair, 0 when not, 2 when it may have been inside a range that the list's copy cut down to its ends. sort is twice told, shared phrase or echo.
CREATE TABLE IF NOT EXISTS link (
  verse_a TEXT NOT NULL REFERENCES verse (id), verse_b TEXT NOT NULL REFERENCES verse (id), plane TEXT NOT NULL, language TEXT NOT NULL,
  bits REAL NOT NULL, shared TEXT NOT NULL, listed INTEGER NOT NULL, sort TEXT NOT NULL, PRIMARY KEY (verse_a, verse_b, plane, language)
) WITHOUT ROWID;

-- One row for each dot on the maps of the translations: greek, latin and english. shared holds Greek numbers, or for the others [the word in the one verse, the word in the other].
CREATE TABLE IF NOT EXISTS drawn (
  map TEXT NOT NULL, verse_a TEXT NOT NULL REFERENCES verse (id), verse_b TEXT NOT NULL REFERENCES verse (id), bits REAL NOT NULL, shared TEXT NOT NULL,
  listed INTEGER NOT NULL, PRIMARY KEY (verse_a, verse_b, map)
) WITHOUT ROWID;

-- One row for each word that sets a pole of an axis. pole is 0 for A and 1 for B after a not in front of a verb is read; named is the word's own pole.
CREATE TABLE IF NOT EXISTS held (
  axis TEXT NOT NULL, verse TEXT NOT NULL REFERENCES verse (id), position INTEGER NOT NULL, pole INTEGER NOT NULL, named INTEGER NOT NULL,
  PRIMARY KEY (verse, axis, position, named)
) WITHOUT ROWID;

-- Two forms a reader mixes up, each with a verse and a place in it. kind keeps like from following like; lesson is the one that explains the mark.
CREATE TABLE IF NOT EXISTS contrast (
  key TEXT PRIMARY KEY, place INTEGER NOT NULL, kind TEXT NOT NULL, lesson INTEGER NOT NULL, mark TEXT NOT NULL,
  form_a TEXT NOT NULL, sound_a TEXT NOT NULL, shows_a TEXT NOT NULL, verse_a TEXT NOT NULL REFERENCES verse (id), at_a INTEGER NOT NULL, lemma_a INTEGER,
  form_b TEXT NOT NULL, sound_b TEXT NOT NULL, shows_b TEXT NOT NULL, verse_b TEXT NOT NULL REFERENCES verse (id), at_b INTEGER NOT NULL, lemma_b INTEGER
) WITHOUT ROWID;

-- One finished record for each lesson, and the order in which to read the chapters. met is the share of a chapter's words that the 300 commonest cover.
CREATE TABLE IF NOT EXISTS lesson (number INTEGER PRIMARY KEY, section TEXT NOT NULL, title TEXT NOT NULL, body TEXT NOT NULL);
CREATE TABLE IF NOT EXISTS path (place INTEGER PRIMARY KEY, book TEXT NOT NULL, chapter INTEGER NOT NULL, met REAL NOT NULL, words INTEGER NOT NULL);

-- A claim as people say it, with what the words say. role is word, compare or absent; inside is the place a word is absent from.
CREATE TABLE IF NOT EXISTS claim (
  number INTEGER PRIMARY KEY, section TEXT NOT NULL, claim TEXT NOT NULL UNIQUE, says TEXT NOT NULL, does_not TEXT NOT NULL, argued TEXT NOT NULL, aloud TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS claim_verse (claim INTEGER NOT NULL REFERENCES claim (number), place INTEGER NOT NULL, verse TEXT NOT NULL REFERENCES verse (id), PRIMARY KEY (claim, place)) WITHOUT ROWID;
CREATE TABLE IF NOT EXISTS claim_word (
  claim INTEGER NOT NULL REFERENCES claim (number), place INTEGER NOT NULL, role TEXT NOT NULL, inside TEXT NOT NULL, word TEXT NOT NULL, PRIMARY KEY (claim, place)
) WITHOUT ROWID;
CREATE TABLE IF NOT EXISTS wording (claim INTEGER NOT NULL REFERENCES claim (number), text TEXT NOT NULL, PRIMARY KEY (claim, text)) WITHOUT ROWID;

-- One row for each piece in MACULA. position is the written word it belongs to, empty where the two sources do not agree.
CREATE TABLE IF NOT EXISTS piece (
  verse TEXT NOT NULL REFERENCES verse (id), part INTEGER NOT NULL, position INTEGER, lemma INTEGER, text TEXT NOT NULL, sound TEXT NOT NULL,
  gloss TEXT NOT NULL, greek TEXT NOT NULL, greek_lemma INTEGER, stem TEXT NOT NULL, tag TEXT NOT NULL, kind TEXT NOT NULL,
  PRIMARY KEY (verse, part)
) WITHOUT ROWID;

-- Who does what a verb says, where the source gives it: the verb's piece, and the piece or pieces that do it. For a verb that causes something, the one who causes it. A verb with no row here is one the source is silent about.
CREATE TABLE IF NOT EXISTS doer (
  verse TEXT NOT NULL, part INTEGER NOT NULL, place INTEGER NOT NULL, who_verse TEXT NOT NULL, who_part INTEGER NOT NULL, PRIMARY KEY (verse, part, place)
) WITHOUT ROWID;

-- Places, and the word and verse that names each. spots holds the guesses: [what it says, name on today's map, east, north, how sure out of 100].
CREATE TABLE IF NOT EXISTS place (id TEXT PRIMARY KEY, name TEXT NOT NULL, kind TEXT NOT NULL, spots TEXT NOT NULL) WITHOUT ROWID;
CREATE TABLE IF NOT EXISTS place_at (
  language TEXT NOT NULL, lemma INTEGER NOT NULL, verse TEXT NOT NULL REFERENCES verse (id), place TEXT NOT NULL REFERENCES place (id), PRIMARY KEY (language, lemma, verse, place)
) WITHOUT ROWID;

-- What to know before you read a chapter, and the first hundred verses with the words that are new in each.
CREATE TABLE IF NOT EXISTS about (book TEXT NOT NULL, chapter INTEGER NOT NULL, body TEXT NOT NULL, PRIMARY KEY (book, chapter)) WITHOUT ROWID;
CREATE TABLE IF NOT EXISTS graded (place INTEGER PRIMARY KEY, verse TEXT NOT NULL REFERENCES verse (id), new TEXT NOT NULL);

CREATE TABLE IF NOT EXISTS margin (
  verse TEXT NOT NULL REFERENCES verse (id), position INTEGER NOT NULL, written TEXT NOT NULL, read TEXT NOT NULL, PRIMARY KEY (verse, position)
) WITHOUT ROWID;

-- Five English versions in English numbers, the King James with its added words in [brackets]; the Vulgate in its own numbers.
CREATE TABLE IF NOT EXISTS version (plane TEXT NOT NULL, verse TEXT NOT NULL, text TEXT NOT NULL, PRIMARY KEY (plane, verse)) WITHOUT ROWID;

-- The public cross-reference list, in English numbers.
CREATE TABLE IF NOT EXISTS listed (
  verse TEXT NOT NULL, first TEXT NOT NULL, last TEXT NOT NULL, votes INTEGER NOT NULL, PRIMARY KEY (verse, first, last)
) WITHOUT ROWID;

-- English words folded for searching, and one finished record for each word page.
CREATE VIRTUAL TABLE IF NOT EXISTS search USING fts5 (words, verse UNINDEXED, plane UNINDEXED, tokenize = 'porter ascii');
CREATE TABLE IF NOT EXISTS page (language TEXT NOT NULL, number INTEGER NOT NULL, body TEXT NOT NULL, PRIMARY KEY (language, number));

CREATE INDEX IF NOT EXISTS verse_by_english ON verse (english_id);
CREATE INDEX IF NOT EXISTS verse_by_place ON verse (place);
CREATE INDEX IF NOT EXISTS use_by_verse ON use (verse, position);
CREATE INDEX IF NOT EXISTS lemma_by_rank ON lemma (rank);
CREATE INDEX IF NOT EXISTS piece_by_lemma ON piece (lemma);
CREATE INDEX IF NOT EXISTS piece_by_greek ON piece (greek_lemma);
CREATE INDEX IF NOT EXISTS link_by_bits ON link (bits);
CREATE INDEX IF NOT EXISTS link_back ON link (verse_b);
