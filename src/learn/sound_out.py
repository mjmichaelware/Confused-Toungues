"""Hear a word or a verse. A phone with a voice speaks it; on any other the spelling in English letters does the work."""

from src.data.clean import reading
from src.read import the_name
from src.serve.device import voice

MODERN = "The voice is modern Israeli. Nobody living has heard how King David spoke."


def verse(db, ref, name="", speak=voice.speak):
    """{spoke, sound, line}: the sound is always there, so nothing is lost when no voice is installed. name is how the person says the four letters."""
    rows = db.execute("SELECT text, sound FROM word WHERE verse = ? ORDER BY position", (ref,)).fetchall()
    return _out(" ".join(the_name.spoken(reading(r["text"]), name) for r in rows), " ".join(the_name.sound(r["sound"], r["text"], name) for r in rows), speak)


def word(form, sound, name="", speak=voice.speak):
    return _out(the_name.spoken(reading(form), name), the_name.sound(sound, form, name), speak)


def _out(text, sound, speak):
    spoke = speak(text)
    return {"spoke": spoke, "sound": sound, "line": MODERN if spoke else "This phone has no Hebrew voice yet. Read the spelling aloud."}
