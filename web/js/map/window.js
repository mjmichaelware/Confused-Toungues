// Which part of the square is in view, and every way to move it. The flat map and the land look through the same window, so changing from one to the other keeps your place.

import { glide } from "../motion.js";

const CLOSEST = 26; // the widest a verse gets, in points

/** start: {x, y, by}: the first place on each side, and how wide one place is. changed is called after every move. */
export function pane(places, start, changed) {
  const at = { x: 0, y: 0, by: 0, long: 0, ...start };
  let stop = () => null;
  const home = () => at.long / places.total, size = () => at.long / at.by, whole = () => at.by <= home() * 1.001;

  function keepIn() {
    at.by = Math.min(CLOSEST, Math.max(home(), at.by || home()));
    for (const k of ["x", "y"]) at[k] = Math.min(Math.max(0, at[k]), Math.max(0, places.total - size()));
    changed();
  }

  /** Closer or farther, holding still the point under px, py. */
  function zoom(times, px = at.long / 2, py = at.long / 2) {
    const x = at.x + px / at.by, y = at.y + py / at.by;
    at.by = Math.min(CLOSEST, Math.max(home(), at.by * times));
    at.x = x - px / at.by;
    at.y = y - py / at.by;
    keepIn();
  }

  /** Travel to another window: first out as far as both ends need, so that nobody loses the way. */
  function travel(to) {
    const from = { x: at.x + size() / 2, y: at.y + size() / 2, by: at.by }, end = { x: to.x + at.long / to.by / 2, y: to.y + at.long / to.by / 2, by: to.by };
    const apart = Math.hypot(end.x - from.x, end.y - from.y), out = Math.max(home(), Math.min(from.by, end.by, apart ? (at.long * 0.7) / apart : Infinity));
    stop();
    stop = glide(700, (t) => {
      at.by = t < 0.5 ? from.by * (out / from.by) ** (2 * t) : out * (end.by / out) ** (2 * t - 1);
      at.x = from.x + (end.x - from.x) * t - size() / 2;
      at.y = from.y + (end.y - from.y) * t - size() / 2;
      keepIn();
    });
  }

  return {
    at, whole, zoom,
    /** All of it, while the picture has no size, as behind a table. */
    now: () => (at.long ? { x: at.x, y: at.y, size: size(), total: places.total } : { x: 0, y: 0, size: places.total, total: places.total }),
    kept: () => ({ x: at.x, y: at.y, by: at.by }),
    stop: () => stop(),
    back: () => travel({ x: 0, y: 0, by: home() }),
    show: ({ a, b }, by = 4) => travel({ x: a - at.long / by / 2, y: b - at.long / by / 2, by }),
    closer: (px, py) => { let done = 1; glide(250, (t) => { zoom(1.8 ** t / done, px, py); done = 1.8 ** t; }); },
    farther: () => { let done = 1; glide(250, (t) => { zoom(1.8 ** -t / done); done = 1.8 ** -t; }); },
    /** By fifths of the window. */
    step: (x, y) => () => { at.x += (x * size()) / 5; at.y += (y * size()) / 5; keepIn(); },
    slide(x, y) { at.x -= x / at.by; at.y -= y / at.by; keepIn(); },
    resize(long) { if (at.long) at.by *= long / at.long; at.long = long; keepIn(); },
  };
}

/** One finger drags, two fingers pinch and carry, a tap is a tap. Every distance is in points of the picture. */
export function fingers(el, { down, drag, pinch, tap, twice }) {
  const held = new Map(), at = (event) => { const box = el.getBoundingClientRect(); return [event.clientX - box.left, event.clientY - box.top]; };
  let moved = 0, last = { time: 0 };
  el.addEventListener("pointerdown", (event) => { down?.(); el.setPointerCapture(event.pointerId); held.set(event.pointerId, at(event)); if (held.size === 1) moved = 0; });
  el.addEventListener("pointermove", (event) => {
    if (!held.has(event.pointerId)) return;
    const now = at(event), before = held.get(event.pointerId), [other] = [...held].filter(([id]) => id !== event.pointerId).map(([, p]) => p);
    moved += Math.hypot(now[0] - before[0], now[1] - before[1]);
    held.set(event.pointerId, now);
    if (!other) { drag(now[0] - before[0], now[1] - before[1]); return; }
    const wide = (p) => Math.max(12, Math.hypot(p[0] - other[0], p[1] - other[1])), center = (p) => [(p[0] + other[0]) / 2, (p[1] + other[1]) / 2], [c, d] = [center(now), center(before)];
    pinch(wide(now) / wide(before), c, [c[0] - d[0], c[1] - d[1]]);
  });
  const off = (event) => {
    if (!held.delete(event.pointerId) || event.type === "pointercancel" || held.size || moved > 9) return;
    const [x, y] = at(event), again = event.timeStamp - last.time < 320 && Math.hypot(x - last.x, y - last.y) < 24;
    last = { time: again ? 0 : event.timeStamp, x, y };
    (again ? twice : tap)(x, y);
  };
  el.addEventListener("pointerup", off);
  el.addEventListener("pointercancel", off);
}
