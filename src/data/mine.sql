-- What belongs to the person: what they have met, what was done for them, and entries waiting for their yes.
-- Kept in its own file, mine.db, so that building the book again can never touch it. Nothing here leaves the phone.

CREATE TABLE IF NOT EXISTS schema_meta (id INTEGER PRIMARY KEY CHECK (id = 1), number INTEGER NOT NULL);
INSERT OR IGNORE INTO schema_meta (id, number) VALUES (1, 1);

-- There is no score and no grade.
CREATE TABLE IF NOT EXISTS met (
  item TEXT PRIMARY KEY, first_time TEXT, last_time TEXT, times_seen INTEGER NOT NULL DEFAULT 0, next_time TEXT
);

CREATE TABLE IF NOT EXISTS event (
  number INTEGER PRIMARY KEY, time TEXT NOT NULL, who TEXT NOT NULL, plan TEXT NOT NULL, effect TEXT, prev_hash TEXT
);

-- Answers to new claims. state is proposed until the person agrees, then kept. body is the packet the answer was made from.
CREATE TABLE IF NOT EXISTS entry (
  number INTEGER PRIMARY KEY, time TEXT NOT NULL, claim TEXT NOT NULL UNIQUE, state TEXT NOT NULL CHECK (state IN ('proposed', 'kept')), body TEXT NOT NULL
);

-- Every change to an entry: the field, what it said before, and why it changed. The newest text is in entry.
CREATE TABLE IF NOT EXISTS change (
  number INTEGER PRIMARY KEY, entry INTEGER NOT NULL REFERENCES entry (number), time TEXT NOT NULL, field TEXT NOT NULL, before TEXT NOT NULL, why TEXT NOT NULL
);
