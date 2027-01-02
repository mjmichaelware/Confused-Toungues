"""Most trouble is setup trouble. Each check is one line, and each line that says something is wrong ends with the one command that mends it."""

import contextlib
import shutil
import sqlite3
import sys
import urllib.error
import urllib.request

from release import version
from src.agent import lock, log
from src.agent.__main__ import WAITS, refusal
from src.data import fetch, number
from src.data.__main__ import ROOM
from src.data.store import NUMBER, OldTables, book_path, mine, setting
from src.serve import backup
from src.serve.device import ocr, power, voice

OLDEST = (3, 11)
SHARED = ("/sdcard", "/storage")  # other apps can reach these, and files there cannot be locked
BROKEN = (sqlite3.Error, OSError, OldTables)  # what opening a damaged or foreign file can raise
LOAD, LINK = "hebrew load", "python3 -m src.link"


def _python():
    good = sys.version_info >= OLDEST
    return good, f"Python is {sys.version_info[0]}.{sys.version_info[1]}." + ("" if good else f" It has to be {OLDEST[0]}.{OLDEST[1]} or newer: pkg upgrade python")


def _missing():
    return [row for row in fetch.PINS if not (at := fetch.place(row)).exists() or at.stat().st_size != row["bytes"]]


def _folder(folder):
    if str(folder.resolve()).startswith(SHARED):
        return False, f"The book is in {folder}, where other apps break it. Use Termux's own folder: unset HEBREW_BOOK_HOME"
    try:
        folder.mkdir(parents=True, exist_ok=True)
        (folder / "stop.try").write_text("", encoding="ascii")
        (folder / "stop.try").unlink()
    except OSError:
        return False, f"The book cannot write in {folder}: chmod -R u+rwX {folder}"
    return True, f"The book is in {folder}."


def _space(folder, built):
    free, need = shutil.disk_usage(folder if folder.exists() else folder.parent).free // 2**20, 50 if built else (ROOM + sum(r["bytes"] for r in _missing())) // 2**20
    return free >= need, f"{free:,} MB are free" + ("." if free >= need else f", and {need:,} MB are needed. Delete what you can spare, then: {LOAD}")


def _book():
    """The database is there, whole, and made by this version."""
    try:
        with contextlib.closing(sqlite3.connect(f"{book_path().resolve().as_uri()}?mode=ro", uri=True)) as db:
            number, verses, links = (db.execute(q).fetchone()[0] for q in ("SELECT number FROM schema_meta", "SELECT count(*) FROM verse", "SELECT count(*) FROM link"))
    except sqlite3.Error:
        return False, f"The book is not built yet: {LOAD}"
    if number != NUMBER:
        return False, f"The book was built by an older version: {LOAD}"
    return (True, f"The book is built, with {verses:,} verses and {links:,} links.") if links else (False, f"The book is built, but its links are not: {LINK}")


def _network():
    """Asked only while something is still to be downloaded. A built book needs no network."""
    missing = _missing()
    if not missing or number.read(fetch.home() / "links") == version.DATA:  # a book that came in parcels has no texts beside it, and needs none
        return True, "Everything is here. No network is needed."
    try:
        urllib.request.urlopen(urllib.request.Request(fetch.HOST, method="HEAD", headers={"User-Agent": "hebrew-book"}), timeout=8).close()
    except urllib.error.HTTPError:  # it answered, and that is all that was asked
        pass
    except OSError:
        return False, f"{len(missing)} texts are still to be downloaded, and there is no network. Turn it on, then: {LOAD}"
    return False, f"{len(missing)} texts are still to be downloaded: {LOAD}"


def _own():
    """Your part, and the log in it."""
    try:
        with contextlib.closing(mine()) as own:
            if log.check(own, whole=True) or refusal(own):
                return False, f"{refusal(own)} See what it did: hebrew start"
            kept = backup.every(fetch.home())
            return True, f"Your part is whole. The last copy is from {kept[0].stem}." if kept else "Your part is whole. No copy of it was made yet."
    except BROKEN as err:
        return False, f"Your part cannot be opened ({err}). Take back a copy from {fetch.home() / backup.FOLDER}: hebrew start"


def _phone():
    """Things the book does without, each with the command that brings it."""
    out = [(True, "The phone can speak, listen and say how full it is.") if voice.ready() and power.read() else
           (True, "Without the Termux:API app the agent does no work by itself. Install the app, then: pkg install termux-api")]
    return [*out, (True, ocr.ready() or "Photos of Hebrew pages can be read.")]


def now(address):
    """What is running, in two or three lines."""
    folder = fetch.home()
    agent = lock.holder(folder)
    try:
        with contextlib.closing(mine()) as own:
            waits = refusal(own) or setting(own, WAITS)
    except BROKEN:
        waits = "Your part cannot be opened. What to do: hebrew doctor"
    return [f"The book is open at {address}" if address else "The book is closed. To open it: hebrew start",
            f"The agent is running. {waits}".strip() if agent else f"The agent is not running. {waits}".strip()]


def look(address=""):
    """[(good, line)], the most basic first. What comes after a broken floor is not asked, so the first bad line is the one to mend."""
    folder = fetch.home()
    out = [_python(), _folder(folder)]
    if all(good for good, _ in out):
        book = _book()
        out += [_space(folder, book[0]), _network(), book]
        if book[0]:
            out += [_own(), *_phone(), *((True, line) for line in now(address))]
    return out
