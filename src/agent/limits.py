"""The fence around what the agent does alone: minutes a day, steps a run, battery, hours, and one day of rest. Read again before every step."""

import json

from src.data.store import setting
from src.learn import plan

DEFAULT = {"minutes": 10, "steps": 50, "battery": 30, "hours": "0-24"}


DARK = "This phone does not say how full its battery is, so it is taken to be low."


class Halt(Exception):
    """A limit was reached. What is unfinished goes on next time."""


def get(mine):
    return DEFAULT | json.loads(setting(mine, "limits", "{}"))


def read(sent):
    """What a person typed, as limits, or ValueError. Only the person's own page calls this."""
    out = {}
    for name, least, most in (("minutes", 1, 120), ("steps", 1, 500), ("battery", 5, 100)):
        value = sent.get(name, DEFAULT[name])
        if not str(value).isdecimal() or not least <= int(value) <= most:
            raise ValueError(f"{name.capitalize()} has to be a number from {least} to {most}.")
        out[name] = int(value)
    first, _, last = str(sent.get("hours", DEFAULT["hours"])).partition("-")
    if not (first.isdecimal() and last.isdecimal() and int(first) < 24 and int(last) <= 24 and first != last):
        raise ValueError("Hours are written like 21-7, from and until.")
    return out | {"hours": f"{int(first)}-{int(last)}"}


def spent(mine, day):
    """Seconds the agent worked on this day, from its own log."""
    return mine.execute("SELECT coalesce(sum(strftime('%s', e.time) - strftime('%s', p.time)), 0) FROM event e JOIN event p ON p.number = e.of WHERE p.who = 'agent' AND date(p.time, 'localtime') = ?",
                        (day.isoformat(),)).fetchone()[0]


def resting(mine, now):
    """One day in seven the agent does nothing by itself. The day is the one the person picked, by the phone's own clock."""
    return now.weekday() == plan.rest_day(mine)


def check(mine, now, steps, seconds, battery):
    """Halt with a reason, or nothing. battery is (percent, charging), or None when the phone does not say."""
    held = get(mine)
    if resting(mine, now):
        raise Halt("It is the day of rest.")
    first, last = map(int, held["hours"].split("-"))
    if not (first <= now.hour < last if first < last else now.hour >= first or now.hour < last):
        raise Halt(f"It works only from {first} to {last} o'clock.")
    if steps > held["steps"]:
        raise Halt(f"It has taken {held['steps']} steps, which is all one run may take.")
    if seconds > held["minutes"] * 60:
        raise Halt(f"It has worked {held['minutes']} minutes today, which is all it may.")
    if battery is None:
        raise Halt(DARK)
    if battery[0] < held["battery"] and not battery[1]:
        raise Halt(f"The battery is at {battery[0]} percent and not charging.")
