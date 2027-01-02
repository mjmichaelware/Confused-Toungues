// A light is two verses. The card shows both, the words that tie them, how strong that is, and how often luck does as well.

import { AWAY, record, title } from "../data.js";
import { line } from "../line.js";
import { added, make, number } from "../make.js";
import { now } from "../keep.js";
import { shared, stands } from "../proof.js";
import { script } from "../rtl.js";

const LISTED = ["It is not on the public list of cross references.", "It is on the public list of cross references.", "The public list may have it inside a longer range of verses."];
const SAME = { word: "The same words in the same order", verse: "Words they share", passage: "Verses that answer each other" };
const VERSION = { latin: "latin", english: "kjv" };
const two = (n, one, many) => `${number(n)} ${n === 1 ? one : many}`;

/** What is known about a pair: its two verses, its proof, and its odds. */
export async function facts({ map, a, b }, places) {
  const refs = [places.ref(a), places.ref(b)], [chapter, verse] = [refs[0].replace(/\.\d+$/, ""), refs[0].match(/\d+$/)[0]];
  const held = await record(`pairs/${chapter}`), rows = held.maps[map][`${verse}-${refs[1]}`];
  if (!rows) throw new Error("This link is not in the book.");
  const [plane, language, bits, listed, sort, proof, odds] = rows[0];
  return { map, refs, titles: await Promise.all(refs.map(title)), plane, language, bits, listed, sort, proof, odds: held.odds[odds] };
}

/** One line on the map itself, beside the light. */
export const short = (f) => [make("b", null, f.titles[0]), make("b", null, f.titles[1]), make("span", null, f.plane === "passage" ? two(f.proof.length, "verse answers", "verses answer") : f.plane === "word" ? "the same phrase" : two(f.proof.length, "rare word", "rare words"))];

const marked = (text, words) => { const find = new Set(words); return text.split(/([^\p{L}]+)/u).map((bit) => (find.has(bit.toLowerCase()) ? make("mark", null, bit) : bit)); };

function one(verse, name, lit, text) {
  const help = now().help, ref = verse.id;
  return make("section", { class: "half-pair" }, make("h3", null, make("a", { href: `?verse=${ref}` }, name)),
    line(verse.plane === "greek" ? "G" : "H", verse.words, { sounds: help.letters, glosses: false, lit: (_, i) => lit.has(i) }), make("p", null, text));
}

/** The Greek that stands for one Hebrew word in each of the two verses: where the link came apart. Latin and English are not joined to the Hebrew word by word, so nothing is claimed for them. */
function parted(codes, verses, titles) {
  const said = (verse, code) => stands(verse, code).flatMap((i) => verse.greek.filter((g) => g.at - 1 === i)).map((g, i) => [i ? ", " : "", script("G", g.text), ` ${g.gloss}`]);
  return make("table", { class: "parted" }, make("caption", { class: "label" }, "The same Hebrew word, and the Greek in each verse"), make("thead", null, make("tr", null, ["word", ...titles].map((x) => make("th", { scope: "col" }, x)))),
    make("tbody", null, codes.map((code) => make("tr", null, make("td", null, shared([code])), verses.map((v) => make("td", null, said(v, code).length ? said(v, code) : "no Greek word"))))));
}

/** The whole card. lost names the map on which this link has gone dark. */
export async function card(pair, places, told, close) {
  const f = await facts(pair, places), verses = await Promise.all(f.refs.map((ref) => record(`verse/${ref}`))), codes = f.plane !== "passage" && !VERSION[pair.map] ? f.proof : [];
  const text = (v, side) => {
    const found = v.versions.find((x) => x.code === "kjv")?.text ?? "";
    return pair.map === "english" ? marked(found, f.proof.map((p) => p[side])) : added(found);
  };
  const proof = f.plane === "passage" ? make("ul", { class: "claims" }, await Promise.all(f.proof.map(async (x) => { const [p, q] = x.split("="); return make("li", null, make("a", { href: `?bridge=${p}-${q}` }, `${await title(p)} and ${await title(q)}`)); })))
    : VERSION[pair.map] ? make("p", null, f.proof.map(([p, q], i) => [i ? ", " : "", make("i", null, p === q ? p : `${p} and ${q}`)])) : make("p", null, shared(codes));
  const strong = told.maps[pair.map].real[Math.min(255, Math.round(f.bits))];
  return make("section", { class: "pair", "aria-label": f.titles.join(" and ") },
    pair.lost ? make("p", { class: "lost" }, `In ${told.maps[pair.lost].name} this link is gone. What the two verses share there is too little to count.`) : null,
    make("div", { class: "both" }, verses.map((v, side) => one(v, f.titles[side], new Set(codes.flatMap((code) => stands(v, code))), text(v, side)))),
    make("h3", null, pair.lost ? "Words they share in Hebrew" : SAME[f.plane]), proof, pair.lost === "greek" ? parted(codes, verses, f.titles) : null,
    make("p", { class: "label small" }, `Strength ${number(Math.round(f.bits))} bits. ${number(strong)} links here are at least this strong. ${f.odds} ${LISTED[f.listed]}`),
    make("p", { class: "row" }, AWAY ? null : make("a", { href: `?bridge=${f.refs.join("-")}` }, "See what holds them"), make("button", { type: "button", class: "quiet", onclick: close }, "Close")));
}
