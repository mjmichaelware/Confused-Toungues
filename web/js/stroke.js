// Draw a letter with a finger and lay it over the way a scribe draws it. Nothing is called wrong. It says what is different.

import { make } from "./make.js";
import { hebrew } from "./rtl.js";

const NAMES = { "א": "alef", "ב": "bet", "ג": "gimel", "ד": "dalet", "ה": "he", "ו": "vav", "ז": "zayin", "ח": "chet", "ט": "tet", "י": "yod", "כ": "kaf", "ך": "kaf at the end of a word", "ל": "lamed", "מ": "mem", "ם": "mem at the end of a word",
  "נ": "nun", "ן": "nun at the end of a word", "ס": "samekh", "ע": "ayin", "פ": "pe", "ף": "pe at the end of a word", "צ": "tsadi", "ץ": "tsadi at the end of a word", "ק": "qof", "ר": "resh", "ש": "shin", "ת": "tav" };

// One common way to print each letter: its strokes in order, each a line through these points. The box is 100 wide, the line is at 80.
export const STROKES = {
  "א": "20,22 80,80|78,22 76,36 58,52|38,40 24,58 22,80", "ב": "24,24 64,24 74,34 74,80|16,80 88,80", "ג": "42,22 58,24 62,36 66,80|63,62 40,80", "ד": "18,24 86,24|74,24 74,80",
  "ה": "18,24 68,24 78,34 78,80|28,46 28,80", "ו": "42,22 56,24 60,36 60,80", "ז": "36,24 66,24|54,24 50,80", "ח": "18,24 68,24 78,34 78,80|28,24 28,80", "ט": "38,32 26,24 22,42 26,70 38,80 64,80 78,66 78,38 66,22 52,30",
  "י": "42,22 56,24 60,34 56,46", "כ": "24,24 60,24 76,38 78,52 76,66 60,80 22,80", "ך": "20,24 64,24 74,34 74,104", "ל": "28,0 28,26 66,26 74,36 70,50 46,80", "מ": "18,22 34,42 20,80|32,36 50,24 66,26 78,42 78,80 48,80",
  "ם": "22,24 70,24 78,32 78,80|30,24 30,80 78,80", "נ": "42,22 58,24 64,36 64,80 34,80", "ן": "42,22 56,24 60,36 60,104", "ס": "18,24 64,24 80,40 78,60 62,80 46,80 30,60 30,24", "ע": "76,22 76,44 62,70 22,88|26,22 36,46 56,74",
  "פ": "46,52 30,50 26,26 62,24 78,40 78,64 64,80 22,80", "ף": "46,52 30,50 26,26 62,24 74,36 74,104", "צ": "22,22 78,80 22,80|76,22 74,36 54,54", "ץ": "26,22 46,54 46,104|76,22 72,38 46,56", "ק": "20,24 64,24 76,36 72,54 56,74|32,44 32,104",
  "ר": "20,24 60,24 76,38 76,80", "ש": "18,22 24,60 36,80 64,80 78,62 82,22|50,22 48,44 28,66", "ת": "18,24 64,24 78,36 78,80|32,24 32,68 18,80",
};
export const scribe = (letter) => STROKES[letter].split("|").map((s) => s.split(" ").map((p) => p.split(",").map(Number)));

const far = (a, b) => Math.hypot(a[0] - b[0], a[1] - b[1]);

/** The same line as a fixed number of points at even steps. */
function even(line, count = 16) {
  const total = line.slice(1).reduce((sum, p, i) => sum + far(line[i], p), 0) || 1, out = [line[0]];
  let gone = 0, i = 0;
  for (let k = 1; k < count; k++) {
    const want = (total * k) / (count - 1);
    while (i < line.length - 2 && gone + far(line[i], line[i + 1]) < want) { gone += far(line[i], line[i + 1]); i++; }
    const size = far(line[i], line[i + 1] ?? line[i]) || 1, t = Math.min(1, (want - gone) / size), to = line[i + 1] ?? line[i];
    out.push([line[i][0] + (to[0] - line[i][0]) * t, line[i][1] + (to[1] - line[i][1]) * t]);
  }
  return out;
}

/** Move and resize what was drawn so that it lies over the scribe's letter, whatever its size and place. */
export function laidOver(drawn, model) {
  const box = (lines) => { const all = lines.flat(), xs = all.map((p) => p[0]), ys = all.map((p) => p[1]); return [Math.min(...xs), Math.min(...ys), Math.max(...xs), Math.max(...ys)]; };
  const [a, b, c, d] = box(drawn), [x, y, z, w] = box(model), size = Math.max(z - x, w - y) / (Math.max(c - a, d - b) || 1);
  return drawn.map((line) => line.map(([px, py]) => [(x + z) / 2 + (px - (a + c) / 2) * size, (y + w) / 2 + (py - (b + d) / 2) * size]));
}

const apart = (a, b) => a.reduce((sum, p, i) => sum + far(p, b[i]), 0) / a.length;

/** What is different between two drawings of a letter, as plain lines. An empty list means they run the same way. */
export function different(drawn, letter) {
  const model = scribe(letter).map((s) => even(s)), mine = laidOver(drawn, model).map((s) => even(s)), out = [], count = (n) => (n === 1 ? "one stroke" : `${n} strokes`);
  if (mine.length !== model.length) out.push(`You used ${count(mine.length)}. Here there ${model.length === 1 ? "is" : "are"} ${count(model.length)}.`);
  const pairs = mine.map((line) => { // each of yours with the nearest of the scribe's, read either way
    const found = model.map((m, i) => [Math.min(apart(line, m), apart(line, [...m].reverse())), i, apart(line, [...m].reverse()) < apart(line, m)]).sort((p, q) => p[0] - q[0])[0];
    return { off: found[0], at: found[1], turned: found[2] };
  });
  const order = ["first", "second", "third", "fourth"];
  if (mine.length === model.length && new Set(pairs.map((p) => p.at)).size === pairs.length) {
    if (pairs.some((p, i) => p.at !== i)) out.push(`You drew them in another order. The one you drew first comes ${order[pairs[0].at]} here.`);
    pairs.forEach((p, i) => { if (p.turned) out.push(`Your ${model.length === 1 ? "stroke" : `${order[i]} stroke`} runs the other way.`); });
  }
  if (pairs.some((p) => p.off > 16)) out.push("The shape is different. Look where the two lines part.");
  return out;
}

const line = (points) => points.map(([x, y], i) => `${i ? "L" : "M"}${x.toFixed(1)} ${y.toFixed(1)}`).join("");

/** One letter: see it, draw it, lay the two over each other. */
function pad(letter, place, next) {
  const model = scribe(letter), drawn = [], guide = make("g", { class: "guide" }, model.map((s, i) => [make("path", { d: line(s) }), make("text", { x: s[0][0], y: s[0][1] - 5 }, String(i + 1))])), own = make("g", { class: "own" });
  const board = make("svg", { viewBox: "-5 -14 110 128", class: "pad", role: "img", "aria-label": `A place to draw ${NAMES[letter]}`, tabindex: "0" }, make("line", { x1: "0", y1: "80", x2: "100", y2: "80", class: "base" }), guide, own);
  const note = make("div", { role: "status" });
  let now = null;
  const where = (event) => { const p = new DOMPoint(event.clientX, event.clientY).matrixTransform(board.getScreenCTM().inverse()); return [p.x, p.y]; };
  const paint = (lines) => own.replaceChildren(...lines.map((s) => make("path", { d: line(s) })));
  board.addEventListener("pointerdown", (event) => { event.preventDefault(); board.setPointerCapture(event.pointerId); now = [where(event)]; drawn.push(now); guide.classList.add("faint"); });
  board.addEventListener("pointermove", (event) => { if (now) { now.push(...(event.getCoalescedEvents?.() ?? []).map(where), where(event)); paint(drawn); } });
  const end = () => { if (now && (now.length < 2 || far(now[0], now.at(-1)) + now.length < 4)) drawn.pop(); now = null; paint(drawn); };
  board.addEventListener("pointerup", end);
  board.addEventListener("pointercancel", end);
  const clear = () => { drawn.length = 0; paint(drawn); guide.classList.remove("faint"); note.replaceChildren(); };
  const compare = () => {
    if (!drawn.length) { note.replaceChildren(make("p", null, "Draw it first, with a finger or a pen.")); return; }
    const found = different(drawn, letter);
    paint(laidOver(drawn, model));
    guide.classList.remove("faint");
    note.replaceChildren(...(found.length ? found : ["The two run the same way."]).map((x) => make("p", null, x)));
  };
  place.replaceChildren(make("h2", { tabindex: "-1" }, hebrew(letter), ` ${NAMES[letter]}`), board, note,
    make("div", { class: "choices three" }, make("button", { type: "button", onclick: clear }, "Again"), make("button", { type: "button", onclick: compare }, "Lay over"), make("button", { type: "button", onclick: next }, "Go on")),
    make("p", { class: "label" }, "The numbers show one common way to print it. Left hands often start elsewhere."));
}

export function pads(letters, run, home) {
  const which = [...letters].filter((x) => STROKES[x]);
  if (!which.length) throw new Error("There is no such letter.");
  return run(which, pad, () => home("That is all of them"));
}
