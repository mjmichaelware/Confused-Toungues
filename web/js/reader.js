// The text. A chapter set like a page of a book: the Hebrew large, each line ending where a reader breathes, and help under it only if you want it.

import { record } from "./data.js";
import { keep, kept, now } from "./keep.js";
import { cut, written } from "./line.js";
import { make } from "./make.js";
import { bare, hebrew, script } from "./rtl.js";
import { dress, panel } from "./size.js";
import { card, steer } from "./tap.js";
import { choose } from "./the_name.js";

const SHEET = 50; // Hebrew letters on a line of a printed page, beside the margin to write in
const WAIT = 1000; // a place is kept after the page has lain still this long, not at every turn of the scroll
const DOUBT = {
  doubtful: "The oldest copies do not have this verse, or place it elsewhere.",
  "doubtful end": "The oldest copies do not have the last words of this verse.",
};
const ARAMAIC = "The line at the side marks Aramaic, a sister language of Hebrew, written with the same letters.";
const PROBE = { H: "בראשית ברא אלהים את השמים ואת הארץ", G: "ἐν ἀρχῇ ἦν ὁ λόγος καὶ ὁ λόγος" };
const SOUND = 0.46, MEANS = 0.43, WIDEST = 9.5; // the width of a letter of the help, and the widest it may be, in Hebrew letters

/** The words as they are read aloud. Where the margin has another reading, that is the one shown, with a small sign. */
export function aloud(verse) {
  const out = verse.words.map((word, i) => ({ at: i, word, text: word[0], after: word[1], sound: word[2] }));
  for (const note of verse.margin ?? []) {
    const first = out.findIndex((w) => w.at === note.at - 1);
    if (!note.words) out.splice(first + 1, 0, { at: note.at - 1, word: null, text: note.read, after: " ", sound: note.sound, note });
    else if (!note.read) Object.assign(out[first], { note, silent: true });
    else {
      const last = out[first + note.words - 1];
      out.splice(first, note.words, { ...out[first], text: note.read, after: last.after, sound: note.sound, note, ends: last.at });
    }
  }
  return out;
}

/** How many Hebrew letters fit beside each other on this screen, in the size that was chosen. */
function room(text, language) {
  const probe = make("span", { class: "w probe" }, script(language, PROBE[language]));
  text.append(probe);
  const letter = probe.getBoundingClientRect().width / PROBE[language].length;
  probe.remove();
  return Math.max(6, (text.clientWidth - parseFloat(getComputedStyle(text).getPropertyValue("--side")) * parseFloat(getComputedStyle(document.documentElement).fontSize)) / letter);
}

/** The same measure for a verse with help under it, where a long meaning takes more room than its word. */
function narrowed(fits, words, help) {
  if (!help.letters && !help.glosses) return fits;
  const plain = words.reduce((sum, w) => sum + bare(w.text).length + 1, 0);
  const wide = words.reduce((sum, w) => sum + 1 + Math.max(bare(w.text).length, help.letters ? SOUND * w.sound.length : 0, help.glosses ? Math.min(WIDEST, MEANS * (w.word?.[4].length ?? 0)) : 0), 0);
  return (fits * plain) / wide;
}

function word(one, language, lit, help) {
  const number = one.word?.[3], text = written(help.vowels || language === "G" ? one.text : bare(one.text), one.after);
  const look = ["w", one.note && "noted", one.silent && "silent", number && lit === `${language}${number}` && "chosen"].filter(Boolean).join(" ");
  const inside = [script(language, text), one.note ? make("span", { class: "sign", "aria-hidden": "true" }, "°") : null,
    help.letters ? make("span", { class: "sound" }, one.sound) : null, help.glosses ? make("span", { class: "means" }, one.word?.[4] ?? "") : null];
  return make("a", { class: look, href: number ? `?word=${language}${number}` : null, role: number ? null : "button", tabindex: "-1" }, inside);
}

function number(verse, chapter) {
  const [, , here] = verse.id.split("."), [, there, its] = verse.english.split(".");
  const title = verse.number?.startsWith("This is the title"), other = !title && (there !== String(chapter) || its !== here) ? (there === String(chapter) ? its : `${there}:${its}`) : "";
  return make("a", { class: "no", href: `?verse=${verse.id}`, "aria-label": `Verse ${here}${title ? ", the title" : other ? `, ${there}:${its} in English` : ""}` }, here, title || other ? make("span", { class: "its" }, title ? "title" : other) : null);
}

function set(verse, body, { lit, help, fits, tap }) {
  const language = verse.plane === "greek" ? "G" : "H", words = aloud(verse), half = verse.half ?? Infinity, aramaic = verse.aramaic === true;
  const widths = words.map((w) => verse.rests[w.ends ?? w.at]);
  words.forEach((w, i) => { if (words[i + 1]?.at === w.at) widths[i] = 0; }); // a word that is only read stays on the line of the word before it
  const rows = cut(widths, narrowed(fits, words, help)).map((places) => make("p", { class: `rest${words[places[0]].at >= half ? " in" : ""}` }, places.flatMap((i) => {
    const el = word(words[i], language, lit, help);
    if (verse.aramaic?.includes?.(words[i].at + 1)) el.classList.add("foreign");
    tap.set(el, { verse, language, ...words[i] });
    return [el, written("", words[i].after) ? null : " "];
  })));
  const gap = verse.gaps?.at(-1), last = gap && gap[0] === verse.words.length ? ` gap-${gap[1]}` : "";
  return make("section", { class: `verse${aramaic ? " aramaic" : ""}${last}`, id: verse.id, "aria-label": `Verse ${verse.id.split(".")[2]}` }, number(verse, body.chapter), make("div", { class: "lines" }, rows), DOUBT[verse.mark] ? make("p", { class: "label small" }, DOUBT[verse.mark]) : null);
}

/** What a reader has to know about this page before the first line, and nothing else. */
function notices(body) {
  const numbers = body.verses.some((v) => v.number), aramaic = body.verses.some((v) => v.aramaic), margin = body.verses.some((v) => v.margin);
  return [numbers ? "The second, smaller number is the one in English Bibles." : "", aramaic ? ARAMAIC : "", margin ? "A small ring marks a word that is read one way and written another. Tap it to see both." : ""].filter(Boolean).map((text) => make("p", { class: "label small" }, text));
}

function watchPlace(text) {
  let clock = 0;
  const settle = () => {
    if (!text.isConnected) { removeEventListener("scroll", later); return; }
    const first = [...text.children].find((v) => v.getBoundingClientRect().bottom > innerHeight * 0.15);
    if (first && first.id !== now().place) keep("place", first.id);
  };
  const later = () => { clearTimeout(clock); clock = setTimeout(settle, WAIT); };
  addEventListener("scroll", later, { passive: true });
  later();
}

/** Lines cut for the paper while it prints, and for the screen again after. */
function watchPrint(text, fill) {
  const before = () => (text.isConnected ? fill(SHEET) : stop()), after = () => text.isConnected && fill();
  const stop = () => { removeEventListener("beforeprint", before); removeEventListener("afterprint", after); };
  addEventListener("beforeprint", before);
  addEventListener("afterprint", after);
}

/** Set the text again when the page has become wider or narrower, and hold the verse that was at the top. */
function watchWidth(text, draw) {
  let wide = text.clientWidth, clock = 0;
  const watch = new ResizeObserver(() => {
    if (!text.isConnected) { watch.disconnect(); return; }
    if (text.clientWidth === wide) return;
    wide = text.clientWidth;
    clearTimeout(clock);
    clock = setTimeout(draw, 120);
  });
  watch.observe(text);
}

export async function show({ verse: asked, word: lit, from }) {
  const [book, chapter] = asked.split("."), [body] = await Promise.all([record(`chapter/${book}.${chapter}`), Promise.race([kept(), new Promise((go) => setTimeout(go, 400))])]);
  const greek = body.verses[0].plane === "greek", text = make("div", { class: `text${greek ? " greek-text" : ""}${body.verses.some((v) => v.number) ? " two-numbers" : ""}` }), tap = new Map(), sheet = make("div", { class: "sheet" });
  const fill = (fits = room(text, greek ? "G" : "H")) => {
    const help = now().help, options = { lit, help, tap, fits };
    tap.clear();
    text.classList.toggle("plain", !help.letters && !help.glosses);
    text.replaceChildren(...body.verses.map((verse) => set(verse, body, options)));
  };
  const draw = () => {
    const top = [...text.children].find((v) => v.getBoundingClientRect().bottom > 0), held = top?.getBoundingClientRect().top;
    fill();
    if (top && scrollY > 0) scrollBy(0, document.getElementById(top.id).getBoundingClientRect().top - held);
  };
  steer(text, tap, (one) => card(sheet, one, body.grammar));
  const ask = !greek && now().help.letters && !now().name && !now().asked && body.verses.some((v) => v.words.some((w) => w[2].includes("YHWH"))) ? make("aside", { class: "ask" }) : null;
  ask?.append(choose(() => { ask.remove(); draw(); }), make("button", { type: "button", class: "plain", onclick: () => { keep("asked", "yes").catch(() => null); ask.remove(); } }, "Leave the letters as they are"));
  const turn = (to, name) => (to ? make("a", { href: `?verse=${to}` }, name) : make("span", null));
  return { title: body.title, look: "reader", body: [
    make("header", { class: "head" }, make("h1", null, body.title), greek ? null : make("a", { href: `?chapter=${book}.${chapter}` }, "Before you read it")), panel(draw, !greek), ...notices(body), ask, text,
    make("nav", { class: "turn", "aria-label": "Nearby chapters" }, turn(body.before, "Before"), turn(body.after, "After")), sheet].filter(Boolean),
  ready: () => {
    dress();
    fill();
    document.fonts?.ready.then(() => text.isConnected && draw());
    if (from) document.getElementById(`${book}.${chapter}.${from}`)?.scrollIntoView({ block: "start" });
    watchPlace(text);
    watchWidth(text, draw);
    watchPrint(text, fill);
  } };
}
