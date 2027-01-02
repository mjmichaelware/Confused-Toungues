"""The phone's own voice, through the Termux:API app. Many phones have no Hebrew voice, so the answer is always yes or no, and it never hangs."""

import shutil
import subprocess

COMMAND, LONGEST = "termux-tts-speak", 12  # seconds


def ready():
    return shutil.which(COMMAND) is not None


def speak(text, language="he", rate=.8):
    """True when the phone said it. False when there is no voice, when it failed, and when it took too long."""
    if not ready() or not text.strip():
        return False
    try:
        return subprocess.run([COMMAND, "-l", language, "-r", str(rate), text], timeout=LONGEST, capture_output=True, check=False).returncode == 0
    except (subprocess.TimeoutExpired, OSError):
        return False
