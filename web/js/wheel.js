// The word in the middle and the whole Bible around it. Each ray is a place where the word is used.

import { drawnLink, make, number } from "./make.js";

const MIDDLE = [285, 205], RADIUS = 172, STEPS = 540, GAP = 0.006;

const point = (turn, r) => [MIDDLE[0] + r * Math.sin(turn * 2 * Math.PI), MIDDLE[1] - r * Math.cos(turn * 2 * Math.PI)].map((x) => x.toFixed(1));
const arc = (from, to, r) => `M${point(from, r)}A${r} ${r} 0 ${to - from > 0.5 ? 1 : 0} 1 ${point(to, r)}`;

/** Where each book begins and ends on the ring, from 0 to 1. Books keep their true length in verses. */
export function ring(books) {
  const whole = books.reduce((sum, b) => sum + b[3].reduce((x, y) => x + y, 0), 0);
  let at = 0;
  return books.map(([code, name, , chapters]) => {
    const size = chapters.reduce((x, y) => x + y, 0) / whole;
    const before = chapters.map(((sum) => (n) => (sum += n) - n)(0));
    const place = { code, name, from: at, to: at + size, turn: (c, v) => place.from + (before[c - 1] + Number(v) - 0.5) / whole };
    at += size;
    return place;
  });
}

function rays(books, uses) {
  const bins = new Map();
  for (const book of books) {
    for (const ref of uses[book.code] ?? []) {
      const bin = Math.floor(book.turn(...ref.split(".")) * STEPS);
      bins.set(bin, (bins.get(bin) ?? 0) + 1);
    }
  }
  const most = Math.max(...bins.values());
  return [...bins].map(([bin, n]) => {
    const turn = (bin + 0.5) / STEPS, tall = 9 + 27 * Math.sqrt(n / most);
    return `M${point(turn, RADIUS - 8)}L${point(turn, RADIUS - 8 - tall)}`;
  }).join("");
}

/** Names of the books with the most uses, as many as fit without touching. Each keeps the box it would fill. */
function named(books, uses) {
  const out = [];
  for (const book of books.filter((b) => uses[b.code]).sort((a, b) => uses[b.code].length - uses[a.code].length)) {
    const [x, y] = point((book.from + book.to) / 2, RADIUS + 17).map(Number), side = x - MIDDLE[0], wide = book.name.length * 8.4 + 8;
    const anchor = Math.abs(side) < 30 ? "middle" : side > 0 ? "start" : "end";
    const left = anchor === "middle" ? x - wide / 2 : anchor === "start" ? x : x - wide;
    if (out.length < 9 && out.every((o) => Math.abs(o.y - y) > 22 || left > o.left + o.wide || o.left > left + wide)) out.push({ ...book, x, y, anchor, left, wide });
  }
  return out;
}

/** books: those of one language, in order. uses: {book: ["26.20", ...]}. */
export function wheel(books, uses, middle) {
  const places = ring(books), names = named(places, uses);
  const arcs = places.map((book) => {
    const line = arc(book.from + GAP / 4, Math.max(book.to - GAP / 4, book.from + GAP / 2), RADIUS), n = uses[book.code]?.length;
    if (!n) return make("path", { class: "book", d: line });
    const name = names.find((x) => x.code === book.code);
    return drawnLink(`#${book.code}`, { "aria-label": `${book.name}: ${number(n)}` },
      make("title", null, `${book.name}: ${number(n)}`), make("path", { class: "book has", d: line }), make("path", { class: "reach", d: line }),
      name ? make("text", { x: name.x, y: name.y + 6, "text-anchor": name.anchor }, book.name) : "");
  });
  return make("figure", { class: "wheel" },
    make("svg", { viewBox: "0 0 570 412", role: "group", "aria-label": "Where the word is used. The same counts are in the list below." },
      arcs, make("path", { class: "uses", d: rays(places, uses) })),
    make("div", { class: "middle" }, middle));
}
