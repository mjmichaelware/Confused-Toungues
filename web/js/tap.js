// One tap answers one question: what is this word? The answer lies at the foot of the page, and the line you were reading stays in sight.

import { record } from "./data.js";
import { make, times } from "./make.js";
import { map } from "./place.js";
import { hebrew, script } from "./rtl.js";

const EDGE = 16; // dots between the line and the card

function margin(note) {
  const text = note.words ? (note.read ? [hebrew(note.written), " is written here. What is read aloud is ", hebrew(note.read), ", ", make("i", null, note.sound), "."] : [hebrew(note.written), " is written here, but passed over when the text is read aloud."])
    : [hebrew(note.read), ", ", make("i", null, note.sound), ", is read aloud here, but is not written in the text."];
  return make("p", { class: "mark" }, text);
}

function name(found, verse) {
  const { told, first, dictionary } = found, place = (ref, title) => (ref === verse ? "this verse" : make("a", { href: `?verse=${ref}` }, title));
  return [told ? make("p", null, `${told.says} `, told.by.flatMap((w, i) => [i ? ", " : "", make("a", { href: `?word=${w.word}` }, script(w.word[0], w.form)), " ", make("i", null, w.sound), ` ${w.gloss}`]), ". ", told.outside ? `${told.outside} ` : "", "Told in ", place(told.verse, told.title), ".") : null,
    !told && first ? make("p", null, "A name. First met in ", place(...first), ".") : null,
    !told && dictionary ? make("p", { class: "label small" }, `The text does not explain it. Strong's dictionary of 1890 says: ${dictionary}`) : null];
}

const where = (place) => make("div", { class: "where" }, make("p", null, `${place.name}, ${place.kind}. `, make("span", { class: "label" }, place.line)), place.known ? map(place) : null);

/** What can be said at once stands there at once; the count, the name and the place follow. */
export function card(sheet, one, grammar) {
  const { verse, language, word, text, sound, note } = one, [, , , number, gloss, form] = word ?? [], code = number ? `${language}${number}` : "";
  const close = () => { sheet.replaceChildren(); document.body.classList.remove("carded"); }, more = make("div", { class: "more" }), [names, plainly] = grammar[form] ?? ["", ""];
  const box = make("aside", { class: "tap", role: "dialog", "aria-label": `About ${sound}`, tabindex: "-1" },
    make("button", { type: "button", class: "plain close", onclick: close }, "Close"),
    make("p", { class: "first" }, script(language, text), " ", make("i", { class: "sound" }, sound), gloss ? ` ${gloss}` : ""),
    note ? margin(note) : null, plainly ? make("p", null, plainly) : null, names ? make("p", { class: "label small" }, names) : null, more);
  sheet.replaceChildren(box);
  document.body.classList.add("carded");
  if (code) {
    record(`card/${code}`).then((body) => {
      const here = body.places.filter((p) => p.verses.includes(verse.id));
      more.replaceChildren(...[make("p", null, make("a", { href: `?word=${code}` }, script(language, body.form)), " ", make("i", { class: "sound" }, body.sound), ` is used ${times(body.count)}. `, make("a", { href: `?uses=${code}` }, "See every use")),
        ...(body.name ? name(body.name, verse.id) : []), ...(here.length ? here : body.places.slice(0, 1)).map(where)].filter(Boolean));
      sheet.dispatchEvent(new Event("grown"));
    }).catch((err) => more.replaceChildren(make("p", { class: "problem" }, err.message)));
  }
  return { box, close };
}

/** Taps and arrow keys. Only one word at a time is a stop for the Tab key, so a chapter is not a thousand stops long. */
export function steer(text, tap, open) {
  let shown = null, lit = null;
  const inSight = () => {
    if (!shown || !lit?.isConnected) return;
    const line = lit.closest(".rest").getBoundingClientRect(), top = shown.box.getBoundingClientRect().top;
    if (line.bottom > top - EDGE) scrollBy({ top: line.bottom - top + EDGE });
  };
  const choose = (el, byKey) => {
    lit?.classList.remove("lit");
    lit = el;
    el.classList.add("lit");
    shown = open(tap.get(el));
    shown.box.parentElement.addEventListener("grown", inSight, { once: true });
    inSight();
    if (byKey) shown.box.focus({ preventScroll: true });
  };
  const shut = () => { shown?.close(); shown = null; lit?.classList.remove("lit"); };
  const stop = (el) => { text.querySelector(".w[tabindex='0']")?.setAttribute("tabindex", "-1"); el.setAttribute("tabindex", "0"); };
  text.addEventListener("click", (event) => {
    const el = event.target.closest(".w");
    if (!el) { if (!event.target.closest("a")) shut(); return; }
    if (event.metaKey || event.ctrlKey || event.shiftKey) return;
    event.preventDefault();
    stop(el);
    choose(el, event.detail === 0);
  });
  text.addEventListener("keydown", (event) => {
    const el = event.target.closest(".w"), all = [...tap.keys()], on = all.indexOf(el), ahead = text.classList.contains("greek-text") ? "ArrowRight" : "ArrowLeft", back = ahead === "ArrowLeft" ? "ArrowRight" : "ArrowLeft";
    const next = { [ahead]: all[on + 1], [back]: all[on - 1] }[event.key];
    if (next) { event.preventDefault(); stop(next); next.focus(); }
    if (event.key === " " || (event.key === "Enter" && !el?.href)) { event.preventDefault(); if (el) choose(el, true); }
  });
  document.addEventListener("keydown", function away(event) {
    if (!text.isConnected) { document.removeEventListener("keydown", away); document.body.classList.remove("carded"); return; }
    if (event.key === "Escape" && shown) { const from = lit; shut(); from?.focus(); }
  });
  new MutationObserver(() => { const first = text.querySelector(".w"); if (first && !text.querySelector(".w[tabindex='0']")) first.setAttribute("tabindex", "0"); }).observe(text, { childList: true });
}
