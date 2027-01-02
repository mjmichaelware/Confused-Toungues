"""Where you left off, and how you like the page: kept on this phone, so that the book opens where you closed it."""

from src.data.store import writing

SIZES, LIGHTS = ("1", "2", "3", "4"), ("dark", "paper")
START = {"place": "", "size": "2", "light": "dark", "asked": ""}  # asked: the question about the Name has been answered with no answer


def get(mine):
    held = {r["name"][5:]: r["value"] for r in mine.execute("SELECT * FROM setting WHERE name LIKE 'page %'")}
    return START | held


def put(mine, name, value):
    """One thing at a time: the place, the size or the light. The page waits a second after the last turn before it asks for this."""
    if (name == "size" and value not in SIZES) or (name == "light" and value not in LIGHTS) or name not in START:
        raise ValueError("There is no such setting.")
    with writing(mine):
        mine.execute("INSERT INTO setting VALUES (?1, ?2) ON CONFLICT (name) DO UPDATE SET value = ?2", ("page " + name, value))
    return get(mine)
