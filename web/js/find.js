// What was typed, read four ways: a place, something people say, a word, a verse half remembered.

import { AWAY, find, title } from "./data.js";
import { make, times } from "./make.js";
import { curly, script } from "./rtl.js";

export async function show({ find: text }) {
  const got = await find(text), parts = [];
  if (got.place) {
    parts.push(make("section", null, make("h2", null, got.place.shown), make("p", { class: "row" }, await Promise.all(got.place.verses.slice(0, 60).map(async (v) => make("a", { href: `?verse=${v}` }, await title(v)))))));
  }
  if (got.claims.length) parts.push(make("section", null, make("h2", null, "What the words say about it"), make("ul", { class: "claims" }, got.claims.map((c) => make("li", null, make("a", { href: `?claim=${c.number}` }, curly(c.claim)))))));
  if (got.words.length) {
    parts.push(make("section", null, make("h2", null, "Words"), make("ul", { class: "near" }, got.words.map((w) =>
      make("li", null, make("a", { href: `?word=${w.language}${w.number}` }, script(w.language, w.word), make("span", { class: "sound" }, w.sound), make("span", null, w.gloss), make("span", { class: "label" }, times(w.count))))))));
  }
  if (got.verses.length) {
    parts.push(make("section", null, make("h2", null, "Verses"), await Promise.all(got.verses.map(async (v) => make("div", null, make("p", null, make("a", { href: `?verse=${v.id}` }, await title(v.id))), make("p", null, v.text.replace(/[[\]]/g, "")))))));
  }
  if (!AWAY && !got.place && text.trim().split(/\s+/).length > 2) {
    parts.push(make("p", null, got.claims.length ? "Not what you heard? " : "", make("a", { href: `?ask=${encodeURIComponent(text)}` }, "Set the words beside it yourself"), "."));
  }
  if (!parts.length) parts.push(make("p", null, "Nothing was found. Try a place such as Genesis 2:22, or a word such as spirit."));
  const box = document.querySelector("header input");
  if (box && !box.value) box.value = text;
  return { title: `Found for ${text}`, body: [make("h1", null, `Found for “${text}”`), ...parts] };
}
