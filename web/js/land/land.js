// The map as a land: the same lights through the same window, lifted, with the sun low in the east.

import { keys } from "../keys.js";
import { make } from "../make.js";
import { colors, common } from "../map/canvas.js";
import { marks } from "../map/edges.js";
import { strongest, strongestIn } from "../map/tiles.js";
import { fingers, pane } from "../map/window.js";
import { camera } from "./camera.js";
import { watch } from "./choice.js";
import { drop, touched } from "./fall.js";
import { lamp } from "./light.js";
import { field, grid, ground, lifts } from "./mesh.js";

const REACH = 22, SHARP = 2; // points a finger may miss, and the most dots per point worth drawing

/** Takes what the flat map takes, and answers to the same names. Null where the phone cannot draw it. */
export function land({ told, places, onpick, onrest, onslow, start = {} }) {
  const face = make("canvas", { class: "dots" }), over = make("canvas", { class: "sides", "aria-hidden": "true" }), pen = over.getContext("2d"), paint = lamp(face);
  if (!paint) return null;
  const host = make("div", { class: "square land", role: "application", "aria-label": "The map as a land. Arrows turn and lean it, plus and minus zoom, Enter opens the highest peak near the middle, Escape goes home." }, face, over);
  let frame = 0, resting = 0, arrived = null, grounds = null, moving = false;
  const ready = new Promise((done) => { arrived = done; }), point = () => Math.min(SHARP, devicePixelRatio || 1);
  const { pieces, looks, state, main } = common(told, start, () => redraw()), view = pane(places, start.view, () => redraw()), eye = camera(() => redraw()), slow = watch((frames) => onslow?.(frames));
  const lift = Object.fromEntries(Object.entries(told.maps).map(([name, map]) => [name, lifts(map, looks[name].high)])), fields = new Map();

  /** The ground under the window, and the heights of each language on it. Worked out again only when the window or what has come changes. */
  function mesh() {
    const g = grid(view.now());
    if (grounds?.g.key !== g.key) { grounds = { g, ...ground(g) }; fields.clear(); }
    const over_ = (name) => {
      const under = pieces.under(name, g.level, { x: g.x * g.wide, y: g.y * g.wide, size: g.side * g.wide, total: places.total }).filter((p) => p.piece.now), cut = state.cuts[name] ?? 0, key = `${under.length} ${cut}`;
      if (fields.get(name)?.key !== key) fields.set(name, { key, at: field(g, under, lift[name].map((high, bits) => (bits >= cut ? high : 0)), pieces.side) });
      return fields.get(name).at;
    };
    const [[one], two] = state.mix, first = over_(one);
    return { side: g.side, at: grounds.at, order: grounds.order, one: first, two: two ? over_(two[0]) : first, mixed: two?.[1] ?? 0 };
  }
  const put = (a, b) => { const { g } = grounds; return [((a + 0.5) / g.wide - 0.5 - g.x) / (g.side - 1), ((b + 0.5) / g.wide - 0.5 - g.y) / (g.side - 1)]; };
  /** Where a pair stands on the picture. */
  const spot = (a, b, high = 0) => eye.seen(eye.matrix(), ...put(a, b), high, view.at.long);

  function draw(now) {
    frame = 0;
    if (!view.at.long) return;
    if (moving) slow(now);
    const shape = mesh();
    const { g } = grounds, over_ = Math.min(1, Math.max(0, (g.x - g.y) / g.side + 1)); // how far along its top side the land is cut by the middle line
    eye.face(over_ * over_ / 2);
    paint(shape, eye.matrix(), shape.mixed, [eye.at.x, eye.at.y]);
    pen.setTransform(devicePixelRatio || 1, 0, 0, devicePixelRatio || 1, 0, 0);
    pen.clearRect(0, 0, view.at.long, view.at.long);
    const color = colors(host), round = (a, b, wide) => { const [u, v] = put(a, b); return (turn) => eye.seen(eye.matrix(), u + wide * Math.cos(turn), v + wide * Math.sin(turn), 0, view.at.long); };
    sides(color, g);
    for (const ring of state.rings) drop(pen, ring, color.luck, round(ring.x, ring.y, 0.012));
    if (state.chosen) {
      const { a, b, bits } = state.chosen, high = lift[state.chosen.map]?.[bits] ?? 0, [x, y] = spot(a, b, high), [fx, fy] = spot(a, b);
      drop(pen, { light: 1 }, color.chosen, round(a, b, 0.016));
      pen.beginPath();
      pen.moveTo(fx, fy);
      pen.lineTo(x, y - 14);
      pen.stroke();
    }
  }

  /** Names of books along the two near sides. */
  function sides(color, g) {
    pen.font = color.font;
    pen.textBaseline = "middle";
    pen.fillStyle = color.quiet;
    const wide = (text) => pen.measureText(text).width, from = (k) => g[k] * g.wide, end = (k) => Math.min(places.total, (g[k] + g.side) * g.wide), m = eye.matrix(), long = view.at.long;
    const line = (k, to, align, push) => {
      const a = eye.seen(m, ...to(0), 0, long), b = eye.seen(m, ...to(1), 0, long), length = Math.max(60, Math.hypot(a[0] - b[0], a[1] - b[1]));
      pen.textAlign = align;
      for (const name of marks(places, from(k), end(k), length, wide)) {
        const [x, y] = eye.seen(m, ...to(name.at / length), 0, long), room = wide(name.text), left = align === "center" ? x - room / 2 : align === "right" ? x - room : x;
        pen.fillText(name.text, x + Math.max(0, 2 - left - push[0]) - Math.max(0, left + room + 2 - long) + push[0], y + push[1]);
      }
    };
    line("x", (t) => [t, 1], "center", [0, 14]);
    line("y", (t) => [0, t], "right", [-8, 0]);
  }

  function redraw() {
    moving = true;
    frame ||= requestAnimationFrame(draw);
    clearTimeout(resting);
    resting = setTimeout(rest, 180);
  }
  async function rest() {
    moving = false;
    if (!host.isConnected || !view.at.long) return;
    const cut = state.cuts[main()] ?? 0, { g } = grounds;
    const shown = pieces.under(main(), g.level, view.now()).reduce((sum, { piece }) => { for (let i = 0; i < (piece.now?.n ?? 0); i += 1) sum += piece.now.kind[8 * i + 4] >= cut; return sum; }, 0);
    onrest?.({ shown, map: main(), cut, view: view.kept(), free: 0 });
  }

  /** The highest peak near a point of the picture. */
  async function pick(px, py, reach = REACH) {
    const name = main(), { g } = grounds, cut = state.cuts[name] ?? 0, m = eye.matrix(), ring = touched(state.rings, (r) => spot(r.x, r.y), px, py, Math.min(reach, REACH));
    if (ring) return choose({ map: "original", a: ring.x, b: ring.y, lost: name });
    let best = null, value = -Infinity;
    for (const { x, y, piece } of pieces.under(name, g.level, view.now())) {
      for (let i = 0; i < (piece.now?.n ?? 0); i += 1) {
        const bits = piece.now.kind[8 * i + 4], a = x * pieces.side + piece.now.at[4 * i], b = y * pieces.side + piece.now.at[4 * i + 1], high = lift[name][bits];
        if (bits < cut) continue;
        const [sx, sy] = eye.seen(m, (a - g.x) / (g.side - 1), (b - g.y) / (g.side - 1), high, view.at.long), far = Math.hypot(sx - px, sy - py), worth = high - far / reach;
        if (far <= reach && worth > value) { value = worth; best = [a, b]; }
      }
    }
    const pair = best && await strongest(pieces, name, g.level, ...best);
    return pair && choose({ map: name, ...pair });
  }
  function choose(pair) {
    state.chosen = pair;
    redraw();
    onpick?.(pair);
    return pair;
  }

  const back = () => { eye.home(); view.back(); }, closer = () => view.closer(), farther = () => view.farther(), turn = (x, y) => () => eye.drag(x * 24, y * 24);
  fingers(face, { down: view.stop, drag: eye.drag, pinch: (times, at, [x, y]) => { view.slide(x, y); view.zoom(times); }, tap: pick, twice: back });
  keys(host, { ArrowLeft: turn(-1, 0), ArrowRight: turn(1, 0), ArrowUp: turn(0, -1), ArrowDown: turn(0, 1), "+": closer, "=": closer, "-": farther, 0: back, Enter: () => pick(view.at.long / 2, view.at.long / 2, view.at.long), Escape: back });
  const sizes = new ResizeObserver(() => {
    const long = Math.floor(host.clientWidth);
    if (long <= 0 || long === view.at.long) return;
    face.width = face.height = Math.round(long * point());
    over.width = over.height = Math.round(long * (devicePixelRatio || 1));
    view.resize(long);
    arrived();
  });
  sizes.observe(host);

  return { land: true, host, state, ready, view, pick, spot, eye, mesh, back, show: view.show, closer, farther, long: () => view.at.long,
    list: (most) => strongestIn(pieces, main(), grounds?.g.level ?? pieces.deepest, view.now(), state.cuts[main()] ?? 0, most),
    set(change) { Object.assign(state, change); redraw(); }, end() { sizes.disconnect(); clearTimeout(resting); view.stop(); } };
}
