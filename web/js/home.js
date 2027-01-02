// The first page is already in the HTML. This keeps a copy, so that coming back to it needs no request, and puts at the top what is yours: the verse where you left off, and one you can nearly read.

import { record, title } from "./data.js";
import { kept, now } from "./keep.js";
import { line } from "./line.js";
import { make } from "./make.js";

const first = location.search ? null : [...document.getElementById("page").children].map((x) => x.cloneNode(true));

async function page() {
  if (first) return first.map((x) => x.cloneNode(true));
  const text = await (await fetch("./")).text();
  return [...new DOMParser().parseFromString(text, "text/html").getElementById("page").children];
}

const words = (body) => line(body.plane === "greek" ? "G" : "H", body.words, { sounds: now().help.letters, glosses: now().help.glosses });

async function yours() {
  const held = await kept(), out = [];
  if (held.place) {
    const [book, chapter, verse] = held.place.split(".");
    out.push(make("section", null, make("h2", null, "Where you left off"), make("p", null, make("a", { class: "start", href: `?verse=${book}.${chapter}&from=${verse}` }, `Go on from ${await title(held.place)}`)), words(await record(`verse/${held.place}`))));
  }
  if (held.today) out.push(make("section", null, make("h2", null, held.today.new.length ? "A verse you can nearly read" : "A verse you can read"), make("p", null, make("a", { href: `?read=${held.today.verse}` }, held.today.title)), words(await record(`verse/${held.today.verse}`))));
  return out;
}

export async function show() {
  const body = await page();
  return { title: "", body, ready: () => yours().then((mine) => body[0].isConnected && body[0].before(...mine)).catch(() => null) };
}
