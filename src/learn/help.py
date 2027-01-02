"""Three switches for the help on the page: English letters, glosses, vowel marks. Each goes both ways, and only the person moves them."""

from src.data.store import writing
from src.learn import met

SWITCHES = ("letters", "glosses", "vowels")
OFFERS = (  # switch, lessons done, verses read, what the page may say once
    ("letters", 11, 0, "You have done lesson 11. You could turn the English letters off and see how the Hebrew reads by itself."),
    ("glosses", 22, 40, "You have read 40 verses. You could turn the glosses off; a tap on a word still shows its meaning."),
    ("vowels", 40, 120, "You have read 120 verses. You could turn the vowel marks off and read as the scrolls were read."),
)


def get(mine):
    held = {r["name"]: r["value"] for r in mine.execute("SELECT * FROM setting WHERE name LIKE 'help %'")}
    return {name: held.get("help " + name, "on") == "on" for name in SWITCHES}


def put(mine, name, on):
    """Turn one switch. Off is never kept from going on again."""
    if name not in SWITCHES:
        raise ValueError(f"There is no switch called {name}.")
    with writing(mine):
        mine.execute("INSERT INTO setting VALUES (?1, ?2) ON CONFLICT (name) DO UPDATE SET value = ?2", ("help " + name, "on" if on else "off"))
    return get(mine)


def offer(mine):
    """One thing the page may suggest, or None. It is asked once; an answer of any kind ends it."""
    now, done, read = get(mine), met.lessons(mine), len(met.names(mine, "verse"))
    asked = {r["name"] for r in mine.execute("SELECT name FROM setting WHERE name LIKE 'asked %' OR name LIKE 'help %'")}
    for name, lesson, verses, line in OFFERS:
        if now[name] and lesson in done and read >= verses and not {"asked " + name, "help " + name} & asked:
            return {"switch": name, "line": line}
    return None


def asked(mine, name):
    """The person said no thanks. It is not asked again."""
    with writing(mine):
        mine.execute("INSERT OR REPLACE INTO setting VALUES (?, 'yes')", ("asked " + name,))
