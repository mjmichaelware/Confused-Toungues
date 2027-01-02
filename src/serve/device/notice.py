"""One quiet line on the phone, once a day at most and never at night. Off until the person turns it on, and one switch turns it off again."""

import shutil
import subprocess

from src.data.store import choose, setting

COMMAND, NAME, SHOWN, FROM, UNTIL = "termux-notification", "notice", "notice shown", 8, 21


def wanted(mine, now):
    """True when a line may be shown now: it is on, it is day, and none was shown today."""
    return setting(mine, NAME) == "on" and FROM <= now.hour < UNTIL and setting(mine, SHOWN) != now.date().isoformat() and shutil.which(COMMAND) is not None


def show(mine, now, line, address="http://127.0.0.1:8766/"):
    """Show the line if one is wanted. The day is written down first, so that a stop half way can never show it twice."""
    if not wanted(mine, now):
        return False
    choose(mine, SHOWN, now.date().isoformat())
    try:
        command = [COMMAND, "--id", "hebrew-book", "--priority", "low", "--title", "Hebrew", "--content", line, "--action", f"termux-open-url {address}"]
        return subprocess.run(command, timeout=8, capture_output=True, check=False).returncode == 0
    except (subprocess.TimeoutExpired, OSError):
        return False
