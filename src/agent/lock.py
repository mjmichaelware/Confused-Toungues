"""One writer. A dead process does not keep the lock."""

import os
from pathlib import Path


class LockBusy(Exception):
    pass


def _alive(pid):
    if pid <= 0:
        return False
    try:
        os.kill(pid, 0)
    except ProcessLookupError:
        return False
    except PermissionError:
        return True
    return True


class Lock:
    def __init__(self, path):
        self.path = Path(path)

    def acquire(self):
        if self.path.exists():
            try:
                pid = int(self.path.read_text(encoding="utf-8").strip() or "0")
            except ValueError:
                pid = 0
            if _alive(pid):
                raise LockBusy(f"a writer is already running ({pid})")
            self.path.unlink()
        self.path.write_text(str(os.getpid()), encoding="utf-8")
        return self

    def release(self):
        if self.path.exists() and self.path.read_text(encoding="utf-8").strip() == str(os.getpid()):
            self.path.unlink()
