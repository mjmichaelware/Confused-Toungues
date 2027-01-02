"""The phone's own timer, which wakes the agent once a day even when Termux was closed. There is one job, and setting it again replaces it."""

import re
import shutil
import subprocess
import sys
from pathlib import Path

COMMAND, JOB, DAY = "termux-job-scheduler", "7613", 24 * 60 * 60 * 1000
HEBREW = Path(__file__).resolve().parents[3] / "bin" / "hebrew"


def _run(*words):
    """What the timer said, or None when this phone has none."""
    if not shutil.which(COMMAND):
        return None
    try:
        return subprocess.run([COMMAND, *words], timeout=10, capture_output=True, text=True, check=False).stdout
    except (subprocess.TimeoutExpired, OSError):
        return None


def listed():
    """True when the daily job is set, False when it is not, None when the phone has no timer."""
    said = _run("--pending")
    return None if said is None else bool(re.search(rf"\b{JOB}\b", said))


def put(folder):
    """Set the daily job, in place of the one before. It waits while the battery is low."""
    script = folder / "daily.sh"
    script.write_text(f'#!/bin/sh\nexec "{sys.executable}" "{HEBREW}" daily\n', encoding="utf-8")
    script.chmod(0o700)
    _run("--cancel", "--job-id", JOB)
    _run("--script", str(script), "--job-id", JOB, "--period-ms", str(DAY), "--battery-not-low", "true", "--persisted", "true")
    return listed()


def take_off():
    """Take the daily job away. Jobs of other programs are left alone."""
    _run("--cancel", "--job-id", JOB)
    return listed()
