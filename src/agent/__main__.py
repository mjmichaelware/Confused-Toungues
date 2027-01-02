"""The agent. python3 -m src.agent waits and does its chores; python3 -m src.agent once looks a single time, which is what the phone's own timer runs."""

import contextlib
import datetime
import signal
import sys
import time

from src.agent import chores, limits, lock, log, resume
from src.agent.kernel import HELD, Gap, Kernel, Stopped, rests
from src.data.fetch import home
from src.data.store import choose, connect, mine, setting

WAITS, EACH = "agent waits", 60  # why nothing is being done now, and the seconds between two looks
STOPPED = "You stopped it. It does nothing by itself until tomorrow."


def refusal(own, whole=False):
    """Why the agent may not begin, or an empty text. Nothing starts on a log that does not hold."""
    row = log.check(own, whole) or setting(own, log.BROKEN)
    return log.line(row) if row else setting(own, HELD)


def look(own, folder, clock=datetime.datetime.now):
    """Go on with what was cut off, then do what is due. Returns [(plan, effect)], and keeps the reason when something holds it back."""
    out, why = [], ""
    if rests(folder, clock().date()):
        why = STOPPED
    else:
        with contextlib.closing(connect(readonly=True)) as db:
            kernel = Kernel(db, own, folder, clock=clock)
            try:
                out += resume.again(kernel, chores.MAKERS)
                out += kernel.run(chores.due(kernel))
            except (limits.Halt, Stopped, Gap) as err:
                why = str(err)
    if setting(own, WAITS) != why:
        choose(own, WAITS, why)
    return out


def main(words):
    folder = home()
    signal.signal(signal.SIGTERM, lambda *_: sys.exit(0))
    try:
        with lock.only_one(folder, longest=.3), contextlib.closing(mine()) as own:
            if line := refusal(own):
                print(line)
                return 1
            if "once" in words:
                for plan, effect in look(own, folder):
                    print(f"{plan} {effect}")
                print(setting(own, WAITS) or "Nothing else is due.")
                return 0
            print("The agent is waiting.", flush=True)
            while True:
                for plan, effect in look(own, folder):
                    print(f"{datetime.datetime.now():%H:%M} {plan} {effect}", flush=True)
                if line := refusal(own):
                    print(line)
                    return 1
                time.sleep(EACH)
    except lock.Taken as err:
        print(err)
        return 1


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
