"""Speaking instead of typing, through the phone's own recognizer. It sends the sound to the company that makes it, so it is off until the person turns it on."""

import shutil
import subprocess

from src.data.store import writing

COMMAND, LONGEST, NAME = "termux-speech-to-text", 20, "listening"
SAYS = "Your phone turns speech into writing by sending the sound to the company that makes the recognizer. Nothing is sent until you turn this on."


def allowed(mine):
    row = mine.execute("SELECT value FROM setting WHERE name = ?", (NAME,)).fetchone()
    return bool(row) and row["value"] == "on"


def allow(mine, on):
    with writing(mine):
        mine.execute("INSERT INTO setting VALUES (?1, ?2) ON CONFLICT (name) DO UPDATE SET value = ?2", (NAME, "on" if on else "off"))
    return allowed(mine)


def listen(mine):
    """What the phone heard, or an empty text. It does not listen unless the person has allowed it."""
    if not allowed(mine) or not shutil.which(COMMAND):
        return ""
    try:
        return subprocess.run([COMMAND], timeout=LONGEST, capture_output=True, text=True, check=False).stdout.strip()
    except (subprocess.TimeoutExpired, OSError):
        return ""
