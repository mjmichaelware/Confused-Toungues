// The words of a verse as they stand on a page. Every page that shows a piece of the Bible draws it here.

import { make } from "./make.js";
import { script } from "./rtl.js";

const JOIN = "־";

/** A word, with the stroke that ties it to the next one. */
export const written = (text, after) => text + (after.startsWith(JOIN) ? JOIN : "");

/** One word [text, after, sound, number, meaning], with its sound and its meaning under it as asked. */
export function stack(language, [text, after, sound, number, gloss], { lit = false, link = true, sounds = true, glosses = true } = {}) {
  const inside = [script(language, written(text, after)), sounds ? make("span", { class: "sound" }, sound) : null, glosses ? make("span", { class: "means" }, gloss) : null];
  const look = `one${lit ? " chosen" : ""}${typeof lit === "string" ? ` ${lit}` : ""}`;
  return link && number ? make("a", { class: look, href: `?word=${language}${number}`, "aria-current": lit ? "true" : null }, inside) : make("span", { class: look }, inside);
}

/** A row of words. lit is asked about each one, and may answer with the name of a color. */
export const line = (language, words, { lit = () => false, look = "", ...rest } = {}) =>
  make("div", { class: `line${language === "G" ? " ltr" : ""}${look ? ` ${look}` : ""}` }, words.map((word, i) => stack(language, word, { ...rest, lit: lit(word, i) })));

/** Lists of places, one list for each line, from the widths the server worked out and the letters that fit. */
export function cut(widths, room) {
  const lines = [[]];
  widths.forEach((width, i) => {
    lines.at(-1).push(i);
    if (width > room && i + 1 < widths.length) lines.push([]);
  });
  return lines;
}
