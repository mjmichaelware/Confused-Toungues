"""What it said it would change, beside what it changed. In a program nothing stands between the two, so any gap is a fault."""

import json

EXEMPT = ("sources", "links", "links.new", "links.old")  # folders the two building commands own; the agent's jobs are watched everywhere else
LIVE = ("book.db", "mine.db", "agent.", "stop", "server.", "start.", "work.")  # files that other programs of the book write at any time


def files(folder):
    """{path: (size, time)} for every file the agent could have touched."""
    out = {}
    for at in folder.iterdir() if folder.exists() else ():
        if at.name in EXEMPT or at.name.startswith(LIVE):
            continue
        for file in (at.rglob("*") if at.is_dir() else (at,)):
            if file.is_file():
                out[str(file.relative_to(folder))] = (file.stat().st_size, file.stat().st_mtime_ns)
    return out


def changed(before, after):
    """{'file:copies', ...}: the top folder of every file that came, went or changed."""
    return {"file:" + path.split("/")[0] for path in before.keys() | after.keys() if before.get(path) != after.get(path)}


def gap(planned, touched):
    """What was changed and not planned."""
    return sorted(set(touched) - set(planned))


def gaps(mine):
    """[(row, what)] through the whole log: every effect that went beyond its plan."""
    rows = mine.execute("SELECT p.number, p.touches AS planned, e.touches AS touched FROM event e JOIN event p ON p.number = e.of ORDER BY p.number")
    return [(r["number"], beyond) for r in rows if (beyond := gap(json.loads(r["planned"]), json.loads(r["touched"])))]
