// The square of all pairs. Across is the earlier verse and down is the later one, both in Bible order, so a pair is drawn once and the upper half stays free.

import { drop, touched } from "../land/fall.js";
import { keys } from "../keys.js";
import { make } from "../make.js";
import { names } from "./edges.js";
import { heights, inks, painter, shape } from "./shader.js";
import { shelf, strongest, strongestIn } from "./tiles.js";
import { fingers, pane } from "./window.js";

const EDGE = 24, LEAST = 1.25, REACH = 20; // points: the strip for names, the smallest dot, how far a finger may miss

/** The colors of the page for what is drawn over a picture, read anew so that dark and paper are both right. */
export function colors(host) {
  const look = getComputedStyle(host), get = (name) => look.getPropertyValue(`--${name}`).trim();
  return { quiet: get("quiet"), rule: get("quiet"), line: "#5d5445", chosen: "#c8a24a", luck: "#e9a08c", font: '14px "Garamond", Georgia, serif' };
}

/** What both pictures of the map have in common: the lights, how high each stands, and what is chosen. */
export function common(told, start, redraw) {
  const pieces = shelf(told, redraw), looks = Object.fromEntries(Object.entries(told.maps).map(([name, map]) => [name, { ink: inks(map), high: heights(map) }]));
  const state = { mix: [["original", 1]], cuts: {}, chosen: start.chosen ?? null, rings: [] };
  return { pieces, looks, state, main: () => state.mix.reduce((a, b) => (b[1] > a[1] ? b : a))[0] };
}

/**
 * told: the record "maps". places: from edges.js. onpick gets the pair a person chose; onrest is called when the picture has come to rest.
 * start: {view, chosen} to come back to. hand asks for plain drawing.
 */
export function square({ told, places, onpick, onrest, start = {}, hand = false }) {
  const over = make("canvas", { class: "sides", "aria-hidden": "true" }), pen = over.getContext("2d");
  const host = make("div", { class: "square", role: "application", "aria-label": "The map of verse pairs. Arrows move it, plus and minus zoom, Enter opens the strongest link near the middle, Escape goes back to the whole." }, make("canvas", { class: "dots" }), over);
  let paints = painter(host.firstChild, hand), frame = 0, resting = 0, arrived = null;
  const dots = host.firstChild, ready = new Promise((done) => { arrived = done; });
  const { pieces, looks, state, main } = common(told, start, () => redraw()), view = pane(places, start.view, () => { host.classList.toggle("whole", view.whole()); redraw(); });
  const fine = () => Math.min(pieces.deepest, Math.max(0, Math.ceil(Math.log2(LEAST / view.at.by)))), point = () => devicePixelRatio || 1;

  /** What is under the window now: one layer for each language in the mix. */
  function layers() {
    const now = view.now();
    return state.mix.map(([name, alpha]) => {
      const level = pieces.ready(name, fine(), now), cell = Math.min(view.at.by * 2 ** level * point(), paints.widest - 1), wide = pieces.side * cell;
      return { name, level, alpha, cut: state.cuts[name] ?? 0, ink: looks[name].ink, cell, ...shape(cell),
        pieces: pieces.under(name, level, now).filter((p) => p.piece.now).map((p) => ({ piece: p.piece.now, x: p.x, y: p.y, left: p.x * wide - view.at.x * view.at.by * point(), top: p.y * wide - view.at.y * view.at.by * point() })) };
    });
  }

  const spot = (x, y) => [EDGE + (x + 0.5 - view.at.x) * view.at.by, EDGE + (y + 0.5 - view.at.y) * view.at.by];
  function draw() {
    frame = 0;
    const { long, x, y, by } = view.at, full = long + EDGE, color = colors(host);
    if (!long) return;
    paints.draw(layers());
    pen.setTransform(point(), 0, 0, point(), 0, 0);
    pen.clearRect(0, 0, full, full);
    names(pen, { edge: EDGE, long, x, y, by }, places, color);
    pen.save();
    pen.beginPath();
    pen.rect(EDGE, EDGE, long, long);
    pen.clip();
    middle(color);
    for (const ring of state.rings) { const [px, py] = spot(ring.x, ring.y), wide = Math.max(7, by * 0.75); drop(pen, ring, color.luck, (turn) => [px + wide * Math.cos(turn), py + wide * Math.sin(turn)]); }
    if (state.chosen) cross(state.chosen, color);
    pen.restore();
  }

  /** The line where a verse would meet itself, and the corner where the New Testament begins. */
  function middle(color) {
    const [x, y] = spot(-0.5, -0.5), [x2, y2] = spot(places.total - 0.5, places.total - 0.5), turn = spot(0, places.books.find((b) => b.plane === "greek").from - 0.5)[1];
    pen.strokeStyle = color.line;
    pen.lineWidth = 1;
    pen.beginPath();
    pen.moveTo(x, y);
    pen.lineTo(x2, y2);
    pen.moveTo(EDGE, turn);
    pen.lineTo(turn - y + x, turn);
    pen.stroke();
  }

  function cross({ a, b }, color) {
    const [px, py] = spot(a, b), wide = Math.max(9, view.at.by * 0.75);
    pen.strokeStyle = color.chosen;
    pen.lineWidth = 1;
    pen.beginPath();
    pen.moveTo(px, EDGE);
    pen.lineTo(px, py - wide);
    pen.moveTo(EDGE, py);
    pen.lineTo(px - wide, py);
    pen.stroke();
    pen.lineWidth = 2;
    pen.beginPath();
    pen.arc(px, py, wide, 0, 2 * Math.PI);
    pen.stroke();
  }

  function redraw() {
    frame ||= requestAnimationFrame(draw);
    clearTimeout(resting);
    resting = setTimeout(rest, 180);
  }

  /** How wide a box may be that stands in the upper right corner and is this tall, without touching the half that is used. */
  const free = (tall = 110) => view.at.long - tall - (view.at.y - view.at.x) * -view.at.by;

  /** When nothing moves any more: ask for the ring around the window, and say what is on the screen. */
  function rest() {
    if (!host.isConnected || !view.at.long) return;
    let shown = 0;
    for (const layer of layers().filter((l) => l.name === main())) {
      for (const { piece, left, top } of layer.pieces) {
        for (let i = 0; i < piece.n; i += 1) {
          const x = left + piece.at[4 * i] * layer.cell, y = top + piece.at[4 * i + 1] * layer.cell;
          shown += piece.kind[8 * i + 4] >= layer.cut && x >= -layer.cell && y >= -layer.cell && x < dots.width && y < dots.height;
        }
      }
      pieces.under(layer.name, fine(), view.now(), 1);
    }
    onrest?.({ shown, map: main(), cut: state.cuts[main()] ?? 0, view: view.kept(), free: free() });
  }

  /** The strongest dot near a point, as a pair of verses. A finger is wide, so nearness counts a little and strength counts more. */
  async function pick(px, py, reach = REACH) {
    const name = main(), layer = layers().find((l) => l.name === name), ring = touched(state.rings, (r) => spot(r.x, r.y).map((v) => v - EDGE), px, py, Math.min(reach, REACH));
    if (ring) return choose({ map: "original", a: ring.x, b: ring.y, lost: name });
    let best = null, value = -Infinity;
    for (const { piece, x, y, left, top } of layer.pieces) {
      for (let i = 0; i < piece.n; i += 1) {
        const bits = piece.kind[8 * i + 4], far = Math.hypot((left + (piece.at[4 * i] + 0.5) * layer.cell) / point() - px, (top + (piece.at[4 * i + 1] + 0.5) * layer.cell) / point() - py);
        const worth = looks[name].high[bits] - far / reach;
        if (bits >= layer.cut && far <= Math.max(reach, layer.cell / point() / 2) && worth > value) { value = worth; best = { x: x * pieces.side + piece.at[4 * i], y: y * pieces.side + piece.at[4 * i + 1] }; }
      }
    }
    const pair = best && await strongest(pieces, name, layer.level, best.x, best.y);
    return pair && choose({ map: name, ...pair });
  }
  function choose(pair) {
    state.chosen = pair;
    redraw();
    onpick?.(pair);
    return pair;
  }

  fingers(dots, { down: view.stop, drag: (x, y) => { if (!view.whole()) view.slide(x, y); }, pinch: (times, at, [x, y]) => { view.slide(x, y); view.zoom(times, ...at); }, tap: pick, twice: view.closer });
  dots.addEventListener("wheel", (event) => {
    if (view.whole() && !event.ctrlKey) return; // the page scrolls past the whole map, as past any picture
    event.preventDefault();
    const box = dots.getBoundingClientRect();
    view.zoom(Math.exp(-event.deltaY / 400), event.clientX - box.left, event.clientY - box.top);
  }, { passive: false });
  const closer = () => view.closer(), farther = () => view.farther(), { step, back } = view;
  keys(host, { ArrowLeft: step(-1, 0), ArrowRight: step(1, 0), ArrowUp: step(0, -1), ArrowDown: step(0, 1), "+": closer, "=": closer, "-": farther, 0: back, Enter: () => pick(view.at.long / 2, view.at.long / 2, view.at.long), Escape: back });
  const sizes = new ResizeObserver(() => {
    const long = Math.floor(host.clientWidth) - EDGE;
    if (long <= 0 || long === view.at.long) return;
    dots.width = dots.height = Math.round(long * point());
    over.width = over.height = Math.round((long + EDGE) * point());
    view.resize(long);
    arrived();
  });
  sizes.observe(host);
  dots.addEventListener("webglcontextlost", (event) => event.preventDefault());
  dots.addEventListener("webglcontextrestored", () => { paints = painter(dots); redraw(); });

  return { host, state, ready, view, pick, layers, spot, back, show: view.show, closer, farther, way: paints.way, long: () => view.at.long,
    list: (most) => strongestIn(pieces, main(), fine(), view.now(), state.cuts[main()] ?? 0, most),
    set(change) { Object.assign(state, change); redraw(); }, end() { sizes.disconnect(); clearTimeout(resting); view.stop(); } };
}
