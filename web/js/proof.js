// The words that prove a link, and where they stand in a verse. Every page that shows a link draws its proof here.

import { record } from "./data.js";
import { make } from "./make.js";
import { script } from "./rtl.js";

/** The words two verses share, each a link. Their forms come a moment later. */
export function shared(codes) {
  return codes.map((code) => {
    const at = make("a", { href: `?word=${code}` }, code);
    record(`card/${code}`).then((c) => at.replaceChildren(script(code[0], c.form), " ", make("i", null, c.sound))).catch(() => null);
    return [at, " "];
  });
}

/** Places of a word among the words of a verse record, from 0. A Greek number in a Hebrew verse points to the Hebrew word behind it. */
export function stands(verse, code) {
  const number = Number(code.slice(1));
  if (code[0] === "G" && verse.plane !== "greek") return verse.greek.filter((g) => g.number === number).map((g) => g.at - 1);
  return verse.words.flatMap((word, i) => (word[3] === number ? [i] : []));
}
