// Something people say about the Bible, and what the words say. One page for a checked claim, one for a new one, one list of them all.

import { ask, record } from "./data.js";
import { added, make, number, times } from "./make.js";
import { curly, hebrew, mixed, script } from "./rtl.js";

const part = (name, ...inside) => make("section", null, make("h2", null, name), ...inside);
const code = (w) => `${w.language}${w.number}`;
const claimLink = ([n, text]) => make("li", null, make("a", { href: `?claim=${n}` }, curly(text)));
const MARKS = {
  "not checked": "Nobody has checked this one for the book yet. These are the words themselves, so you can look.",
  proposed: "Proposed. It waits for your yes and is not part of the book.",
};

function oneWord([text, after, sound, n, gloss], verse, lit) {
  const key = `${verse.language}${n}`, chosen = lit.has(key);
  const inside = [script(verse.language, text + (after.startsWith("־") ? "־" : "")), make("span", { class: "sound" }, sound), make("span", { class: "means" }, gloss)];
  return n === null ? make("span", { class: "one" }, inside) : make("a", { class: `one${chosen ? " chosen" : ""}`, href: `?word=${key}`, "aria-current": chosen ? "true" : null }, inside);
}

/** The first verse in full. Every other one is its words that matter and its English. */
function passage(verse, lit, first) {
  const english = verse.versions.kjv ?? verse.versions.web, held = verse.words.filter((w) => lit.has(`${verse.language}${w[3]}`));
  const one = [...lit].find((key) => verse.words.some((w) => `${verse.language}${w[3]}` === key));
  return make("div", { class: "passage" },
    make("p", null, make("a", { href: `?verse=${verse.verse}${one ? `&word=${one}` : ""}` }, verse.title)),
    first || held.length ? make("div", { class: `line${verse.language === "G" ? " ltr" : ""}` }, (first ? verse.words : held).map((w) => oneWord(w, verse, lit))) : null,
    english ? make("p", null, added(english)) : null);
}

function wordCard(w) {
  const where = w.books.length === 1 ? `, in ${w.books[0][0]}` : w.books.length ? `, most in ${w.books.slice(0, 3).map(([book, n]) => `${book} ${number(n)}`).join(", ")}` : "";
  return make("li", null, make("a", { href: `?word=${code(w)}` }, script(w.language, w.word), make("span", { class: "sound" }, w.sound), make("span", null, w.gloss)),
    make("p", { class: "label" }, `Used ${times(w.count)}`, where, "."),
    w.partners.length ? make("p", { class: "label" }, w.language === "H" ? "Old Greek: " : "Stands for the Hebrew ",
      w.partners.flatMap(([form, sound, percent], i) => [i ? ", " : "", script(w.language === "H" ? "G" : "H", form), ` ${sound} ${percent}%`]), ".") : null);
}

const words = (name, list) => (list.length ? part(name, make("ul", { class: "near cards" }, list.map(wordCard))) : null);

function absent(list) {
  return list.length ? part("Words that are not there", make("ul", null, list.map((w) => make("li", null, make("a", { href: `?word=${code(w)}` }, script(w.language, w.word)), " ", make("i", null, w.sound), `, ${w.gloss}, is nowhere in ${w.inside}.`)))) : null;
}

function copies(list) {
  return list.length ? part("Where the old copies differ", list.map((r) => make("p", null, r.note, make("span", { class: "label" }, r.mark === "seen" ? ` Seen in: ${r.source}.` : " From memory, not yet checked.")))) : null;
}

function sayings(body) {
  if (body.state === "not checked") {
    return [part("Still argued", body.readings.length ? body.readings.map((r) => make("p", null, mixed(r.reading))) : make("p", null, "Not checked. This does not mean that nobody argues about it."))];
  }
  return [["What the words say", "says"], ["What they do not say", "does_not"], ["Still argued", "argued"], ["Say it aloud", "aloud"]].filter(([, key]) => body[key])
    .map(([name, key]) => part(name, make("p", key === "aloud" ? { class: "aloud" } : null, mixed(body[key]))));
}

function card(body) {
  const note = make("p", { class: "label", role: "status" }), place = make("div", { class: "card" });
  const button = make("button", { type: "button", onclick: async () => {
    button.disabled = true;
    try { place.replaceChildren(...(await (await import("./share.js")).offer(body))); note.textContent = ""; }
    catch (err) { note.textContent = err.message; }
    button.disabled = false;
  } }, "Make a picture to send");
  return part("Send it", make("p", null, button), note, place);
}

async function everything() {
  const sections = await record("claims"), count = sections.reduce((sum, [, rows]) => sum + rows.length, 0);
  return { title: "What people say", body: [make("section", null, make("h1", null, "What people say"), make("p", null, `${count} things people say about the Bible, each set beside the words.`)),
    ...sections.map(([name, rows]) => part(name, make("ul", { class: "claims" }, rows.map(claimLink))))] };
}

export async function show(asked) {
  if (asked.claim === "all") return everything();
  const body = asked.claim ? await record(`claim/${asked.claim}`) : await ask(asked.ask), checked = body.state === "checked";
  const lit = new Set(body.words.map(code)), mark = MARKS[body.state];
  const head = make("section", { class: "wide" }, make("p", { class: "label" }, checked ? "People say" : "You asked about"), make("h1", null, mixed(body.claim)), mark ? make("p", { class: "mark" }, mark) : null,
    body.verses.length ? body.verses.slice(0, 1).map((v) => passage(v, lit, true)) : make("p", null, "No verse was found for this. Try a place, such as Genesis 2:21, or a few words of the verse."));
  const facts = [words(body.words.length > 1 ? "The words" : "The word", body.words), words("Compare", body.compare), absent(body.absent)].filter(Boolean);
  const places = body.verses.length > 1 ? make("div", { class: "side" }, part("The other places", body.verses.slice(1).map((v) => passage(v, lit)))) : null;
  const right = make("div", { class: "side answer" }, [...sayings(body), copies(body.copies), body.others.length ? part(checked ? "Asked about the same verses" : "Checked ones that are near it", make("ul", { class: "claims" }, body.others.map(claimLink))) : null,
    checked && body.verses.length ? card(body) : null].filter(Boolean));
  return { title: body.claim, look: "two", body: [head, facts.length ? make("div", { class: "side" }, facts) : null, right, places].filter(Boolean) };
}
