// One verse, word by word, with the English beside it. Any word opens its own page.

import { record, title } from "./data.js";
import { added, make } from "./make.js";
import { curly, hebrew, script } from "./rtl.js";

const ENGLISH = [["kjv", "King James"], ["web", "World English Bible"], ["bsb", "Berean Standard Bible"]];
const DOUBT = {
  doubtful: "The oldest copies do not have this verse, or place it elsewhere.",
  "doubtful end": "The oldest copies do not have the last words of this verse.",
};

function line(row, chosen) {
  const language = row.plane === "greek" ? "G" : "H";
  return make("div", { class: `line${language === "G" ? " ltr" : ""}` }, row.words.map(([text, after, sound, number, gloss]) => {
    const lit = number !== null && `${language}${number}` === chosen, inside = [script(language, text + (after.startsWith("־") ? "־" : "")), make("span", { class: "sound" }, sound), make("span", { class: "means" }, gloss)];
    return number === null ? make("span", { class: "one" }, inside) : make("a", { class: `one${lit ? " chosen" : ""}`, href: `?word=${language}${number}`, "aria-current": lit ? "true" : null }, inside);
  }));
}

async function whole(body, row, chosen) {
  const at = body.verses.indexOf(row), english = row.english !== row.id ? make("p", { class: "label" }, `English Bibles number it ${await title(row.english)}.`) : null;
  const turn = (to, word) => (to ? make("a", { href: `?verse=${to}` }, word) : make("span", null));
  return [
    make("section", { class: "wide verse-text" }, make("h1", null, await title(row.id)), english, DOUBT[row.mark] ? make("p", { class: "label" }, DOUBT[row.mark]) : null, line(row, chosen),
      row.margin?.length ? make("p", { class: "label" }, "The margin reads ", row.margin.flatMap(([, written, read], i) => [i ? "; " : "", hebrew(read || "nothing"), " where the text has ", hebrew(written)]), ".") : null),
    make("section", { class: "verse-text" }, ENGLISH.filter(([code]) => row.versions[code]).map(([code, name]) => make("blockquote", null, make("p", null, added(row.versions[code])), make("p", { class: "label small" }, name)))),
    row.claims || row.copies ? make("section", null,
      row.claims ? [make("h2", null, "What people say about it"), make("ul", { class: "claims" }, row.claims.map(([n, text]) => make("li", null, make("a", { href: `?claim=${n}` }, curly(text)))))] : null,
      row.copies ? [make("h2", null, "Where the old copies differ"), row.copies.map((r) => make("p", null, r.note, make("span", { class: "label" }, r.mark === "seen" ? ` Seen in: ${r.source}.` : " From memory, not yet checked.")))] : null) : null,
    make("nav", { class: "wide turn", "aria-label": "Nearby verses" }, turn(body.verses[at - 1]?.id ?? body.before, "Before"), turn(`${body.book}.${body.chapter}`, body.title), turn(body.verses[at + 1]?.id ?? body.after, "After"))].filter(Boolean);
}

export async function show({ verse, word }) {
  const [book, chapter, number] = verse.split("."), body = await record(`chapter/${book}.${chapter}`);
  if (number) {
    const row = body.verses.find((v) => v.id === verse);
    if (!row) throw new Error(`${body.title} has ${body.verses.length} verses.`);
    return { title: await title(verse), body: await whole(body, row, word), ready: () => document.querySelector(".one.chosen")?.scrollIntoView({ block: "nearest" }) };
  }
  const rows = body.verses.map((v) => make("section", null, make("h2", null, make("a", { href: `?verse=${v.id}` }, v.id.split(".")[2])), line(v, word)));
  return { title: body.title, body: [make("h1", null, body.title), ...rows,
    make("nav", { class: "turn", "aria-label": "Nearby chapters" }, body.before ? make("a", { href: `?verse=${body.before}` }, "Before") : make("span", null), body.after ? make("a", { href: `?verse=${body.after}` }, "After") : null)] };
}
