"""Ask if the phone has a Hebrew voice. Yes or no. Never hang."""

import subprocess


def hebrew_voice(timeout=1.5):
    for cmd in (["termux-tts-engines"], ["espeak-ng", "--voices"]):
        try:
            result = subprocess.run(cmd, capture_output=True, timeout=timeout, text=True)
        except (FileNotFoundError, subprocess.TimeoutExpired, OSError):
            continue
        text = f"{result.stdout}\n{result.stderr}".lower()
        if "hebrew" in text or "\nhe " in text or " he-" in text:
            return True
    return False
