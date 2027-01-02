// Two verses and what holds them: threads between the words they share, a verse between them when there is one, and a plain no when there is nothing.

import { AWAY, find, record, title } from "./data.js";
import { now } from "./keep.js";
import { line } from "./line.js";
import { added, make, number } from "./make.js";
import { go } from "./router.js";
import { script } from "./rtl.js";
import { behind } from "./table.js";
import { threads } from "./threads.js";

const MOST = 5;

/** One of the two boxes: a place or the words of a verse. chosen gets the verse. */
function box(name, hint, ref, chosen) {
  const list = make("div", { class: "found" }), entry = make("input", { type: "text", "aria-label": name, placeholder: hint, autocomplete: "off", autocapitalize: "off", spellcheck: "false", onchange: look, onkeydown: (event) => { if (event.key === "Enter") { event.preventDefault(); look(); } } });
  let last = "", found = ref;
  async function take(to) { found = to; last = entry.value = await title(to); list.replaceChildren(); chosen(); }
  async function look() {
    const text = entry.value.trim();
    if (!text || text === last) return;
    last = text;
    found = null;
    chosen();
    const got = await find(text), verses = [...new Set([...(got.place?.verses ?? []), ...got.verses.map((v) => v.id)])].slice(0, got.place ? 1 : MOST), claims = got.claims.slice(0, 2).flatMap((c) => c.verses ?? []);
    if (got.place && verses.length) { await take(verses[0]); return; }
    const all = [...new Set([...verses, ...claims])].slice(0, MOST);
    list.replaceChildren(...(all.length ? await Promise.all(all.map(async (to) => make("button", { type: "button", class: "quiet", onclick: () => take(to) }, await title(to)))) : [make("span", { class: "wait" }, "No verse was found for that.")]));
  }
  if (ref) title(ref).then((text) => { entry.value = last = text; });
  return { host: make("div", { class: "end" }, make("label", { class: "label" }, name), entry, list), get ref() { return found; } };
}

/** Choose two verses. They are named one and the other, so that the two boxes are never mixed up. */
function picker(one = null, other = null) {
  const start = make("button", { type: "submit", class: "start" }, "See what holds them"), ready = () => { start.disabled = !(a.ref && b.ref); };
  const a = box("One verse", "Genesis 3:16", one, () => ready()), b = box("The other verse", "sin lies at the door", other, () => ready());
  ready();
  return make("form", { class: "picker", onsubmit: (event) => { event.preventDefault(); if (a.ref && b.ref) go(`?bridge=${a.ref}-${b.ref}`); } }, a.host, b.host, start);
}

const SAY = { direct: "These two are tied by words that are rare in the whole Bible.", "by way of": "These two do not share enough to be tied directly, but one verse is tied to both.", "NO STRUCTURAL BRIDGE": "Nothing holds these two together. They share too little, and no verse is tied to both." };

/** One verse, with the words that carry a thread lit in both directions. */
function bank(verse, name, lit, role) {
  const help = now().help, words = line(verse.plane === "greek" ? "G" : "H", verse.words, { sounds: help.letters, glosses: help.glosses, lit: (_, i) => lit.has(i) });
  return { words: [...words.children], host: make("section", { class: `bank ${role}` }, make("h2", null, make("a", { href: `?verse=${verse.id}` }, name)), words, make("p", null, added(verse.versions.find((v) => v.code === "kjv")?.text ?? ""))) };
}

function one(w) { return make("li", null, make("a", { href: `?word=${w.word}` }, script(w.word[0], w.form), " ", make("i", null, w.sound)), ` ${w.gloss}`); }

async function bridge(asked) {
  const body = await record(`bridge/${asked}`), refs = asked.split("-"), middle = body.steps.length > 1 ? body.steps[0].b : null, stops = middle ? [refs[0], middle, refs[1]] : refs;
  const verses = await Promise.all(stops.map((ref) => record(`verse/${ref}`))), names = await Promise.all(stops.map(title)), lit = stops.map(() => new Set());
  body.steps.forEach((step, k) => step.words.forEach((w) => { w.at.forEach((i) => lit[k].add(i - 1)); w.there.forEach((i) => lit[k + 1].add(i - 1)); }));
  const banks = verses.map((v, k) => bank(v, names[k], lit[k], ["one", middle ? "middle" : "other", "other"][k])), host = make("div", { class: `bridge${body.steps.length ? "" : " none"}` }, banks.map((b) => b.host)), draw = threads(host);
  const pairs = body.steps.flatMap((step, k) => step.words.flatMap((w) => { // every word by its first place in each verse; a second place hangs from the same thread
    const from = w.at.map((i) => banks[k].words[i - 1]), to = w.there.map((i) => banks[k + 1].words[i - 1]);
    return from.length && to.length ? [{ from: from[0], to: to[0], look: w.word[0] }, ...from.slice(1).map((x) => ({ from: x, to: to[0], look: w.word[0] })), ...to.slice(1).map((x) => ({ from: from[0], to: x, look: w.word[0] }))] : [];
  }));
  new ResizeObserver(() => draw(pairs)).observe(host);
  const held = body.steps.map((step, k) => [middle ? make("h3", null, `${names[k]} and ${names[k + 1]}`) : null, make("ul", { class: "proof" }, step.words.map(one)), make("p", { class: "label small" }, `${number(Math.round(step.bits))} bits`)]);
  const rows = () => Promise.all(body.steps.flatMap((step, k) => step.words.map((w) => [names[k], names[k + 1], [script(w.word[0], w.form), ` ${w.sound}`], w.gloss])));
  return [make("p", null, SAY[body.state]), body.steps.length ? behind(host, ["One", "The other", "Word", "Meaning"], rows, "The words that hold them") : host,
    held.length ? make("section", null, make("h2", null, middle ? "What holds each pair" : "What holds them"), held) : null,
    body.common.length ? make("section", null, make("h2", null, "Words both have, too few or too common to prove anything"), make("ul", { class: "proof" }, body.common.map(one))) : null,
    make("p", { class: "label small" }, body.odds)].filter(Boolean);
}

export async function show({ bridge: asked }) {
  const pair = /^[\w.]+-[\w.]+$/.test(asked) ? asked : "", refs = pair ? pair.split("-") : [], names = await Promise.all(refs.map(title));
  return { title: pair ? names.join(" and ") : "Two verses", look: "narrow", body: [make("section", null, make("h1", null, pair ? [names[0], make("br"), names[1]] : "What holds two verses together"),
    pair || AWAY ? null : make("p", null, "Name any two. You see the words that tie them, or that nothing does.")), ...(pair ? await bridge(pair) : []),
  AWAY ? make("p", { class: "label" }, "Any two verses can be set side by side in the book on your own phone. Here, the ", make("a", { href: "?map=all" }, "map"), " shows every pair that is tied.") : make("section", null, pair ? make("h2", null, "Two others") : null, picker(...refs))] };
}
