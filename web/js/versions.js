// One verse and what stands beside it. The Hebrew holds still; five English Bibles slide past under it; below are the Greek, and the verses it is tied to.

import { offer } from "./copy.js";
import { record } from "./data.js";
import { kept } from "./keep.js";
import { line } from "./line.js";
import { make, number } from "./make.js";
import { curly, greek, hebrew, script } from "./rtl.js";

const part = (name, ...inside) => make("section", null, make("h2", null, name), ...inside);
const LISTED = ["This book found it. The public list of cross-references does not have it.", "The public list of cross-references has it too.", ""];
const TWICE = { "twice told": "The same thing is told in both." };

const short = (name) => name.replace(/^Bible in | (Standard Bible|Version|Bible).*$/g, "");

/** The text of a version. Words in [brackets] were added by the translators and are set in italic; the words where versions part are marked. */
function text({ text: whole, parts }) {
  let inside = false;
  const marked = new Set(parts);
  return whole.split(/\s+/).flatMap((typed, i) => {
    inside ||= typed.startsWith("[");
    const word = typed.replace(/[[\]]/g, ""), set = inside ? make("i", null, word) : word;
    if (typed.includes("]")) inside = false;
    return [i ? " " : "", marked.has(i) ? make("mark", null, set) : set];
  });
}

function slides(versions, note) {
  const strip = make("div", { class: "slides", tabindex: "0", role: "group", "aria-label": "English versions, side by side" }, versions.map((v) => make("blockquote", { id: `v-${v.code}` }, make("p", null, text(v)), make("p", { class: "label small" }, v.name))));
  const names = make("p", { class: "names" }, versions.map((v) => make("button", { type: "button", class: "plain", "data-of": v.code, onclick: () => strip.scrollTo({ left: strip.querySelector(`#v-${v.code}`).offsetLeft - strip.offsetLeft, behavior: "smooth" }) }, short(v.name))));
  const light = () => {
    const at = versions[Math.min(versions.length - 1, Math.round(strip.scrollLeft / strip.firstElementChild.getBoundingClientRect().width))];
    names.querySelectorAll("button").forEach((b) => b.toggleAttribute("aria-current", b.dataset.of === at.code));
    note.shown = at;
  };
  strip.addEventListener("scroll", light, { passive: true });
  return { box: make("div", { class: "beside" }, names, strip, make("p", { class: "label small" }, "Underlined words stand in two of these Bibles at most. That is where the translators had to choose.")), light };
}

function oldGreek(body) {
  const notes = body.greek.filter((g) => g.note).map((g) => make("p", null, greek(g.text), " ", make("i", { class: "sound" }, g.sound), ": ", g.note));
  if (body.plane === "greek") return notes.length ? part("A word with two sides", notes) : null;
  return body.greek.length ? part("In the old Greek Bible", line("G", body.greek.map((g) => [g.text, " ", g.sound, g.number, g.gloss])), notes) : null;
}

const tie = (link) => make("li", null, make("p", null, make("a", { href: `?verse=${link.verse}` }, link.title), " ", make("span", null, link.kjv.replace(/[[\]]/g, ""))),
  make("p", { class: "shared" }, link.plane === "word" ? "The same words in the same order: " : "They share ", link.shared.flatMap((w, i) => [i ? ", " : "", make("a", { href: `?word=${w.word}` }, script(w.word[0], w.form)), " ", make("i", { class: "sound" }, w.sound), ` ${w.gloss}`]), "."),
  make("p", { class: "label small" }, [link.odds, TWICE[link.sort], LISTED[link.listed]].filter(Boolean).join(" ")));

function ties({ links, more }) {
  if (!links.length) return null;
  return part("What it is tied to", make("ul", { class: "ties" }, links.map(tie)),
    more.length ? make("details", null, make("summary", null, `${number(more.length)} more, not as strong`), make("p", { class: "row" }, more.map(([ref, title]) => make("a", { href: `?verse=${ref}` }, title)))) : null);
}

export async function show({ verse, word }) {
  const [body] = await Promise.all([record(`verse/${verse}`), kept()]), language = body.plane === "greek" ? "G" : "H", [book, chapter, here] = verse.split("."), shared = { shown: body.versions[0] };
  const beside = body.versions.length ? slides(body.versions, shared) : null, turn = (to, name) => (to ? make("a", { href: `?verse=${to}` }, name) : make("span", null));
  const margin = (body.margin ?? []).map((m) => make("p", { class: "label" }, m.line, " ", m.written ? [hebrew(m.written), " is written"] : "Nothing is written", ", ", m.read ? [hebrew(m.read), " ", make("i", { class: "sound" }, m.sound), " is read."] : "and nothing is read."));
  return { title: body.name, look: "one-verse", body: [
    make("section", { class: "wide held" }, make("h1", null, body.name), body.number ? make("p", { class: "label" }, body.number) : null, body.aramaic ? make("p", { class: "label" }, body.aramaic === true ? "This verse is in Aramaic, a sister language of Hebrew." : "A few words here are Aramaic.") : null,
      make("div", { class: "still" }, line(language, body.words, { lit: (w) => `${language}${w[3]}` === word })), margin, beside?.box),
    make("p", { class: "row acts" }, make("a", { href: `?verse=${book}.${chapter}&from=${here}` }, "Read it in its chapter"), language === "H" ? make("a", { href: `?read=${verse}` }, "Read it yourself, with no English") : null),
    oldGreek(body), ties(body),
    body.claims ? part("What people say about it", make("ul", { class: "claims" }, body.claims.map(([n, claim]) => make("li", null, make("a", { href: `?claim=${n}` }, curly(claim)))))) : null,
    body.copies ? part("Where the old copies differ", body.copies.map((r) => make("p", null, r.note, make("span", { class: "label" }, r.mark === "seen" ? ` Seen in: ${r.source}.` : " From memory, not yet checked.")))) : null,
    part("Send it", offer(body, () => shared.shown)),
    make("nav", { class: "turn", "aria-label": "Nearby verses" }, turn(body.before, "Before"), turn(body.after, "After"))].filter(Boolean),
  ready: () => { beside?.light(); document.querySelector(".one.chosen")?.scrollIntoView({ block: "nearest" }); } };
}
