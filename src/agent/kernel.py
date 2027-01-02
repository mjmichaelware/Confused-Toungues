"""One small loop owns everything: permission, limits, plan in the log, the work, effect in the log, and a look at what was changed."""

import contextlib
import datetime
import sqlite3
import subprocess
import time

from src.agent import audit, limits, lock, log, permit
from src.data.store import choose, setting
from src.serve.device import power

FAILED, HELD, WORK = "Not done. ", "agent held", "work"  # WORK is the lock for one job at a time, whoever asked for it
READS = {sqlite3.SQLITE_SELECT, sqlite3.SQLITE_READ, sqlite3.SQLITE_TRANSACTION, sqlite3.SQLITE_FUNCTION, sqlite3.SQLITE_PRAGMA, sqlite3.SQLITE_SAVEPOINT, sqlite3.SQLITE_RECURSIVE}
WRITES = {sqlite3.SQLITE_INSERT, sqlite3.SQLITE_UPDATE, sqlite3.SQLITE_DELETE}
TICK, FRESH, LONGEST = .1, 60, 60  # seconds: between looks at the stop button, for which a battery reading holds, and of waiting for another job
SAID = "You stopped it."


class Stopped(Exception):
    """The person pressed stop."""


class Gap(Exception):
    """Something was changed that was not in the plan."""


def stop(folder, rest=True):
    """The button and the command both do this. Whatever began before now ends within a second. With rest, nothing begins by itself until tomorrow."""
    folder.mkdir(parents=True, exist_ok=True)
    (folder / "stop").write_text(f"{time.time()} {'rest' if rest else 'now'}", encoding="ascii")


def go(folder):
    """The person starts it again."""
    (folder / "stop").unlink(missing_ok=True)


def told_to_stop(folder):
    """(when stop was last pressed, in seconds, or 0; True when it was also told to rest)"""
    try:
        at, _, how = (folder / "stop").read_text(encoding="ascii").partition(" ")
        return float(at), how == "rest"
    except (OSError, ValueError):
        return 0, False


def rests(folder, today):
    """True for the rest of the day on which the person stopped it."""
    at, rest = told_to_stop(folder)
    return rest and datetime.date.fromtimestamp(at) == today


class Kernel:
    """One run. asked is True when the person started it, and then battery, hours, minutes and the day of rest do not hold it back."""

    def __init__(self, db, mine, folder, asked=False, clock=datetime.datetime.now, battery=power.read, began=None):
        self.db, self.mine, self.folder, self.asked, self.clock, self.battery = db, mine, folder, asked, clock, battery
        self.began, self.steps, self.full, self.read_at = began or time.time(), 0, None, -FRESH
        self.since = time.time()

    def stopped(self):
        return told_to_stop(self.folder)[0] >= self.began

    def step(self):
        """Called before every act, and inside long ones. Raises when the person said stop or a limit is reached."""
        self._broken_off()
        self.steps += 1
        if self.asked:
            if self.steps > limits.get(self.mine)["steps"]:
                raise limits.Halt("It has taken all the steps one run may take.")
            return
        if time.monotonic() - self.read_at > FRESH:
            self.full, self.read_at = self.battery(), time.monotonic()
        now = self.clock()
        limits.check(self.mine, now, self.steps, limits.spent(self.mine, now.date()) + time.time() - self.since, self.full)

    def wait(self, command, longest, send=None, **given):
        """Run another program, tell it what send says, and return it finished. Ends it at once when the person says stop, and when it takes too long."""
        with subprocess.Popen(command, stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=subprocess.DEVNULL, text=True, **given) as running:
            until = time.monotonic() + longest
            while True:
                try:
                    said, _ = running.communicate(send, timeout=TICK)
                    return subprocess.CompletedProcess(command, running.returncode, said, "")
                except subprocess.TimeoutExpired:
                    send = None  # it is told once; asking again with the same words is a fault
                    if self.stopped() or time.monotonic() > until:
                        running.kill()
                        running.communicate()
                        raise (Stopped(SAID) if self.stopped() else TimeoutError(f"{command[0]} took longer than {longest} seconds.")) from None

    @contextlib.contextmanager
    def _watched(self, task):
        """Everything the job changes, as it changes it. A table outside the plan is refused on the spot."""
        touched, before = set(), audit.files(self.folder)

        def look(action, name, *_):
            if action in READS:
                return sqlite3.SQLITE_OK
            what = f"table:{name}" if action in WRITES else "the tables themselves"
            touched.add(what)
            return sqlite3.SQLITE_OK if what in task.touches else sqlite3.SQLITE_DENY
        self.mine.set_authorizer(look)
        try:
            yield touched
        finally:
            self.mine.set_authorizer(None)
            touched |= audit.changed(before, audit.files(self.folder))

    def one(self, task, number=None):
        """Do one job, or go on with the plan of that number. Returns the line that says what came of it. A job that another program is doing is waited for."""
        with lock.only_one(self.folder, WORK, LONGEST, self._broken_off):
            return self._one(task, number)

    def _broken_off(self):
        if self.stopped():
            raise Stopped(SAID)

    def _one(self, task, number):
        if setting(self.mine, HELD):
            raise Gap(setting(self.mine, HELD))
        permit.check(self.mine, task.kind)
        self.step()
        number = number or log.add(self.mine, "you" if self.asked else "agent", task.plan, task.note(), task.touches)
        try:
            with self._watched(task) as touched:
                effect = task.do()
            effect = effect if task.done() else FAILED + "It ran to the end, but what it should have made is not there."
        except (Stopped, limits.Halt):  # the plan stays open, and the next run goes on with it
            raise
        except Exception as err:  # one broken job must not end the others; the reason goes in the log
            effect = f"{FAILED}{err}"
        log.add(self.mine, "agent", task.plan, effect=effect, of=number, touches=touched)
        if beyond := audit.gap(task.touches, touched):
            choose(self.mine, HELD, f"The plan in row {number} did not say it would change {', '.join(beyond)}. The agent does nothing until you have looked.")
            raise Gap(setting(self.mine, HELD))
        return effect

    def run(self, tasks):
        """Do each job that is not done yet. One that failed today waits for tomorrow. Returns [(plan, effect)]."""
        out, today = [], self.clock().date().isoformat()
        for task in tasks:
            failed = self.mine.execute("SELECT 1 FROM event p JOIN event e ON e.of = p.number WHERE p.task = ? AND e.effect LIKE ? AND date(e.time, 'localtime') = ?",
                                       (task.note(), FAILED + "%", today)).fetchone()
            if not task.done() and (self.asked or not failed):
                out.append((task.plan, self.one(task)))
        return out
