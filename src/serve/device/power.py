"""No chores under 30 percent, unless the phone is charging. No reading means assume low."""

from pathlib import Path

_SUPPLY = Path("/sys/class/power_supply")


def read_power():
    if not _SUPPLY.exists():
        return None
    percent, charging = None, False
    for node in _SUPPLY.iterdir():
        cap = node / "capacity"
        status = node / "status"
        if cap.exists():
            try:
                percent = int(cap.read_text().strip())
            except ValueError:
                percent = None
        if status.exists() and "charg" in status.read_text().lower():
            charging = True
    if percent is None:
        return None
    return percent, charging


def chores_allowed(percent=None, charging=False):
    if percent is None and charging is False:
        got = read_power()
        if got is None:
            return False
        percent, charging = got
    return bool(charging) or (percent is not None and percent >= 30)
