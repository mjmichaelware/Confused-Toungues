// One frame for every exhibit: a title, a few lines, the pictures with a plain table behind each, what it does not say, and where it comes from.

import { record } from "./data.js";
import { make, number } from "./make.js";
import { mixed, script } from "./rtl.js";
import { river } from "./river.js";
import { behind } from "./table.js";
import { use } from "./uses.js";

/** A line of an exhibit: text, ["word", code, form, sound] and ["verse", place, title]. */
const spoken = (pieces) => pieces.flatMap((piece) => (typeof piece === "string" ? mixed(piece) : [cell(piece)]));

/** A cell of a table, or a piece of a line: text, or something that opens. */
function cell(piece) {
  if (typeof piece === "string") return make("span", null, mixed(piece));
  const [kind, key, text, sound] = piece;
  return make("a", { href: `?${kind}=${key}` }, kind === "word" ? [script(key[0], text), " ", make("i", null, sound)] : mixed(text));
}

/** What a picture shows, in words, behind one button. */
const shown = (block, picture) => behind(picture, block.table[0], () => block.table[1].map((row) => row.map(cell)), block.head || "The same as a table");

const groups = ({ word, groups: all, rest, count }) => make("div", { class: "uses-list" }, all.map(({ name, rows }) => [make("h3", null, name, " ", make("span", { class: "count label" }, number(rows.length))), make("ul", { class: "uses" }, rows.map((row) => use(row, word)))]),
  rest ? make("p", { class: "label" }, `${number(count - rest)} of ${number(count)} uses are here. `, make("a", { href: `?uses=${word}` }, `See the other ${number(rest)}`), ".") : make("p", { class: "label" }, `All ${number(count)} uses are here.`));

/** One verse in several translations. A word is colored by the sense each of them chose. */
const versions = ({ rows, senses }) => make("div", { class: "turned-into" }, make("p", { class: "row small", "aria-hidden": "true" }, senses.map((sense, k) => make("span", { class: `sense c${k}` }, sense))),
  make("dl", null, rows.map((row) => [make("dt", { class: "label" }, row.name), make("dd", { lang: row.language }, row.bits.map(([text, k]) => (k === null ? text : make("span", { class: `sense c${k}` }, text))))])));

const lost = ({ rows }) => make("ol", { class: "lost-words" }, rows.map((row) => make("li", null, make("a", { href: `?river=${row.word}` }, script("H", row.form), " ", make("i", null, row.sound), " ", make("span", { class: "means" }, row.gloss)),
  make("span", { class: "bits", "aria-hidden": "true", style: { "--greek-share": `${row.greek * 10}%`, "--english-share": `${row.english * 10}%` } }, make("i", { class: "in-greek" }), make("i", { class: "in-english" })),
  make("span", { class: "small count" }, `${row.greek.toFixed(1)} bits lost in Greek, ${row.english.toFixed(1)} in English, ${number(row.uses)} uses`))));

const claims = ({ rows }) => make("ol", { class: "seven-days" }, rows.map((row) => make("li", null, make("span", { class: "label" }, row.day), make("h3", null, make("a", { href: `?claim=${row.number}` }, mixed(row.claim))), make("p", null, mixed(row.aloud)))));
const told = ({ rows }) => make("dl", { class: "told" }, rows.map(([name, line]) => [make("dt", { class: "label" }, name), make("dd", null, mixed(line))]));
const counted = ({ rows }) => make("dl", { class: "counted" }, rows.map(([name, n]) => make("div", null, make("dd", { class: "count" }, number(n)), make("dt", null, name))));

const LAY = () => import("./exhibit/lay.js"), LETTERS = () => import("./exhibit/letters.js"), MEASURE = () => import("./exhibit/measure.js"), FOLD = () => import("./exhibit/fold.js");
/** kind of picture -> where it is drawn. Lists and lines are already as plain as a table, and need none behind them. */
const DRAWN = { verses: LAY, doers: LAY, compare: LAY, matched: LAY, returns: LAY, letters: LETTERS, hand: LETTERS, bowl: MEASURE, cities: MEASURE, bars: MEASURE, share: MEASURE, years: MEASURE, fold: FOLD };
const PLAIN = { groups, versions, claims, told, counted };

async function picture(block) {
  if (PLAIN[block.kind]) return PLAIN[block.kind](block);
  if (block.kind === "river") return river(block.body); // it brings its own table
  return shown(block, block.kind === "lost" ? lost(block) : (await DRAWN[block.kind]())[block.kind](block));
}

const near = ([before, after]) => make("nav", { class: "turn", "aria-label": "Other exhibits" }, before ? make("a", { href: `?exhibit=${before[0]}`, rel: "prev" }, before[1]) : make("span"), after ? make("a", { href: `?exhibit=${after[0]}`, rel: "next" }, after[1]) : make("span"));

async function every() {
  const list = await record("exhibits");
  return { title: "Exhibits", look: "narrow", body: [make("section", null, make("h1", null, "Exhibits"), make("p", null, `${number(list.length)} pages. Each has one question, one picture, and the verses to check it by.`)),
    make("ol", { class: "exhibits" }, list.map(([name, title, line]) => make("li", null, make("a", { href: `?exhibit=${name}` }, title), make("p", { class: "label" }, mixed(line)))))] };
}

export async function show({ exhibit: name }) {
  if (name === "all") return every();
  const body = await record(`exhibit/${name}`), blocks = await Promise.all(body.show.map(async (block) => make("section", { class: `exhibit-part of-${block.kind}` }, make("h2", { class: block.head ? null : "heard-only" }, block.head ? mixed(block.head) : "The picture"), await picture(block))));
  return { title: body.title, look: "exhibit", body: [make("section", { class: "opening" }, make("h1", null, body.title), body.say.map((line) => make("p", null, spoken(line)))), ...blocks,
    make("section", null, make("h2", null, "What this does not say"), make("p", null, spoken(body.not))),
    make("section", null, make("p", { class: "row" }, body.go.map(([text, to]) => make("a", { href: to, class: to === "?ask=" ? "at-home" : null }, mixed(text)))), make("p", { class: "label small" }, body.source)), near(body.near)] };
}
