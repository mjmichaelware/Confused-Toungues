// Pictures made of numbers: a bowl, two cities, counts beside luck, and the years of a life. Every number in them also stands in the table.

import { make, number } from "../make.js";
import { curly } from "../rtl.js";

const fixed = (n) => n.toFixed(2);

/** A round bowl seen from above. The true width slides, and the page says what both numbers round to. */
export function bowl({ held: { across, around, from, to } }) {
  const SIZE = 320, MID = SIZE / 2, rim = make("circle", { cx: MID, cy: MID, class: "rim" }), inner = make("circle", { cx: MID, cy: MID, class: "water" }), wide = make("line", { y1: MID, y2: MID, class: "measure" }), said = make("p", { class: "head count", role: "status" });
  const most = (around + 0.5) / Math.PI, share = (n) => `${((n - from) / (to - from)) * 100}%`, marks = [make("i"), make("i")];
  const set = (width) => {
    const r = (width / to) * (MID - 12), line = width * Math.PI, both = Math.round(width) === across && Math.round(line) === around;
    rim.setAttribute("r", r);
    inner.setAttribute("r", r * (1 - 2 / (6 * width))); // the wall is a hand, a sixth of a cubit, on each side
    wide.setAttribute("x1", MID - r);
    wide.setAttribute("x2", MID + r);
    for (const mark of marks) mark.style.left = share(width);
    said.replaceChildren(`${fixed(width)} across, which rounds to ${Math.round(width)}. `, make("br"), `${fixed(line)} around, which rounds to ${Math.round(line)}. `, make("br"), make("span", { class: both ? "both-right" : "label" }, both ? "Both are as written." : "Only the width is as written."));
  };
  const picture = make("div", { class: "bowl-host" }, make("svg", { viewBox: `0 0 ${SIZE} ${SIZE}`, class: "bowl", role: "img", "aria-label": "The bowl from above, with its rim a hand thick" }, rim, inner, wide),
    make("div", null, make("label", { class: "sliding" }, make("span", { class: "label" }, "The true width, in cubits"), make("input", { type: "range", min: from, max: to, step: 0.01, value: 9.6, oninput: (event) => set(Number(event.target.value)) })),
      make("div", { class: "ranges" }, [[`The width rounds to ${across}`, to], [`The way around rounds to ${around}`, most]].map(([name, end], k) => make("div", { class: k ? "range around" : "range" }, make("span", { class: "label small" }, name), make("div", null, make("b", { style: { width: share(end) } }), marks[k])))),
      make("p", { class: "label small" }, `Both are right from ${fixed(from)} to ${fixed(most)} cubits.`), said));
  set(9.6);
  return picture;
}

/** Two squares at one scale. The small one is a dot, so a glass is held over it. */
export function cities({ held: { small, large } }) {
  const SIZE = 340, side = (small.km / large.km) * SIZE, TIMES = 250, mid = 226;
  return make("div", { class: "cities" }, make("svg", { viewBox: `0 0 ${SIZE} ${SIZE}`, role: "img", "aria-label": `${large.name} is ${Math.round(large.km / small.km)} times as wide as ${small.name}` },
    make("rect", { class: "large", x: 1, y: 1, width: SIZE - 2, height: SIZE - 2 }), make("rect", { class: "small-city", x: 70 - side / 2, y: 70 - side / 2, width: side, height: side }), make("circle", { class: "ring", cx: 70, cy: 70, r: 5 }),
    make("path", { class: "ray", d: `M72 75L${mid - 72} ${mid - 20}M75 72L${mid - 20} ${mid - 72}` }), make("circle", { class: "glass", cx: mid, cy: mid, r: 74 }),
    make("rect", { class: "small-city", x: mid - (side * TIMES) / 2, y: mid - (side * TIMES) / 2, width: side * TIMES, height: side * TIMES }), make("text", { x: mid, y: mid + 92, "text-anchor": "middle" }, `${TIMES} times larger`)),
  make("dl", { class: "told" }, [large, small].map((c) => [make("dt", null, make("a", { href: `?verse=${c.verse}` }, curly(c.name))), make("dd", null, `${c.says}, about ${number(Math.round(c.km * 10) / 10)} km.`)]),
    make("dt", { class: "label" }, "Side by side"), make("dd", null, `${number(Math.round(large.km / small.km))} to 1. At this scale the smaller one is too small to see. It lies inside the little ring.`)));
}

/** What was counted, and a line where luck alone would end. */
export function bars({ rows }) {
  const most = Math.max(...rows.flatMap((r) => [r.real, r.luck])) * 1.05, share = (n) => `${(100 * n) / most}%`;
  return make("div", { class: "beside-luck" }, rows.map((row) => make("div", null, make("h3", null, row.name), make("div", { class: "track" }, make("b", { style: { width: share(row.real) } }), make("i", { style: { left: share(row.luck) } })),
    make("p", { class: "count" }, make("span", { class: "counted-real" }, `${number(row.real)} in the text`), ", ", make("span", { class: "lost" }, `${number(row.luck)} by luck`)))));
}

/** One Hebrew word, shared out among the English words that stand for it. */
export const share = ({ rows, total }) => make("div", { class: "shared-out" }, make("div", { class: "track", "aria-hidden": "true" }, rows.map(([, n], k) => make("b", { class: `s${k}`, style: { width: `${(100 * n) / total}%` } }))),
  make("dl", null, rows.map(([name, n], k) => make("div", null, make("dt", null, make("i", { class: `key s${k}`, "aria-hidden": "true" }), name), make("dd", { class: "count" }, `${number(n)} verses, ${Math.round((100 * n) / total)}%`)))));

/** One life, read downward. An age stands only where the text gives it. */
export const years = ({ points }) => make("ol", { class: "years" }, points.map((p) => make("li", { class: p.age ? null : "untold" }, make("span", { class: "age count" }, p.age ? String(p.age) : "no age"), make("div", null, make("p", null, p.name), make("a", { class: "small", href: `?verse=${p.verse}` }, p.title)))));
