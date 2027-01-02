// A small map of dots. A full dot is a place people agree on. A broken ring is a guess, and every guess is drawn.

import { make } from "./make.js";

const WIDE = 320, TALL = 220, EDGE = 34, SURE = 90;

export function map(place) {
  const spots = place.spots.filter((s) => s.east !== null), all = [...spots.map((s) => [s.east, s.north]), ...place.marks.map(([, east, north]) => [east, north])];
  const [west, east, south, north] = [Math.min(...all.map((p) => p[0])), Math.max(...all.map((p) => p[0])), Math.min(...all.map((p) => p[1])), Math.max(...all.map((p) => p[1]))];
  const flat = Math.cos(((south + north) / 2) * (Math.PI / 180)), scale = Math.min((WIDE - 2 * EDGE) / Math.max(0.2, (east - west) * flat), (TALL - 2 * EDGE) / Math.max(0.2, north - south));
  const at = (x, y) => [WIDE / 2 + (x - (west + east) / 2) * flat * scale, TALL / 2 - (y - (south + north) / 2) * scale];
  const used = [];
  const label = (x, y, text, look) => {
    const size = text.length * 6.4, left = x + size + 14 > WIDE, box = [left ? x - size - 10 : x + 6, y - 10, size + 4, 15];
    if (used.some((b) => box[0] < b[0] + b[2] && b[0] < box[0] + box[2] && box[1] < b[1] + b[3] && b[1] < box[1] + box[3])) return null;
    used.push(box);
    return make("text", { x: left ? x - 9 : x + 9, y: y + 4, class: look, "text-anchor": left ? "end" : "start" }, text);
  };
  const ours = spots.map((s, i) => { const [x, y] = at(s.east, s.north); return [make("circle", { cx: x, cy: y, r: s.sure >= SURE ? 5 : 7, class: s.sure >= SURE ? "sure" : "guess" }), i ? null : label(x, y, place.name + (s.sure >= SURE ? "" : "?"), "ours")]; });
  const fixed = place.marks.filter(([name]) => name !== place.name).map(([name, e, n]) => { const [x, y] = at(e, n); return [make("circle", { cx: x, cy: y, r: 2.2, class: "fixed" }), label(x, y, name, "fixed")]; });
  const best = spots[0], words = spots.map((s) => `${s.from}${s.sure >= SURE ? "" : `, ${s.sure} in 100`}`).join("; ");
  return make("figure", { class: "map" }, make("svg", { viewBox: `0 0 ${WIDE} ${TALL}`, role: "img", "aria-label": `${place.name}: ${words}` }, fixed, ours),
    make("figcaption", { class: "label small" }, `${words}. `, make("a", { href: `geo:${best.north},${best.east}?q=${best.north},${best.east}` }, "Open in a map app")));
}
