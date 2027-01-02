// A verse to read for yourself: to the rest and on, with as much help as you left switched on. And your notes.

import { written } from "./line.js";
import { added, make, number } from "./make.js";
import { mine, tell } from "./mine.js";
import { hebrew } from "./rtl.js";

const ASK = { verb: "Tap the verb in each half. A half may have none.", front: "Tap what was moved in front of the verb." };
const LISTENER = globalThis.SpeechRecognition ?? globalThis.webkitSpeechRecognition;

/** The browser's own Hebrew voice, or null. Some browsers bring their list of voices a moment late. */
async function hebrewVoice() {
  const voices = globalThis.speechSynthesis;
  if (!voices) return null;
  if (!voices.getVoices().length) await new Promise((done) => { voices.addEventListener("voiceschanged", done, { once: true }); setTimeout(done, 700); });
  return voices.getVoices().find((v) => /^(he|iw)\b/i.test(v.lang)) ?? null;
}

async function hear(body, note) {
  const voice = await hebrewVoice();
  if (voice) {
    const say = new SpeechSynthesisUtterance(body.words.map((w) => w[0]).join(" "));
    say.voice = voice; say.lang = voice.lang; say.rate = 0.75;
    speechSynthesis.cancel(); speechSynthesis.speak(say);
    note.replaceChildren(make("p", { class: "label" }, "The voice is modern Israeli. Nobody living has heard how King David spoke."));
    return;
  }
  const got = await tell("say", { verse: body.verse });
  note.replaceChildren(make("p", { class: "sound" }, got.sound), make("p", { class: "label" }, got.line));
}

/** What the browser's recognizer wrote down, or null when this browser has none. */
function listen() {
  if (!LISTENER) return Promise.resolve(null);
  return new Promise((done) => {
    const ear = new LISTENER();
    ear.lang = "he-IL";
    ear.onresult = (event) => done(event.results[0][0].transcript);
    ear.onerror = ear.onend = () => done("");
    ear.start();
  });
}

async function speak(body, held, note, words) {
  if (!held.listening) {
    note.replaceChildren(make("p", null, held.about), make("button", { type: "button", onclick: async () => { Object.assign(held, await tell("switch", { name: "listening", on: true })); await speak(body, held, note, words); } }, "Turn it on"));
    return;
  }
  note.replaceChildren(make("p", { class: "label" }, "Listening."));
  const heard = await listen(), got = await tell("heard", heard === null ? { verse: body.verse } : { verse: body.verse, heard });
  words.forEach((w, i) => w.classList.toggle("heard", got.found.includes(i + 1)));
  note.replaceChildren(make("p", null, got.line));
}

function notes(body) {
  const list = make("ul", { class: "notes" }), text = make("textarea", { rows: 3, "aria-label": "Your note", placeholder: "What you see here" });
  const draw = (rows) => list.replaceChildren(...rows.map((r) => make("li", null, make("p", null, r.text), make("p", { class: "label" }, `Yours, ${r.time} `,
    make("button", { type: "button", class: "plain", onclick: async () => { await tell("note-out", { number: r.number }); draw(rows.filter((x) => x !== r)); } }, "Take out")))));
  const problem = make("p", { class: "label", role: "status" });
  draw(body.notes);
  return make("section", null, make("h2", null, "Your notes"), list, text, make("p", null, make("button", { type: "button", onclick: async () => {
    try { draw((await tell("note", { verse: body.verse, text: text.value })).notes); text.value = ""; problem.textContent = ""; } catch (err) { problem.textContent = err.message; }
  } }, "Keep it")), problem);
}

async function one({ read, bare, find }) {
  const [body, held] = await Promise.all([mine("verse", { verse: read }), mine("switches")]), help = held.help;
  const note = make("div", { class: "told", role: "status" }), told = make("p", { class: "label" }), acts = make("div", { class: "choices" }), text = make("div", { class: "halves" }), all = new Map(), state = { cut: "halves", bare: Boolean(bare) || !help.vowels, find };

  const word = (at) => {
    const [form, after, sound, , gloss] = body.words[at - 1];
    const inside = [hebrew(written(state.bare ? body.bare[at - 1] : form, after)), help.letters && !state.bare ? make("span", { class: "sound" }, sound) : null, help.glosses && !state.bare && !state.find ? make("span", { class: "means" }, gloss) : null];
    const el = make("button", { type: "button", class: "one word", onclick: () => tap(at, el) }, inside);
    all.set(at, el);
    return el;
  };
  const answer = { verb: body.verbs.flatMap((h) => h.verbs), front: body.front.front };
  const tap = (at, el) => {
    const [form, , sound, n, gloss] = body.words[at - 1];
    if (state.find) { el.classList.toggle("tapped"); return; }
    note.replaceChildren(make("p", null, n ? make("a", { href: `?word=H${n}` }, hebrew(form)) : hebrew(form), " ", make("i", null, sound), `, ${gloss}`));
    all.forEach((x) => x.classList.toggle("chosen", x === el));
  };
  const press = (name, act, kind) => make("button", { type: "button", class: kind, onclick: async (event) => {
    event.target.disabled = true;
    try { await act(event.target); } catch (err) { note.replaceChildren(make("p", { class: "problem" }, err.message)); }
    event.target.disabled = false;
  } }, name);
  const draw = () => {
    const lines = state.cut === "whole" ? [body.words.map((_, i) => i + 1)] : body[state.cut];
    text.replaceChildren(...lines.map((half) => make("div", { class: "line" }, half.map(word))));
    told.textContent = ASK[state.find] ?? "Read to the end of the line, breathe, go on. Tap a word for its meaning.";
    acts.replaceChildren(...(state.find ? [press("Show me", settle)] : [press("Hear it", () => hear(body, note)), press("Say it", () => speak(body, held, note, [...all.values()]))]));
    note.replaceChildren();
  };
  const settle = () => {
    all.forEach((el, at) => { el.classList.toggle("chosen", answer[state.find].includes(at)); });
    const said = state.find === "verb" ? body.verbs.map((h) => h.line) : [body.front.line || "It stands in front of the verb, so the weight is on it."];
    note.replaceChildren(make("p", null, answer[state.find].length ? "The gold line is under it." : ""), ...said.filter(Boolean).map((x) => make("p", null, x)));
  };
  const choice = (key, name, options) => make("fieldset", { class: "pick" }, make("legend", null, name), options.map(([value, shown]) => make("label", null, make("input", { type: "radio", name: key, checked: state[key] === value, onchange: () => { state[key] = value; draw(); } }), make("span", null, shown))));
  const meant = make("blockquote", { hidden: true }, make("p", null, added(body.versions.kjv ?? body.versions.web)), make("p", { class: "label small" }, body.versions.kjv ? "King James" : "World English Bible"));
  draw();
  return { title: body.title, look: "trainer", body: [
    make("section", null, make("h1", null, make("a", { href: `?verse=${body.verse}` }, body.title)), told, text, note, acts,
      choice("cut", "Lines", [["whole", "Whole"], ["halves", "Halves"], ["quarters", "Quarters"]]), choice("bare", "Letters", [[false, "With vowels"], [true, "Letters only"]]),
      choice("find", "Do", [[undefined, "Read"], ["verb", "Verbs"], ["front", "What moved"]])),
    make("section", null, press("Show the English", (at) => { meant.hidden = false; at.remove(); }), meant,
      press("I have read it", async (at) => { const got = await tell("read", { verse: body.verse }); at.replaceWith(make("p", null, `Kept. You have met ${number(got.words)} words. `, make("a", { href: "?learn=today" }, "Back to today"))); }, "wide-button")),
    notes(body)] };
}

async function kept() {
  const { notes: rows } = await mine("notes");
  return { title: "Your notes", body: [make("section", null, make("h1", null, "Your notes"), make("p", { class: "label" }, "These are yours. They stay on this phone, and the book never shows them as its own."),
    rows.length ? make("ul", { class: "notes" }, rows.map((r) => make("li", null, make("p", null, r.text), make("p", { class: "label" }, make("a", { href: `?read=${r.verse}` }, r.verse.replace(/\.(\d+)\.(\d+)$/, " $1:$2")), `, ${r.time}`)))) : make("p", null, "You have none yet. There is a place for them under every verse you read."))] };
}

export const show = (asked) => (asked.notes ? kept() : one(asked));
