"""Hear a word or a verse. A phone with a voice speaks it; on any other the spelling in English letters does the work."""

from src.data.clean import reading
from src.serve.device import voice

MODERN = "The voice is modern Israeli. Nobody living has heard how King David spoke."


def verse(db, ref, speak=voice.speak):
    """{spoke, sound, line}: the sound is always there, so nothing is lost when no voice is installed."""
    rows = db.execute("SELECT text, sound FROM word WHERE verse = ? ORDER BY position", (ref,)).fetchall()
    return _out(" ".join(reading(r["text"]) for r in rows), " ".join(r["sound"] for r in rows), speak)


def word(form, sound, speak=voice.speak):
    return _out(reading(form), sound, speak)


def _out(text, sound, speak):
    spoke = speak(text)
    return {"spoke": spoke, "sound": sound, "line": MODERN if spoke else "This phone has no Hebrew voice yet. Read the spelling aloud."}
