"""Which pairs come next: the ones whose day has come, then a few new ones. Never two of a kind in a row, because telling kinds apart is part of the work."""

import collections

from src.learn import met, self_test

SIZE, NEW, SAME = 12, 4, 2  # pairs in a sitting, new ones among them, new ones of one kind


def _rows(db, keys):
    found = {r["key"]: r for r in db.execute(f"SELECT * FROM contrast WHERE key IN ({','.join('?' * len(keys))})", list(keys))}
    return [found[k] for k in keys if k in found]


def fresh(db, mine, many):
    """New pairs whose lesson is done, the hand-chosen ones first."""
    if many < 1:
        return []
    done, seen, count, out = met.lessons(mine), met.names(mine, "pair"), collections.Counter(), []
    for row in db.execute(f"SELECT * FROM contrast WHERE lesson IN ({','.join('?' * len(done))}) ORDER BY place", sorted(done)):
        if row["key"] not in seen and count[row["kind"]] < SAME:
            count[row["kind"]] += 1
            out.append(row)
            if len(out) == many:
                break
    return out


def mixed(rows):
    """The rows in an order where no kind follows itself. What cannot be placed is left for the next sitting."""
    piles, out = collections.defaultdict(list), []
    for row in rows:
        piles[row["kind"]].append(row)
    while True:
        last = out[-1]["kind"] if out else None
        choice = [kind for kind in piles if piles[kind] and kind != last]
        if not choice:
            return out
        out.append(piles[max(choice, key=lambda kind: len(piles[kind]))].pop(0))


def sitting(db, mine, today):
    """[(pair, way)] for one sitting. While the person is trying out the method, half of the pairs come one kind at a time."""
    due = _rows(db, met.waiting(mine, "pair", today))
    rows = due + fresh(db, mine, min(NEW, SIZE - min(len(due), SIZE)))
    apart = [r for r in rows if self_test.way(mine, r["key"]) == "apart"]
    out = mixed([r for r in rows if r not in apart])[:SIZE - len(apart[:SIZE // 2])]
    return [(r, "mixed") for r in out] + [(r, "apart") for r in sorted(apart[:SIZE - len(out)], key=lambda r: r["kind"])]
