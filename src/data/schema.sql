-- Nine tables from the spec. Applied again, nothing changes.
-- The opener turns foreign keys on. SQLite leaves them off otherwise.

CREATE TABLE IF NOT EXISTS schema_meta (
  id INTEGER PRIMARY KEY CHECK (id = 1),
  number INTEGER NOT NULL
);
INSERT OR IGNORE INTO schema_meta (id, number) VALUES (1, 1);

CREATE TABLE IF NOT EXISTS verse (
  id TEXT PRIMARY KEY,
  book TEXT NOT NULL,
  chapter INTEGER NOT NULL,
  number INTEGER NOT NULL,
  plane TEXT NOT NULL,
  english_id TEXT
);

CREATE TABLE IF NOT EXISTS word (
  verse TEXT NOT NULL REFERENCES verse (id),
  position INTEGER NOT NULL,
  text TEXT NOT NULL,
  bare TEXT NOT NULL,
  sound TEXT,
  lemma TEXT,
  grammar TEXT,
  gloss TEXT,
  greek_lemma TEXT,
  PRIMARY KEY (verse, position)
);

CREATE TABLE IF NOT EXISTS lemma (
  number INTEGER NOT NULL,
  language TEXT NOT NULL,
  form TEXT,
  sound TEXT,
  gloss TEXT,
  count INTEGER,
  rank INTEGER,
  name INTEGER NOT NULL DEFAULT 0,
  PRIMARY KEY (number, language)
);

CREATE TABLE IF NOT EXISTS use (
  lemma INTEGER NOT NULL,
  verse TEXT NOT NULL REFERENCES verse (id),
  position INTEGER NOT NULL,
  PRIMARY KEY (lemma, verse, position)
);

CREATE TABLE IF NOT EXISTS link (
  verse_a TEXT NOT NULL,
  verse_b TEXT NOT NULL,
  plane TEXT NOT NULL,
  language TEXT NOT NULL,
  bits REAL NOT NULL,
  shared TEXT NOT NULL,
  PRIMARY KEY (verse_a, verse_b, plane, language)
);

CREATE TABLE IF NOT EXISTS contrast (
  pole_a TEXT NOT NULL,
  pole_b TEXT NOT NULL,
  mark TEXT NOT NULL,
  shows TEXT NOT NULL,
  example TEXT
);

CREATE TABLE IF NOT EXISTS claim (
  key TEXT PRIMARY KEY,
  text TEXT NOT NULL,
  verses TEXT NOT NULL,
  words TEXT,
  says TEXT,
  does_not TEXT,
  argued TEXT
);

CREATE TABLE IF NOT EXISTS met (
  item TEXT PRIMARY KEY,
  first_time TEXT,
  last_time TEXT,
  times_seen INTEGER NOT NULL DEFAULT 0,
  next_time TEXT
);

CREATE TABLE IF NOT EXISTS event (
  number INTEGER PRIMARY KEY,
  time TEXT NOT NULL,
  who TEXT NOT NULL,
  plan TEXT NOT NULL,
  effect TEXT,
  prev_hash TEXT
);

CREATE INDEX IF NOT EXISTS word_by_lemma ON word (lemma);
CREATE INDEX IF NOT EXISTS use_by_verse ON use (verse);
CREATE INDEX IF NOT EXISTS link_by_bits ON link (bits);
