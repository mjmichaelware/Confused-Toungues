// One word: its uses around it, then its forms, its partners in translation, its neighbors, and last its root.

import { books, record, title } from "./data.js";
import { line } from "./line.js";
import { added, make, number, times } from "./make.js";
import { curly, greek, hebrew, mixed, script } from "./rtl.js";
import { wheel } from "./wheel.js";

const MANY = 120; // above this many uses the lists of places stay folded
const part = (name, ...inside) => make("section", null, make("h2", null, name), ...inside);
const near = (w, more) => make("li", null, make("a", { href: `?word=${w.language ?? "H"}${w.number}` }, script(w.language, w.word), make("span", { class: "sound" }, w.sound), make("span", null, w.gloss), more));
const share = (percent) => make("span", { class: "bar", style: { "--share": `${percent}%` } });

/** Every use, by book. Each reference opens its verse with this word lit. */
function places(body, all) {
  const names = new Map(all.map((b) => [b[0], b[1]])), code = body.language + body.number;
  const refs = (book) => {
    const found = new Map();
    for (const ref of body.uses[book]) found.set(ref, (found.get(ref) ?? 0) + 1);
    return make("p", { class: "refs" }, [...found].map(([ref, n]) => {
      const at = ref.replace(".", ":"), more = n > 1 ? `, ${times(n)}` : "";
      return make("a", { href: `?verse=${book}.${ref}&word=${code}`, "aria-label": `${names.get(book)} ${at}${more}` }, at, n > 1 ? make("sup", { class: "label" }, `×${n}`) : null);
    }));
  };
  return make("div", { class: `places${body.count > MANY ? " folded" : ""}` }, Object.entries(body.uses).map(([book, found]) => {
    const head = [names.get(book), make("span", { class: "count label" }, number(found.length))];
    if (body.count <= MANY) return make("section", { id: book }, make("h3", null, head), refs(book));
    const fold = make("details", { id: book }, make("summary", null, head));
    fold.addEventListener("toggle", () => { if (fold.open && fold.children.length === 1) fold.append(refs(book)); });
    return fold;
  }));
}

const flow = (language, n) => make("p", null, make("a", { href: `?river=${language}${n}` }, "Follow it from Hebrew through Greek into English"));

function greekPartners(found, n) {
  if (!found.places) return null;
  const rows = found.partners.map((p) => make("li", null,
    make("a", { href: `?word=G${p.number}` }, greek(p.form), " ", make("i", null, p.sound)), make("span", { class: "count" }, `${p.percent}%`), share(p.percent),
    p.also.length ? make("span", { class: "also" }, "also stands for ", p.also.flatMap((a, i) => [i ? ", " : "", make("a", { href: `?word=H${a.number}` }, hebrew(a.word)), ` ${a.gloss} ${a.percent}%`])) : null));
  if (found.other.percent) {
    rows.push(make("li", null, make("span", null, "other words", found.other.forms.length ? [", such as ", found.other.forms.flatMap((f, i) => [i ? " and " : "", greek(f)])] : ""),
      make("span", { class: "count" }, `${found.other.percent}%`), share(found.other.percent)));
  }
  return part("In the old Greek Bible", rows.length ? make("ul", { class: "shares from-greek" }, rows) : make("p", null, "No Greek word is matched to it."),
    found.none ? make("p", { class: "label small" }, `In ${number(found.none)} of ${number(found.places)} places no Greek word is matched.`) : null, found.partners.length ? flow("H", n) : null);
}

function english(body) {
  const rows = body.english.filter((e) => e[2] > 0);
  return part("In English", rows.length
    ? make("ul", { class: "shares" }, rows.map(([gloss, , percent]) => make("li", null, make("span", null, gloss), make("span", { class: "count" }, `${percent}%`), share(percent))))
    : make("p", null, "It is a small word, and English has no one word for it."),
  body.king_james.length ? make("p", null, make("span", { class: "label" }, "The King James has "), body.king_james.join(", "), ".") : null);
}

function forms(body) {
  if (!body.forms.length) return null;
  const verb = body.forms.some((f) => f.stem), shown = body.forms.slice(0, 12), rest = body.forms.slice(12);
  const row = (f) => make("tr", null, make("td", null, hebrew(f.text)), make("td", null, make("i", null, f.sound)),
    make("td", null, [f.stem, verb ? f.form : "", f.who.replaceAll(", ", " "), f.joined ? "with an ending" : ""].filter(Boolean).join(" ")), make("td", { class: "count" }, number(f.times)));
  const lines = make("tbody", null, shown.map(row));
  const more = rest.length ? make("button", { type: "button", onclick: () => { lines.append(...rest.map(row)); more.remove(); } }, `Show ${rest.length} more forms`) : null;
  return part("Its forms in the text", body.stems.length ? make("p", null, make("span", { class: "label" }, "By stem: "), body.stems.map(([name, n]) => `${name} ${number(n)}`).join(", "), ".") : null,
    make("div", { class: "scroll" }, make("table", null, make("thead", null, make("tr", null, ["form", "sound", "what it is"].map((x) => make("th", { scope: "col" }, x)), make("th", { scope: "col", class: "count" }, "uses"))), lines)), more);
}

const claims = (body) => (body.claims.length ? part("What people say about it", make("ul", { class: "claims" }, body.claims.map(([n, text]) => make("li", null, make("a", { href: `?claim=${n}` }, curly(text)))))) : null);

function confused(body) {
  if (!body.same_letters.length && !body.look_alikes.length) return null;
  return part("Easy to mix up with", make("ul", { class: "near" },
    body.same_letters.map((w) => near(w, make("span", { class: "label" }, "same letters"))), body.look_alikes.map((w) => near(w, make("span", { class: "label" }, "one letter apart")))));
}

async function example(body) {
  if (!body.example) return null;
  const { verse, words, here, kjv } = body.example;
  return part("A verse to meet it in",
    make("p", null, make("a", { href: `?verse=${verse}&word=H${body.number}` }, await title(verse))),
    line("H", words, { lit: (_, i) => here.includes(i + 1), link: false, glosses: false }),
    make("p", null, added(kjv)));
}

async function hebrewParts(body) {
  return [english(body), greekPartners(body.greek, body.number), await example(body), forms(body), confused(body),
    body.company.length ? part("Often found near", make("ul", { class: "near" }, body.company.map((w) => near(w, make("span", { class: "label" }, `${w.verses} verses`))))) : null,
    claims(body),
    body.root ? part("Its root, as history", make("ul", { class: "near" }, near(body.root)), make("p", { class: "label" }, body.root.note)) : null];
}

function greekParts(body) {
  return [body.hebrew.length ? part("The Hebrew it stands for", make("p", { class: "label" }, "In the old Greek translation of the Hebrew Bible."),
    make("ul", { class: "shares from-greek" }, body.hebrew.map((h) => make("li", null, make("a", { href: `?word=H${h.number}` }, hebrew(h.word), " ", make("i", null, h.sound), ` ${h.gloss}`), make("span", { class: "count" }, `${h.percent}%`), share(h.percent))))) : null,
  part("In English", make("p", null, body.glosses.map(([g, n]) => `${g} ${number(n)}`).join(", "), "."), flow("G", body.number)), claims(body)];
}

export async function show({ word }) {
  const [body, all] = await Promise.all([record(`word/${word}`), books()]);
  const isGreek = body.language === "G", kind = isGreek ? ["Greek word"] : [body.kinds.join(" or "), body.aramaic === body.count ? "Aramaic" : ""].filter(Boolean);
  const middle = [make("h1", { class: body.word.replace(/[\u0591-\u05C7]/g, "").length > 4 ? "long" : null }, script(body.language, body.word))], under = [
    make("p", { class: "gloss" }, make("i", null, body.sound), ` ${body.gloss}`), make("p", { class: "label" }, `${kind.join(", ")}, used ${times(body.count)}`)];
  const note = body.note && make("p", null, mixed(body.note.note), " ", make("a", { href: `?verse=${body.note.verse}&word=${word}` }, await title(body.note.verse)));
  const first = make("section", { class: `wide${isGreek ? " greek-word" : ""}` }, wheel(all.filter((b) => (b[2] === "greek") === isGreek), body.uses, middle), make("div", { class: "name" }, under), note ? make("div", { class: "note" }, note) : null);
  return { title: `${body.sound}: ${body.gloss}`, look: "two", body: [first, part("Every place it is used", places(body, all)), make("div", { class: "side" }, (isGreek ? greekParts(body) : await hebrewParts(body)).filter(Boolean))] };
}
