"""Which exact state of these files the tests have passed on. One changed letter and it is a new state that nobody has tested."""

import hashlib
import json
import subprocess
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def state(root=ROOT):
    """One number for every file here that git keeps or would keep"""
    names = subprocess.run(["git", "ls-files", "-z", "--cached", "--others", "--exclude-standard"], cwd=root, capture_output=True, check=True).stdout.decode().split("\0")
    whole = hashlib.sha256()
    for name in sorted(set(filter(None, names))):
        at = Path(root) / name
        whole.update(name.encode() + b"\0" + (hashlib.sha256(at.read_bytes()).digest() if at.is_file() else b"gone"))
    return whole.hexdigest()


def _paper(root):
    """Inside .git, so that it is never published and never taken for a file of the book"""
    return Path(subprocess.run(["git", "rev-parse", "--absolute-git-dir"], cwd=root, capture_output=True, text=True, check=True).stdout.strip()) / "hebrew-book-tested.json"


def write(was, tests, root=ROOT):
    """was: the state before the tests began. A file changed while they ran was not tested, so then nothing is written."""
    if state(root) == was:
        _paper(root).write_text(json.dumps({"state": was, "tests": tests, "at": time.strftime("%Y-%m-%d %H:%M", time.gmtime())}), encoding="utf-8")


def passed(root=ROOT):
    """What was written for this very state, or None"""
    try:
        said = json.loads(_paper(root).read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return None
    return said if said["state"] == state(root) else None
