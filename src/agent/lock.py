"""One writer. The phone itself holds the lock, so a program that was killed cannot leave it behind."""

import contextlib
import fcntl
import os
import time

TICK = .05


class Taken(Exception):
    """Another agent is at work. program is its number."""

    def __init__(self, program):
        super().__init__(f"The agent is already at work, as program {program}.")
        self.program = program


@contextlib.contextmanager
def only_one(folder, name="agent", longest=0, look=lambda: None):
    """Hold the lock of that name. When another holds it, wait up to longest seconds; look is called while waiting, and may raise."""
    folder.mkdir(parents=True, exist_ok=True)
    until = time.monotonic() + longest
    with open(folder / f"{name}.lock", "a+", encoding="ascii") as file:
        while True:
            try:
                fcntl.flock(file, fcntl.LOCK_EX | fcntl.LOCK_NB)
                break
            except OSError as err:
                if time.monotonic() > until:
                    file.seek(0)
                    raise Taken(int(file.read().strip() or 0)) from err
            look()
            time.sleep(TICK)
        file.truncate(0)
        file.write(str(os.getpid()))
        file.flush()
        yield file


def holder(folder, name="agent"):
    """The number of the program that holds the lock now, or None. A number left by a program that has died is not believed."""
    try:
        with open(folder / f"{name}.lock", encoding="ascii") as file:
            try:
                fcntl.flock(file, fcntl.LOCK_SH | fcntl.LOCK_NB)
            except OSError:
                return int(file.read().strip() or 0)
    except FileNotFoundError:
        pass
    return None
