"""The four letters. Nobody knows for certain how they were said, and readers differ on what to say in their place, so the person is asked once.

web/js/the_name.js holds the same table for the page; a test keeps the two alike.
"""

from src.data.clean import letters
from src.data.store import writing

LETTERS = "YHWH"  # how the sound line shows them until the person has chosen
# key: (what is said, what is said where the vowels are those of God, what a voice reads, what the choice means)
CHOICES = {
    "lord": ("Adonai", "Elohim", ("אדוני", "אלוהים"), "My Lord. What is read aloud in synagogues, and what LORD in English Bibles stands for."),
    "name": ("HaShem", "HaShem", ("השם", "השם"), "The Name. What many Jews say outside of prayer."),
    "sound": ("Yahweh", "Yahweh", ("יהוה", "יהוה"), "A guess at the old sound, from Greek spellings and from names that end in yah. It is not certain."),
}


def get(mine):
    """The person's choice, or an empty text while they have not been asked."""
    row = mine.execute("SELECT value FROM setting WHERE name = 'the name'").fetchone()
    return row["value"] if row else ""


def put(mine, choice):
    if choice not in CHOICES:
        raise ValueError("There are three ways to say it: lord, name or sound.")
    with writing(mine):
        mine.execute("INSERT INTO setting VALUES ('the name', ?1) ON CONFLICT (name) DO UPDATE SET value = ?1", (choice,))
    return choice


def _as_god(written):
    """True where the scribes gave the four letters the vowels of Elohim, which they did beside the word Adonai."""
    return "\u05D5\u05B4" in written


def sound(line, written, choice):
    """A sound line with the four letters said as the person chose."""
    return line.replace(LETTERS, CHOICES[choice][_as_god(written)]) if choice else line


def spoken(written, choice):
    """A written word as a voice should be given it."""
    return written if not choice or not letters(written).endswith("יהוה") else letters(written)[:-4] + CHOICES[choice][2][_as_god(written)]
