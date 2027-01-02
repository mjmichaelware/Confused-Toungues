// Verses laid out to be seen together. The words that matter are lit, and the rest of the line stays quiet beside them.

import { line } from "../line.js";
import { added, make } from "../make.js";
import { mixed } from "../rtl.js";
import { threads } from "../threads.js";

const SIGNS = "ABCDEFGH";
const WIDE = "(min-width: 60rem)";

/** A verse with its place above it and the King James under it. words: its elements; lit: color -> elements. */
function passage(verse, { english = true, look = "" } = {}) {
  const color = new Map(verse.lit), words = line(verse.language, verse.words, { lit: (_, i) => color.has(i) && `c${color.get(i) % 4}` }), lit = new Map();
  for (const [i, k] of verse.lit) lit.set(k, [...(lit.get(k) ?? []), words.children[i]]);
  const [before, after] = verse.cut ?? [];
  return { words, lit, host: make("section", { class: `passage ${look}` }, make("p", { class: "place" }, make("a", { href: `?verse=${verse.verse}` }, verse.title), verse.name ? make("span", { class: "label" }, `, ${verse.name}`) : null, before || after ? make("span", { class: "label small" }, " (a part)") : null),
    words, english && verse.english ? make("p", { class: "small" }, added(verse.english)) : null) };
}

/** Every two verses in reading order that hold a word of the same color, tied by their first word of it. */
function ties(all) {
  const wide = matchMedia(WIDE).matches;
  return all.flatMap((a, i) => all.slice(i + 1).flatMap((b, j) => (j && !wide ? [] : [...a.lit].filter(([k]) => b.lit.has(k)).map(([k, [from]]) => {
    const to = b.lit.get(k)[0], [x, y] = [from, to].map((el) => el.getBoundingClientRect()), flat = Math.abs(x.top - y.top) < 160 && wide, turned = flat && x.left > y.left;
    return { from: turned ? to : from, to: turned ? from : to, look: k % 2 ? "G" : "", flat };
  }))));
}

/** One line of Hebrew across the place where a chapter now ends. */
function seam([one, other], parts) {
  const both = line(one.language, []), now = other.verse.split(".")[1];
  both.append(...parts[0].words.childNodes, make("span", { class: "seam" }, make("span", { class: "label small" }, `chapter ${now} begins here now`)), ...parts[1].words.childNodes);
  return make("div", { class: "passage" }, both, make("div", { class: "under-seam" }, [one, other].map((v) => make("p", { class: "small" }, make("a", { href: `?verse=${v.verse}` }, v.title), " ", added(v.english)))));
}

/** First what is heard, as sounds alone. Then, at a touch, what is seen. */
function turns(parts, name) {
  const [first, ...rest] = parts.map((p) => p.host), next = make("button", { type: "button", class: "quiet" }, name);
  first.classList.add("heard");
  for (const el of rest) el.hidden = true;
  next.addEventListener("click", () => { for (const el of rest) el.hidden = false; next.remove(); rest[0].querySelector("a").focus({ preventScroll: true }); rest[0].scrollIntoView({ block: "nearest" }); });
  return make("div", { class: "laid turns", "aria-live": "polite" }, first, next, rest);
}

export function verses({ lay, threads: tied, turn, verses: given }) {
  const parts = given.map((v) => passage(v));
  if (lay === "seam") return seam(given, parts);
  if (lay === "turns") return turns(parts, turn);
  const host = make("div", { class: `laid ${lay}` }, parts.map((p) => p.host));
  if (tied) {
    const draw = threads(host);
    new ResizeObserver(() => draw(ties(parts))).observe(host);
  }
  return host;
}

/** Each verb beside the one who does it. */
export const doers = ({ verses: given }) => make("div", { class: "laid" }, given.map((v) => {
  const part = passage(v, { english: false });
  part.host.append(make("ul", { class: "who" }, v.verbs.map(([at, sound, gloss, who]) => make("li", null, make("b", null, who), " ", make("span", { class: "means" }, gloss), " ", make("i", { class: "sound", "data-at": at }, sound)))));
  return part.host;
}));

/** Two verses laid over each other. What both have is joined, and what only one has stands alone on its side. */
export function compare({ a, b, rows, who }) {
  const side = (verse, at, same, acts) => line(verse.language, at.map((i) => verse.words[i]), { lit: (_, i) => (acts.includes(at[i] + 1) ? "c0 acts" : same && "c1") });
  return make("div", { class: "over" }, make("div", { class: "pair-row heads" }, [a, b].map((v) => make("a", { href: `?verse=${v.verse}` }, v.title))),
    rows.map(([same, x, y]) => make("div", { class: `pair-row ${same ? "same" : "apart"}` }, side(a, x, same, who[0]), side(b, y, same, who[1]))));
}

/** Two chapters, thing by thing: a whole line where they agree, a broken one where they do not. */
export const matched = ({ heads, rows }) => make("div", { class: "over matched" }, make("div", { class: "pair-row heads" }, heads.map((head) => make("span", null, head))),
  rows.map(({ name, same, sides }) => make("div", { class: `pair-row ${same ? "same" : "apart"}` }, make("h3", null, name, make("span", { class: "label small" }, same ? " the same" : " different")),
    sides.map((side) => make("div", { class: "cell" }, line(side.language, side.words, { lit: () => (same ? "c0" : "c1") }), make("a", { class: "small", href: `?verse=${side.verse}` }, side.title))))));

/** Verses whose words come back. The same letter stands over the same word. */
export const returns = ({ step, turned }) => make("div", { class: "returned" }, [["In step", step], ["Turned around", turned]].map(([name, given]) => make("section", null, make("h3", null, mixed(name)), given.map((v) => {
  const part = passage(v, { english: false }), signs = new Map(v.lit);
  [...part.words.children].forEach((el, i) => { if (signs.has(i)) el.dataset.sign = SIGNS[signs.get(i)]; });
  part.host.querySelector(".place").append(make("span", { class: "count small signs" }, v.lit.toSorted((x, y) => x[0] - y[0]).map(([, k]) => SIGNS[k]).join(" ")));
  return part.host;
}))));
