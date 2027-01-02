"""Download each pinned file once, and refuse any file whose bytes are not the ones named in pins.json."""

import concurrent.futures
import functools
import gzip
import hashlib
import io
import json
import os
import time
import urllib.error
import urllib.request
from pathlib import Path

PINS = json.loads(Path(os.environ.get("HEBREW_BOOK_PINS") or Path(__file__).with_name("pins.json")).read_text(encoding="utf-8"))  # another list only to try newer sources: release/pins_update.py
HOST, LARGE_HOST = "https://raw.githubusercontent.com", "https://media.githubusercontent.com/media"
CHUNK = 1 << 20


class ShortFile(Exception):
    """The download ended early."""


class HashMismatch(Exception):
    """The bytes are not the ones this book was measured on."""


def home():
    """The one folder everything lives in. Never shared storage: other apps break its locks."""
    return Path(os.environ.get("HEBREW_BOOK_HOME") or Path.home() / "hebrew-book")


def pin(path):
    """The pin for a file, by its path inside its own repository."""
    return next(row for row in PINS if row["path"] == path)


def place(row, root=None):
    return Path(root or home() / "sources") / row["repository"].split("/")[1] / row["path"]


def address(row):
    host = LARGE_HOST if row.get("large") else HOST
    return f"{host}/{row['repository']}/{row['commit']}/{row['path']}"


def commit_download(part, dest, expected):
    """Rename only when the size is the size that was promised. A short file never gets its final name."""
    got = part.stat().st_size if part.exists() else -1
    if got != expected:
        part.unlink(missing_ok=True)
        raise ShortFile(f"{dest.name}: {got:,} of {expected:,} bytes")
    part.replace(dest)


def _stream(row, dest, url=None):
    """The bytes of one file, under a temporary name"""
    dest.parent.mkdir(parents=True, exist_ok=True)
    part = dest.with_name(dest.name + ".part")
    ask = urllib.request.Request(url or address(row), headers={"Accept-Encoding": "gzip", "User-Agent": "hebrew-book"})
    with urllib.request.urlopen(ask, timeout=60) as answer, open(part, "wb") as out:
        body = gzip.GzipFile(fileobj=answer) if answer.headers.get("Content-Encoding") == "gzip" else answer
        try:
            while block := body.read(CHUNK):
                out.write(block)
        except EOFError:
            pass  # cut off inside the packed stream; the size test that follows says so
    return part


def download(row, root=None, url=None):
    """One file: to a temporary name, size, hash, then its real name."""
    dest = place(row, root)
    part = _stream(row, dest, url)
    if part.stat().st_size == row["bytes"]:
        check(part, row["sha256"], dest.name)
    commit_download(part, dest, row["bytes"])
    return dest


def bring(row, root):
    """A file whose bytes nobody has measured yet. It takes the place of the old one under root, and never writes into it, since that may be shared."""
    dest = place(row, root)
    part = _stream(row, dest)
    digest(part)
    part.replace(dest)
    return dest


def digest(path, name=None):
    """Hash a file in pieces, so that an 84 MB table never sits in memory."""
    whole = hashlib.sha256()
    with open(path, "rb") as handle:
        first = handle.read(64)
        if first.startswith(b"version https://git-lfs"):
            raise HashMismatch(f"{name or Path(path).name} is a pointer to the file, not the file")
        whole.update(first)
        while block := handle.read(CHUNK):
            whole.update(block)
    return whole.hexdigest()


def check(path, expected, name=None):
    if digest(path, name) != expected:
        raise HashMismatch(f"{name or Path(path).name} is not the file this book was measured on")


def have(row, root=None):
    """True when the file is here, whole and right."""
    dest = place(row, root)
    if not dest.exists() or dest.stat().st_size != row["bytes"]:
        return False
    try:
        check(dest, row["sha256"])
    except HashMismatch:
        return False
    return True


def fetch_one(row, root=None, tries=4):
    if have(row, root):
        return "here"
    for turn in range(tries):
        try:
            download(row, root)
            return "fetched"
        except (urllib.error.URLError, ShortFile, OSError) as err:
            if turn == tries - 1:
                raise SystemExit(f"Could not download {row['path']}: {err}. Check the connection and run the same command again; finished files are kept.")
            time.sleep(2 ** turn)


def fetch_all(say=print, root=None, rows=PINS):
    """Every pinned file, four at a time. Running it again picks up where it stopped."""
    total, done = sum(row["bytes"] for row in rows), 0
    with concurrent.futures.ThreadPoolExecutor(4) as pool:
        jobs = {pool.submit(fetch_one, row, root): row for row in rows}
        for job in concurrent.futures.as_completed(jobs):
            row, how = jobs[job], job.result()
            done += row["bytes"]
            say(f"{100 * done // total:3d}%  {how:7s}  {row['path']}")
    return done


@functools.cache
def checked(path):
    """Where a pinned file is, after its hash has been checked once in this run."""
    row = pin(path)
    dest = place(row)
    if not dest.exists():
        raise SystemExit(f"{path} is not here yet. Run: python3 -m src.data")
    check(dest, row["sha256"], row["path"])
    return dest


def opened(path):
    """A pinned text file, ready to read line by line."""
    return io.open(checked(path), encoding="utf-8", newline="")
