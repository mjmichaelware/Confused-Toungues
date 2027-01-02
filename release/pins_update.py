"""The sources get better. This tries a newer one in a room of its own and shows which counts move. Nothing in the book changes.

python3 -m release.pins_update try REPOSITORY COMMIT      fetch it, build a whole second book from it, and compare
python3 -m release.pins_update yes REPOSITORY COMMIT      write the new pins, after a yes to each number that moved
"""

import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

from release import version
from src.data import fetch, number

ROOT = Path(__file__).resolve().parents[1]
PINS, TRIED = ROOT / "src" / "data" / "pins.json", "tried.json"
COMMIT = re.compile(r"[0-9a-f]{40}")


def counts(home):
    """Every number a build tells, by its path: what was counted while loading, and what the links came to"""
    def walk(at, held):
        if isinstance(held, dict):
            for name, inside in held.items():
                yield from walk(f"{at} / {name}", inside)
        elif isinstance(held, (int, float)) and not isinstance(held, bool):
            yield at, round(held, 2)

    told = {name: json.loads(at.read_text(encoding="utf-8")) for name, at in (("text", Path(home) / "counts.json"), ("links", Path(home) / "links" / "numbers.json"))}
    return dict(walk("text", told["text"])) | {at: n for at, n in walk("links", told["links"]) if at.split(" / ")[1] in ("lines", "stored", "runs", "chapters", "near_words")}


def moved(old, new):
    """[(what, before, now)], with None where one of them has no such number"""
    return [(name, old.get(name), new.get(name)) for name in dict.fromkeys([*old, *new]) if old.get(name) != new.get(name)]


def pinned(rows, repository, commit, room):
    """The pins with that repository at another commit, its files fetched and measured. A file that is gone stops it."""
    if repository not in {row["repository"] for row in rows}:
        raise ValueError(f"{repository} is not one of the sources.")
    if not COMMIT.fullmatch(commit):
        raise ValueError("Give the whole commit, forty letters and numbers.")
    out = []
    for row in rows:
        row = dict(row)
        if row["repository"] == repository:
            row["commit"] = commit
            at = fetch.bring(row, room)
            row |= {"bytes": at.stat().st_size, "sha256": fetch.digest(at)}
        out.append(row)
    return out


def _build(home, pins):
    """The whole book, made from these pins by programs of their own"""
    around = os.environ | {"HEBREW_BOOK_HOME": str(home), "HEBREW_BOOK_PINS": str(pins)}
    for program in ("src.data", "src.link"):
        done = subprocess.run([sys.executable, "-m", program], cwd=ROOT, env=around, capture_output=True, text=True, check=False)
        if done.returncode:
            raise ValueError(f"The book could not be built from it. {(done.stderr or done.stdout).strip().splitlines()[-1]}")


def attempt(repository, commit, build=_build, say=print):
    """Make the second book and compare. Leaves one paper behind: what was tried and which numbers moved."""
    home = fetch.home()
    with tempfile.TemporaryDirectory(dir=home) as room:
        room = Path(room)
        shutil.copytree(home / "sources", room / "sources", copy_function=os.link)
        new = pinned(json.loads(PINS.read_text(encoding="utf-8")), repository, commit, room / "sources")
        (room / "pins.json").write_text(json.dumps(new, indent=1, ensure_ascii=False) + "\n", encoding="utf-8")
        build(room, room / "pins.json")
        found = {"repository": repository, "commit": commit, "pins": new, "data": number.read(room / "links"), "moved": moved(counts(home), counts(room))}
    (home / TRIED).write_text(json.dumps(found, ensure_ascii=False), encoding="utf-8")
    for name, was, now in found["moved"]:
        say(f"{name}: {was} -> {now}")
    say(f"{len(found['moved'])} numbers move. Nothing was changed.")
    return found


def accept(repository, commit, ask=input, say=print, pins=PINS, edition=Path(version.__file__)):
    """Write the new pins only after a yes to each number. One no, and nothing is written."""
    try:
        found = json.loads((fetch.home() / TRIED).read_text(encoding="utf-8"))
    except OSError:
        found = {}
    if (found.get("repository"), found.get("commit")) != (repository, commit):
        raise ValueError("Try this one first, and look at what moves.")
    for name, was, now in found["moved"]:
        if ask(f"{name} was {was} and would be {now}. Is that right? Type yes or no: ").strip().lower() != "yes":
            say("Nothing was changed.")
            return False
    pins.write_text(json.dumps(found["pins"], indent=1, ensure_ascii=False) + "\n", encoding="utf-8")
    edition.write_text(re.sub(r'(?m)^DATA = "\w+"', f'DATA = "{found["data"]}"', edition.read_text(encoding="utf-8")), encoding="utf-8")
    say("The pins are changed, and the number of the data. Now build the book again, and mend by hand every page that names one of these numbers: python3 -m tests says which.")
    return True


def main(words):
    does = {"try": attempt, "yes": accept}
    if len(words) != 3 or words[0] not in does:
        print(__doc__)
        return 2
    try:
        return 0 if does[words[0]](*words[1:]) else 1
    except (OSError, ValueError, fetch.HashMismatch) as err:
        print(f"Stopped, and nothing was changed. {err}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
