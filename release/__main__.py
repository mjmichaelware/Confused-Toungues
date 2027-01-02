"""One command for the whole release, in an order that cannot be changed: check, pack, publish, note.

python3 -m release                                       say what still stands in the way, and do nothing
python3 -m release REMOTE SITE_BRANCH DATA_BRANCH        do all of it
"""

import contextlib
import shutil
import sys
import tempfile
import time
from pathlib import Path

from release import checklist, data_release, site_release, tested, version
from src.data import fetch, number
from src.data.store import connect

NOTES = tested.ROOT / "RELEASES.md"


def standing(root=tested.ROOT):
    """Everything in the way, each in a line. Empty means the door may open."""
    if not tested.passed(root):
        yield "The tests have not passed on these very files. Run: python3 -m tests"
    if (here := number.read(fetch.home() / "links")) != version.DATA:
        yield f"The data here is {here or 'not numbered'}, and this program goes with {version.DATA}."
    for what in checklist.unsigned(root / "release" / "checklist.md"):
        yield f"Waits for a person: {what}"


def note(tag, parcels, at=NOTES):
    """One line for each release. It is committed by hand, after the release, with the day's other papers."""
    if not at.exists():
        at.write_text("# Releases\n\n| Day | Program | Data | Site | Parcels |\n| --- | --- | --- | --- | --- |\n", encoding="utf-8")
    with open(at, "a", encoding="utf-8") as out:
        out.write(f"| {time.strftime('%Y-%m-%d', time.gmtime())} | {version.CODE} | {version.DATA} | {tag} | {parcels} |\n")


def release(remote, site, data, say=print):
    """Stops at the first step that fails, and a step that failed has changed nothing that strangers see."""
    for line in standing():
        raise site_release.Refused(line)
    with tempfile.TemporaryDirectory(dir=fetch.home()) as room, contextlib.closing(connect(readonly=True)) as db:
        size, parcels = data_release.pack(Path(room) / "pack", db, fetch.home() / "links")
        say(f"Packed: {parcels} parcels, {size / 1e6:,.0f} MB.")
        site_release.out(remote, data, make=lambda to: (shutil.copytree(Path(room) / "pack", to) and parcels, size, []), say=say, kind="data")
        tag = site_release.out(remote, site, say=say)
    note(tag, parcels)
    say("Written down in RELEASES.md.")
    return tag


def main(words):
    if not words:
        left = list(standing())
        print("\n".join(left) if left else "Nothing stands in the way.")
        return 1 if left else 0
    if len(words) != 3:
        print(__doc__)
        return 2
    try:
        release(*words)
    except (site_release.Refused, OSError, ValueError) as err:
        print(f"Not released. {err}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
