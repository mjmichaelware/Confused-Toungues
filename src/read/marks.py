"""What the scribes left on the page besides the words: a second reading in the margin, a gap, a title, a few words in another language."""

from src.data.clean import letters, reading
from src.lex.sound import say

OPEN, CLOSED = "פ", "ס"  # the letters that stand for a gap to the end of the line, and for a gap inside it


def margin(rows):
    """What is read aloud where the text has something else. words is how many written words it stands for; 0 when nothing is written."""
    out = []
    for r in rows:
        written, read = r["written"], r["read"]
        out.append({"at": r["position"], "words": written.count(" ") + written.count("־") + 1 if written else 0, "written": reading(written), "read": reading(read),
                    "sound": " ".join(say(w) for w in read.replace("־", " ").split()),
                    "line": "Read aloud, but not written in the text." if not written else "Written in the text, but passed over when it is read aloud." if not read
                    else "The text has one word and the margin says to read another."})
    return out


def aramaic(plane, rows):
    """True for a verse in Aramaic, or the places of a few Aramaic words in a Hebrew one."""
    return plane == "aramaic" or [r["position"] for r in rows if plane == "hebrew" and r["grammar"][:1] == "A"]


def gaps(rows):
    """[place of the word before the gap, open or closed]"""
    return [[r["position"], "open" if OPEN in letters(r["after"]) else "closed"] for r in rows if {OPEN, CLOSED} & set(r["after"])]


def titles(db, chapter):
    """The verses of a psalm that English Bibles print as a title, without a number. All but the last verse that shares their verse 1."""
    return {r["id"] for r in db.execute("SELECT id FROM verse WHERE english_id = ? ORDER BY place", (f"Ps.{chapter}.1",)).fetchall()[:-1]}


def numbers(ref, english, title):
    """One line when a friend's Bible has another number, or none."""
    if title:
        return "This is the title. English Bibles print it with no number."
    here, there = ref.split("."), english.split(".")
    if here == there:
        return ""
    return f"{there[1]}:{there[2]} in English."
