"""Read the build atoms, prove the graph, and print each one in full with its callers worked out."""
import collections, functools, posixpath
from pathlib import Path
from parts import fill

SRC = Path(__file__).resolve().parent.parent / "book" / "atoms"
ORDER = "S X B C T K G P A V E Q R".split()
FIELDS = "id title path lines needs research build watch done".split()


@functools.cache
def load():
    """({track: (name, folder)}, [atom])"""
    tracks, out = {}, []
    for t in ORDER:
        for i, line in enumerate((SRC / f"{t}.txt").read_text().splitlines(), 1):
            if line.startswith("@ "):
                k, name, folder = (x.strip() for x in line[2:].split("|"))
                tracks[k] = (name, folder)
            elif line.strip():
                f = [x.strip() for x in line.split(" | ")]
                if len(f) != len(FIELDS):
                    raise ValueError(f"{t}.txt:{i} has {len(f)} fields, not {len(FIELDS)}")
                a = dict(zip(FIELDS, f), track=t, at=f"{t}.txt:{i}")
                a["start"] = "*" in a["needs"].split()
                a["needs"] = [x for x in a["needs"].split() if x not in "-*"]
                a["lines"] = int(a["lines"])
                a["path"] = posixpath.normpath(posixpath.join(tracks[t][1], a["path"]))
                out.append(a)
    return tracks, out


def callers():
    c = collections.defaultdict(list)
    for a in load()[1]:
        for n in a["needs"]:
            c[n].append(a["id"])
    return c


def levels():
    """Atom -> the step at which it can be built. Raises on a loop."""
    need = {a["id"]: set(a["needs"]) for a in load()[1]}
    out, k = {}, 1
    while len(out) < len(need):
        now = [i for i in need if i not in out and need[i] <= out.keys()]
        if not now:
            raise ValueError("loop among " + " ".join(sorted(set(need) - set(out))))
        out.update(dict.fromkeys(now, k))
        k += 1
    return out


def problems():
    _, at = load()
    ids, bad, size = collections.Counter(a["id"] for a in at), [], collections.Counter()
    call = callers()
    for a in at:
        if ids[a["id"]] > 1:
            bad.append(f"{a['at']}: {a['id']} is used twice")
        bad += [f"{a['at']}: {a['id']} needs {n}, which does not exist" for n in a["needs"] if n not in ids]
        if not a["start"] and not call[a["id"]]:
            bad.append(f"{a['at']}: nothing calls {a['id']} {a['title']}")
        size[a["path"]] += a["lines"]
    bad += [f"{p} is planned at {n} lines" for p, n in size.items() if n > 500]
    names = collections.Counter(a["title"] for a in at)
    bad += [f"two atoms are called {t}" for t, n in names.items() if n > 1]
    if not bad:
        levels()
    return bad


def render():
    tracks, at = load()
    call, lv, out, now, bad = callers(), levels(), [], None, []
    size = collections.Counter()
    for a in at:
        size[a["path"]] += a["lines"]
    out.append("## The plan in numbers")
    out.append(f"ATOMS: {len(at)} in {len(tracks)} tracks; {len(size)} files; about {sum(size.values()):,} lines; longest file {max(size.values())} lines; {max(lv.values())} steps from first to last")
    for k in range(1, max(lv.values()) + 1):
        out.append(f"STEP {k}: " + " ".join(i for i in lv if lv[i] == k))
    for a in at:
        if a["track"] != now:
            now = a["track"]
            n = [x for x in at if x["track"] == now]
            out.append(f"## Track {now}: {tracks[now][0]}")
            out.append(f"FOLDER: {tracks[now][1]}; {len(n)} atoms; about {sum(x['lines'] for x in n):,} lines")
        f = lambda s: fill(s, a["at"], bad)
        out += [f"#### {a['id']} {a['title']}", f"PATH: {a['path']}; about {a['lines']} lines; step {lv[a['id']]}",
                "NEEDS: " + (" ".join(a["needs"]) or "nothing") + "; CALLED BY: " + (" ".join(call[a["id"]]) or "a person") + (" and a person" if a["start"] and call[a["id"]] else ""),
                "WHY: " + f(a["research"]), "BUILD: " + f(a["build"]), "WATCH FOR: " + f(a["watch"]), "DONE WHEN: " + f(a["done"])]
    return out, bad


if __name__ == "__main__":
    bad = problems()
    print("\n".join(bad) or "the graph holds")
    if not bad:
        r, b = render()
        print(len(" ".join(r).split()), "words", b)
        print("\n".join(r[:3] + r[-16:]))
