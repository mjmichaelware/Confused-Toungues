"""How full the battery is, and whether it is charging. Work must not drain the phone."""

import json
import shutil
import subprocess

COMMAND, LONGEST = "termux-battery-status", 8


def read():
    """(percent, charging), or None when the phone does not say. None is to be taken as low."""
    if not shutil.which(COMMAND):
        return None
    try:
        told = json.loads(subprocess.run([COMMAND], timeout=LONGEST, capture_output=True, text=True, check=False).stdout)
        return int(told["percentage"]), told.get("plugged", "UNPLUGGED") != "UNPLUGGED"
    except (subprocess.TimeoutExpired, OSError, ValueError, KeyError, TypeError):
        return None
