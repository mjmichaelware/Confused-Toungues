"""The finished data in parcels, one for each book of the Bible, so that no phone has to build it.

python3 -m release.data_release pack FOLDER     writes the parcels
python3 -m release.data_release take PLACE      fills an empty home from a folder or a web address

Each parcel is checked against the list before a row of it is read, and at the end the whole is checked against the number this program was made for.
"""

import collections
import concurrent.futures
import contextlib
import gzip
import hashlib
import json
import shutil
import sys
import tempfile
import urllib.request
from pathlib import Path

from release import version
from src.data import fetch, number
from src.data.__main__ import check_room
from src.data.load_all import fill_search
from src.data.store import book_path, connect, writing

LIST, LINKS, LARGEST = "list.json", "links-", 25_000_000  # bytes in one parcel; every free host takes files of this size
WHERE = ("verse", "verse_a", "book", "id")  # the first of these columns a table has says which book a row belongs to


def _book(columns, row, books):
    at = next((columns.index(name) for name in WHERE if name in columns), None)
    found = str(row[at]).split(".")[0] if at is not None else ""
    return found if found in books else "rest"


def pack(out, db, folder):
    """Write every parcel and then the list of them. The same data gives the same bytes."""
    out = Path(out)
    (out / "parcels").mkdir(parents=True)
    books, parcels = {r[0] for r in db.execute("SELECT DISTINCT book FROM verse")}, collections.defaultdict(dict)
    for name, columns, key in number.tables(db):
        for row in db.execute(f"SELECT {', '.join(columns)} FROM {name} ORDER BY {', '.join(key)}"):
            parcels[_book(columns, row, books)].setdefault(name, []).append(tuple(row))
    made = {f"{book}.json.gz": json.dumps(tables, ensure_ascii=False, separators=(",", ":")).encode() for book, tables in parcels.items()}
    made |= {f"{LINKS}{at.name}.gz": at.read_bytes() for at in sorted(Path(folder).iterdir())}
    held = {}
    with concurrent.futures.ThreadPoolExecutor() as pool:
        packed = dict(zip(made, pool.map(lambda body: gzip.compress(body, 7, mtime=0), made.values()), strict=True))
    for name, body in sorted(packed.items()):
        if len(body) > LARGEST:
            raise ValueError(f"{name} is {len(body):,} bytes, more than a free host takes.")
        (out / "parcels" / name).write_bytes(body)
        held[name] = {"bytes": len(body), "sha256": hashlib.sha256(body).hexdigest()}
    (out / LIST).write_text(json.dumps({"code": version.CODE, "data": number.read(folder), "parcels": held}, indent=1), encoding="utf-8")
    return sum(row["bytes"] for row in held.values()), len(held)


def _get(place, name, to):
    """One file from a folder or from the web"""
    if "://" in str(place):
        with urllib.request.urlopen(urllib.request.Request(f"{str(place).rstrip('/')}/{name}", headers={"User-Agent": "hebrew-book"}), timeout=60) as answer, open(to, "wb") as out:
            shutil.copyfileobj(answer, out)
    else:
        shutil.copyfile(Path(place) / name, to)
    return to


def _parcel(place, name, row, room):
    if Path(name).name != name or not name.endswith(".gz"):
        raise fetch.HashMismatch(f"{name} is no name for a parcel")
    at = _get(place, f"parcels/{name}", room / name)
    fetch.check(at, row["sha256"], name)
    return at


def take(place, say=print, wanted=version.DATA):
    """Fill the home from the parcels. What was there stays until all of it has come and is right."""
    home = fetch.home()
    check_room(home)
    with tempfile.TemporaryDirectory(dir=home) as room:
        room = Path(room)
        told = json.loads(_get(place, LIST, room / "told").read_text(encoding="utf-8"))
        if told["data"] != wanted:
            raise fetch.HashMismatch(f"These parcels hold data {told['data']}, and this program goes with data {wanted}. Bring the program up to date, or build the book with: hebrew load")
        say(f"Getting {len(told['parcels'])} parcels, {sum(row['bytes'] for row in told['parcels'].values()) / 1e6:,.0f} MB.")
        with concurrent.futures.ThreadPoolExecutor(4) as pool:
            parcels = list(pool.map(lambda item: _parcel(place, *item, room), told["parcels"].items()))
        links = room / "links"
        links.mkdir()
        with contextlib.closing(connect(room / "book.db")) as db:
            db.execute("PRAGMA foreign_keys = OFF")  # the books come in any order, and the number at the end proves every row
            with writing(db):
                known = {name: len(columns) for name, columns, _ in number.tables(db)}
                for at in parcels:
                    with gzip.open(at) as body:
                        if at.name.startswith(LINKS):
                            (links / at.name.removeprefix(LINKS).removesuffix(".gz")).write_bytes(body.read())
                            continue
                        for name, rows in json.load(body).items():
                            db.executemany(f"INSERT OR REPLACE INTO {name} VALUES ({','.join('?' * known[name])})", rows)
                fill_search(db)
            found = number.count(db, links)
            if found != wanted:
                raise fetch.HashMismatch(f"The data came out as {found} and not as {wanted}")
            db.execute("PRAGMA wal_checkpoint(TRUNCATE)")
            db.execute("PRAGMA optimize")
        (room / "book.db").replace(book_path())
        for old in ("-wal", "-shm"):
            book_path().with_name(book_path().name + old).unlink(missing_ok=True)
        shutil.rmtree(home / "links", ignore_errors=True)
        links.rename(home / "links")
    return found


def main(words):
    try:
        if len(words) == 2 and words[0] == "pack":
            if Path(words[1]).exists():
                print(f"{words[1]} is there already. Name a new folder.")
                return 1
            with contextlib.closing(connect(readonly=True)) as db:
                size, many = pack(words[1], db, fetch.home() / "links")
            print(f"{many} parcels, {size / 1e6:,.0f} MB, data {number.read(fetch.home() / 'links')}.")
            return 0
        if len(words) == 2 and words[0] == "take":
            print(f"The book is here, data {take(words[1])}.")
            return 0
    except (OSError, ValueError, KeyError, fetch.HashMismatch) as err:
        print(f"Stopped, and nothing was changed. {err}", file=sys.stderr)
        return 1
    print(__doc__)
    return 2


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
