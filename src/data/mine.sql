-- What belongs to the person: what they have met, what was done for them, and entries waiting for their yes.
-- Kept in its own file, mine.db, so that building the book again can never touch it. Nothing here leaves the phone.

CREATE TABLE IF NOT EXISTS schema_meta (id INTEGER PRIMARY KEY CHECK (id = 1), number INTEGER NOT NULL);
INSERT OR IGNORE INTO schema_meta (id, number) VALUES (1, 3);

-- There is no score and no grade. item is a word, a pair, a lesson, a verse or a claim. gap is how many days it was last set aside for.
CREATE TABLE IF NOT EXISTS met (
  item TEXT PRIMARY KEY, first_time TEXT, last_time TEXT, times_seen INTEGER NOT NULL DEFAULT 0, next_time TEXT, gap INTEGER NOT NULL DEFAULT 0
);

-- Each time two things were set side by side: what the person said the difference was, and whether they chose to see it again soon.
CREATE TABLE IF NOT EXISTS turn (
  number INTEGER PRIMARY KEY, time TEXT NOT NULL, item TEXT NOT NULL, words TEXT NOT NULL DEFAULT '', chose TEXT NOT NULL CHECK (chose IN ('clear', 'again')),
  way TEXT NOT NULL DEFAULT 'mixed' CHECK (way IN ('mixed', 'apart'))
);

CREATE TABLE IF NOT EXISTS note (number INTEGER PRIMARY KEY, time TEXT NOT NULL, verse TEXT NOT NULL, text TEXT NOT NULL);
CREATE TABLE IF NOT EXISTS setting (name TEXT PRIMARY KEY, value TEXT NOT NULL);
CREATE INDEX IF NOT EXISTS met_by_next ON met (next_time);
CREATE INDEX IF NOT EXISTS note_by_verse ON note (verse);

-- What the agent did. A plan is one row and its effect is another, which names the plan in of. Rows are added and never changed, and each holds the hash of the
-- row before it. task is what to do again after a stop. touches is what the plan may change, and in the second row what was changed.
CREATE TABLE IF NOT EXISTS event (
  number INTEGER PRIMARY KEY, time TEXT NOT NULL, who TEXT NOT NULL, plan TEXT NOT NULL, task TEXT NOT NULL DEFAULT '', touches TEXT NOT NULL DEFAULT '[]',
  effect TEXT, of INTEGER REFERENCES event (number), prev_hash TEXT NOT NULL
);
CREATE UNIQUE INDEX IF NOT EXISTS event_of ON event (of) WHERE of IS NOT NULL;
CREATE TRIGGER IF NOT EXISTS event_stands BEFORE UPDATE ON event BEGIN SELECT RAISE(ABORT, 'A row of the log is never changed.'); END;
CREATE TRIGGER IF NOT EXISTS event_stays BEFORE DELETE ON event BEGIN SELECT RAISE(ABORT, 'A row of the log is never taken out.'); END;

-- What you asked, and the entries you opened from it. Kept apart from the log, so that one tap can erase it.
CREATE TABLE IF NOT EXISTS asked (
  number INTEGER PRIMARY KEY, time TEXT NOT NULL, text TEXT NOT NULL, way TEXT NOT NULL DEFAULT 'typed' CHECK (way IN ('typed', 'spoken', 'photo', 'shared')),
  found TEXT NOT NULL DEFAULT '', opened TEXT NOT NULL DEFAULT '[]'
);

-- Answers to new claims. state is proposed until the person agrees, then kept. body is the packet the answer was made from.
CREATE TABLE IF NOT EXISTS entry (
  number INTEGER PRIMARY KEY, time TEXT NOT NULL, claim TEXT NOT NULL UNIQUE, state TEXT NOT NULL CHECK (state IN ('proposed', 'kept')), body TEXT NOT NULL
);

-- Every change to an entry: the field, what it said before, and why it changed. The newest text is in entry.
CREATE TABLE IF NOT EXISTS change (
  number INTEGER PRIMARY KEY, entry INTEGER NOT NULL REFERENCES entry (number), time TEXT NOT NULL, field TEXT NOT NULL, before TEXT NOT NULL, why TEXT NOT NULL
);
