"""Draw the whole square of verse pairs from the measured links. Both axes are the Bible in order; light is bits; chance is dark."""
from pathlib import Path
import numpy as np
from PIL import Image, ImageFilter
import linking
from corpus import BOOKS, verses
from evidence import greek_verse_sets
from linkpages import across
from texts import NT, greek_verses
from translation import GREEK_SMALL, NUMERALS

OUT = Path(__file__).resolve().parent.parent / "book" / "figures"
FLOOR = 30.0


def order():
    old, new = [r for r, _ in verses()], list(greek_verses())
    return old, new, {r: i for i, r in enumerate(old + new)}


def points():
    """(x, y, bits) for every pair at or above the floor, both Testaments, one triangle."""
    old, new, at = order()
    k, c, s = linking.score(linking.sets())
    keep = (c >= 2) & (s >= FLOOR)
    n = len(old)
    xs, ys, bs = [k[keep] // n], [k[keep] % n], [s[keep]]
    rows = [(at[a], at[q], b) for b, a, q, _ in across() if b >= 35 and a in at and q in at]
    small = {int(x) for x in GREEK_SMALL | NUMERALS if x}
    sets = greek_verse_sets()
    ss = [set(sets.get(r, ())) - small for r in new]
    k, c, s = linking.score(ss)
    keep, m = (c >= 2) & (s >= FLOOR), len(new)
    for a, b, c in ((np.array([r[i] for r in rows]) for i in range(3)), (k[keep] // m + n, k[keep] % m + n, s[keep])):
        xs.append(a), ys.append(b), bs.append(c)
    return np.concatenate(xs).astype(int), np.concatenate(ys).astype(int), np.concatenate(bs).astype(float), n + m


def draw(box=None, side=1300, dot=2, name="square.png"):
    x, y, b, n = points()
    x, y, b = np.concatenate([x, y]), np.concatenate([y, x]), np.concatenate([b, b])
    x0, x1, y0, y1 = box or (0, n, 0, n)
    k = (x >= x0) & (x < x1) & (y >= y0) & (y < y1)
    x, y, b = x[k], y[k], b[k]
    w, h = side, round(side * (y1 - y0) / (x1 - x0))
    img = np.zeros((h, w))
    px, py = ((x - x0) * w // (x1 - x0)).astype(int), ((y - y0) * h // (y1 - y0)).astype(int)
    for dx in range(dot):
        for dy in range(dot):  # the strongest pair wins the dot, never the mean
            np.maximum.at(img, (np.minimum(py + dy, h - 1), np.minimum(px + dx, w - 1)), b)
    v = np.clip((img - FLOOR + 8) / 70, 0, 1) ** .6 * (img > 0)
    glow = np.asarray(Image.fromarray((v * 255).astype("uint8")).filter(ImageFilter.GaussianBlur(side / 260)), float) / 255
    t = np.clip(v + .9 * glow, 0, 1)[..., None]
    dark, gold, light = (np.array(c, float) for c in ((18, 16, 14), (200, 162, 74), (255, 240, 205)))
    rgb = np.where(t < .7, dark + (gold - dark) * t / .7, gold + (light - gold) * (t - .7) / .3)
    OUT.mkdir(exist_ok=True)
    Image.fromarray(rgb.astype("uint8")).save(OUT / name, optimize=True)
    return len(b) // (1 if box else 2), n


def edges():
    """Book -> first and last place on the axis, as shares of the whole."""
    old, new, _ = order()
    al, out = old + new, {}
    for i, r in enumerate(al):
        b = r.split(".")[0]
        out[b] = (out.get(b, (i,))[0], i + 1)
    return {b: (a / len(al), z / len(al)) for b, (a, z) in out.items()}


def close_up():
    e, n = edges(), len(order()[2])
    f = lambda b: [round(v * n) for v in e[b]]
    return draw((*f("Ezek"), *f("Rev")), 1400, 9, "ezekiel_revelation.png")


if __name__ == "__main__":
    print(draw(), close_up())
