// Ezekiel and John side by side. A line runs between two words when Ezekiel's Greek and John's are the same word. Nothing here says what it means.

import { record } from "./data.js";
import { line } from "./line.js";
import { added, make, number } from "./make.js";
import { still } from "./motion.js";
import { script } from "./rtl.js";
import { behind } from "./table.js";
import { threads } from "./threads.js";

/** One chapter as a column. Only the words that stand in both chapters have their sound under them. */
function column(name, verses, spots, k) {
  return make("div", { class: "vision" }, make("h2", null, name), verses.map((v) => {
    const at = new Map(Object.entries(v.held).flatMap(([word, places]) => places.map((i) => [i - 1, word]))), words = line(k ? "G" : "H", v.words, { sounds: true, glosses: true, lit: (_, i) => at.has(i), look: "close" });
    [...words.children].forEach((el, i) => { if (at.has(i)) { el.dataset.word = at.get(i); spots[k].push({ word: at.get(i), el }); } });
    return make("section", { id: v.id, class: "vision-verse" }, make("a", { class: "count", href: `?verse=${v.id}` }, String(v.number)), words, make("p", { class: "small" }, added(v.kjv)));
  }));
}

const pages = (list, here) => make("nav", { class: "row", "aria-label": "Other chapters" }, list.filter(([a, b]) => `${a}-${b}` !== here).map(([a, b, names]) => make("a", { href: `?visions=${a}-${b}` }, names.join(" and "))));

export async function show({ visions: asked }) {
  const list = await record("chapters");
  if (!/^[\w.]+-[\w.]+$/.test(asked)) {
    return { title: "Ezekiel and John", look: "narrow", body: [make("section", null, make("h1", null, "Ezekiel beside John"), make("p", null, "Each chapter of Revelation here stands with the chapter of Ezekiel it shares most with."),
      make("ul", { class: "claims" }, list.map(([a, b, names, n]) => make("li", null, make("a", { href: `?visions=${a}-${b}` }, names.join(" and ")), make("span", { class: "label small" }, ` ${n} ${n === 1 ? "link" : "links"}`)))))] };
  }
  const body = await record(`visions/${asked}`), spots = [[], []], sides = body.sides.map((verses, k) => column(body.titles[k], verses, spots, k)), host = make("div", { class: "visions" }, sides), draw = threads(host);
  let frame = 0, only = "";

  /** Both columns end together: the shorter one is carried along, so that what stands beside each other is equally far into its chapter. */
  function place() {
    frame = 0;
    if (!host.isConnected) return stop();
    const box = host.getBoundingClientRect(), talls = sides.map((s) => s.offsetHeight), tall = Math.max(...talls), far = Math.min(1, Math.max(0, (innerHeight * 0.3 - box.top) / Math.max(1, tall - innerHeight * 0.7)));
    if (!still()) sides.forEach((side, k) => { side.style.transform = `translateY(${Math.round((tall - talls[k]) * far)}px)`; });
    const seen = spots.map((all) => all.map((s) => ({ ...s, box: s.el.getBoundingClientRect() })).filter((s) => s.box.bottom > 0 && s.box.top < innerHeight)), pairs = [];
    for (const word of new Set(seen[0].map((s) => s.word))) {
      if (only && word !== only) continue;
      const ends = seen.map((all) => all.filter((s) => s.word === word)).sort((a, b) => b.length - a.length); // each word of the longer list goes to the nearest in the shorter
      for (const s of ends[0]) {
        const near = ends[1].toSorted((a, b) => Math.abs(a.box.top - s.box.top) - Math.abs(b.box.top - s.box.top))[0];
        if (near) pairs.push(ends[0] === seen[0].filter((x) => x.word === word) || spots[0].some((x) => x.el === s.el) ? { from: s.el, to: near.el } : { from: near.el, to: s.el });
      }
    }
    draw(pairs, true);
  }
  const ask = () => { frame ||= requestAnimationFrame(place); };
  const stop = () => { removeEventListener("scroll", ask); removeEventListener("resize", ask); };
  host.addEventListener("click", (event) => { const word = event.target.closest("[data-word]")?.dataset.word; if (!word) return; event.preventDefault(); only = only === word ? "" : word; for (const s of spots.flat()) s.el.classList.toggle("dim", Boolean(only) && s.word !== only); ask(); });
  const numbers = (k, word) => body.sides[k].filter((v) => v.held[word]).map((v) => v.number).join(", ");
  const rows = () => Object.entries(body.words).map(([code, w]) => [make("a", { href: `?word=${code}` }, script("G", w.form), ` ${w.sound}`), numbers(0, code), numbers(1, code)]);
  return { title: body.titles.join(" and "), look: "visions-page", body: [make("h1", null, body.titles.join(" and ")), behind(host, ["Greek word", body.titles[0], body.titles[1]], rows, `${number(Object.keys(body.words).length)} words that stand in both, and the verses they stand in`), pages(list, asked)],
    ready() { addEventListener("scroll", ask, { passive: true }); addEventListener("resize", ask); document.fonts.ready.then(ask); ask(); } };
}
