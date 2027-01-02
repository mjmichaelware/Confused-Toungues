"""Someone sends you a claim; you share it with Termux, and the answer opens. Links are dropped with all they carry, and only the words are kept."""

import re
import sys
import urllib.parse
from pathlib import Path

LINK = re.compile(r"(?:https?://|www\.)\S+|\b[\w-]+\.(?:com|org|net|app|gle|be|ly|co)/\S*", re.I)
LONGEST = 300
MARK = "# Made by the Hebrew book"
HOOKS = ("termux-url-opener", "termux-file-editor")  # Termux runs the first for a link and the second for shared text, which it saves to a file


def words(*parts):
    """The words of what was shared, without links and without the quotation marks around the whole."""
    text = " ".join(LINK.sub(" ", part) for part in parts if part)
    return " ".join(text.split()).strip("\"“”' ")[:LONGEST]


def address(text, home="/"):
    """Where the answer opens. With no words left, the first page."""
    return f"{home}?ask={urllib.parse.quote_plus(text)}" if text else home


def given(value):
    """What Termux passes on: the shared text itself, or the name of the file it saved the text in."""
    at = Path(value)
    try:
        if at.is_file() and at.stat().st_size < 20000:
            return at.read_text(encoding="utf-8", errors="replace")
    except OSError:  # a long text is no file name
        pass
    return value


def hook(hebrew, folder=None):
    """Put the two small programs where Termux looks for them. One that the person made is left alone. Returns the lines to show."""
    folder, out = Path(folder or Path.home() / "bin"), []
    folder.mkdir(exist_ok=True)
    for name in HOOKS:
        at = folder / name
        if at.exists() and MARK not in at.read_text(encoding="utf-8", errors="replace"):
            out.append(f"{name} is yours and was left alone. To share with the book too, add this line to it: \"{hebrew}\" share \"$1\"")
            continue
        at.write_text(f'#!/bin/sh\n{MARK}. Take this file away to undo it.\nexec "{sys.executable}" "{hebrew}" share "$1"\n', encoding="utf-8")
        at.chmod(0o700)
        out.append(f"{name} is set.")
    return out
