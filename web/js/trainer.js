// One question on the screen, answered with one thumb. You say what you see first; the book speaks second.

import { record } from "./data.js";
import { line } from "./line.js";
import { make } from "./make.js";
import { mine, shown, tell } from "./mine.js";
import { curly, hebrew, mixed } from "./rtl.js";

const FONTS = ["Ruhl", "Noto Hebrew", "Heebo"];
const LETTER = /[\u05D0-\u05EA][\u0591-\u05C7]*/g;
const MARK = {
  "דר": "Dalet has a corner that sticks out at the right. Resh is round there.", "הח": "He has a gap at the top of its left leg. Chet is closed.",
  "בכ": "Bet has a base that runs past its back. Kaf is round.", "גנ": "Gimel stands on two feet. Nun has one flat foot.",
  "וז": "Zayin has a head on both sides of its stem. Vav has one only at the left.", "וי": "Vav comes down to the line. Yod hangs in the air.",
  "סם": "Samekh is round at the bottom. Final mem has corners.", "שת": "Shin has three arms up. Tav is a doorway with a foot at the left.",
  "עצ": "Ayin has two arms and a tail to the left. Tsadi has a flat base.", "טמ": "Tet is open at the top. Mem is open at the bottom left.",
};

const button = (text, act, kind = "") => make("button", { type: "button", class: kind, onclick: act }, text);
const verseLine = (verse, at) => line("H", verse.words, { lit: (_, i) => i + 1 === at, link: false, sounds: false, glosses: false, look: "plainly" });

/** Runs cards one after another in the same place. draw(item, place, next) fills the place and calls next when it is over. */
function run(items, draw, ending) {
  const place = make("section", { class: "turn-card", "aria-live": "polite" }), left = make("p", { class: "label" });
  let at = 0;
  const next = () => {
    if (at >= items.length) { left.remove(); place.replaceChildren(...[ending()].flat().filter(Boolean)); return; }
    left.textContent = `${at + 1} of ${items.length}`;
    draw(items[at++], place, next);
    place.querySelector("h1, h2")?.focus();
    scrollTo(0, 0);
  };
  next();
  return [left, place];
}

const begun = (text) => text[0].toUpperCase() + text.slice(1);
const home = (text) => [make("h1", null, text), make("p", null, make("a", { href: "?learn=today" }, "Back to today"))];

function fail(place, err) {
  place.append(make("p", { class: "problem" }, err.message));
}

const SILENT = { read: (key) => mine("mark", { key }), send: (sent) => tell("pair", sent), heard: null };

/** Two forms, your words, then the mark. heard, where there is a voice, fills in your words. */
function pair(item, help, { read, send, heard } = SILENT) {
  return (turn, place, next) => {
    const words = make("textarea", { rows: 2, "aria-label": "Your words", placeholder: "Your words" });
    const reveal = async () => {
      let body;
      try { body = await read(turn.key); } catch (err) { fail(place, err); return; }
      const choose = async (clear) => {
        try { const got = await send({ key: turn.key, words: words.value, clear, way: turn.way }); item.back.push(got.back); next(); } catch (err) { fail(place, err); }
      };
      place.replaceChildren(...[make("h1", { tabindex: "-1" }, mixed(`${begun(body.mark)}.`)),
        words.value.trim() ? make("p", null, make("span", { class: "label" }, "You said: "), words.value.trim()) : null,
        body.before ? make("p", null, make("span", { class: "label" }, `On ${shown(body.before[1])} you said: `), body.before[0]) : null,
        make("div", { class: "poles" }, body.poles.map((p) => make("div", { class: "pole" }, make("a", { href: p.word ? `?word=H${p.word}` : null }, hebrew(p.form)), make("span", { class: "sound" }, p.sound), make("span", null, curly(p.shows))))),
        ...body.poles.map((p) => make("div", { class: "passage" }, make("p", null, make("a", { href: `?verse=${p.verse.verse}` }, p.verse.title)), verseLine(p.verse, p.at))),
        make("p", { class: "label" }, "Explained in ", make("a", { href: `?lesson=${body.lesson[0]}` }, curly(body.lesson[1])), "."),
        make("div", { class: "choices" }, button("Clear", () => choose(true)), button("Show me again", () => choose(false)))].filter(Boolean));
      place.querySelector("h1").focus();
    };
    place.replaceChildren(make("div", { class: "poles big" }, turn.forms.map(([text, sound]) => make("div", { class: "pole" }, hebrew(text), help.letters ? make("span", { class: "sound" }, sound) : null))),
      make("h1", { tabindex: "-1" }, turn.question), words, make("div", { class: "choices" }, heard ? button("Say it", () => heard(words).catch((err) => fail(place, err))) : null, button("Show the mark", reveal)));
  };
}

async function pairs({ lesson }) {
  const [{ turns, lessons }, { help }] = await Promise.all([mine("pairs", lesson ? { lesson } : {}), mine("switches")]), item = { back: [] };
  if (!turns.length) {
    const none = lessons === 0 ? "Pairs begin when your first lesson is done." : "Nothing is waiting today.";
    return [make("section", null, make("h1", null, none), make("p", null, make("a", { href: lessons === 0 ? "?lesson=1" : "?lesson=all" }, lessons === 0 ? "Start with lesson 1" : "All lessons")))];
  }
  return run(turns, pair(item, help), () => [...home("That is all for now"), make("p", null, `The first of them comes back on ${shown([...item.back].sort()[0])}.`)]);
}

/** A word with one letter lit, and its marks kept beside their letters. */
function litWord(word, at, font) {
  return make("bdi", { lang: "he", dir: "rtl", style: { "font-family": `"${font}"` } }, (word.match(LETTER) ?? []).map((x, i) => (i === at ? make("span", { class: "lit" }, x) : x)));
}

async function letters({ pair: both }) {
  const rows = await record(`letters/${both}`), day = new Date().getDate();
  const draw = (row, place, next) => {
    const i = rows.indexOf(row), which = (i * 5 + day + row.words[0].letters.length) % 3 % 2, font = FONTS[i % 3];
    const settle = (chosen) => place.replaceChildren(make("h1", { tabindex: "-1" }, chosen === which ? "That is the one" : mixed(`This one was ${row.choice[which]}`)),
      make("div", { class: "poles" }, row.words.map((w) => make("div", { class: "pole" }, litWord(w.word, row.at, font), make("span", { class: "sound" }, w.sound), make("span", null, w.gloss)))),
      make("p", null, MARK[both]), make("div", { class: "choices" }, button("Go on", next)));
    place.replaceChildren(make("div", { class: "poles big one-word" }, make("div", { class: "pole" }, make("bdi", { lang: "he", dir: "rtl", style: { "font-family": `"${font}"` } }, row.words[which].letters))),
      make("h1", { tabindex: "-1" }, "Which word is this?"), make("div", { class: "choices" }, row.words.map((w, n) => button([make("i", null, w.sound), `, ${w.gloss}`], () => settle(n)))));
  };
  return run(rows, draw, () => [...home("That is all of them"), make("p", null, MARK[both])]);
}

/** You answer aloud first. Where people differ, you also say the side you do not hold. */
function claim(item, place, next) {
  const end = async (clear) => { try { await tell("claim", { number: item.number, clear }); next(); } catch (err) { fail(place, err); } };
  const sides = async () => {
    const { readings } = await mine("sides", { number: item.number });
    const spot = make("div", { class: "passage" }, make("h2", null, "Which of these is yours?"), readings.map((r, i) => button(mixed(r), () =>
      spot.replaceChildren(make("h2", null, "Now say the other one"), make("p", null, mixed(readings[1 - i])), make("p", { class: "label" }, "Put it in your own words, so that someone who holds it would say yes, that is what I mean.")), "side-button")));
    return spot;
  };
  const reveal = async () => {
    place.replaceChildren(make("h1", { tabindex: "-1" }, "Set your answer beside the page"), make("p", null, make("a", { href: `?claim=${item.number}`, target: "_blank" }, mixed(item.claim))),
      make("ul", { class: "claims" }, item.then.map((x) => make("li", null, x))), item.two ? await sides() : "",
      make("div", { class: "choices" }, button("Clear", () => end(true)), button("Show me again", () => end(false))));
    place.querySelector("h1").focus();
  };
  place.replaceChildren(make("p", { class: "label" }, "Someone says to you"), make("h1", { tabindex: "-1" }, mixed(begun(item.heard))), make("p", null, "Answer out loud, as you would to a friend. Then look."), make("div", { class: "choices" }, button("I have answered", reveal)));
}

/** Asked aloud, one question at a time. The next one is not fetched before this one is closed. */
async function aloud() {
  const [{ say, listen }, { help, listening, about }] = await Promise.all([import("./voice.js"), mine("switches")]), place = make("section", { class: "turn-card", "aria-live": "polite" }), item = { back: [] };
  const heard = async (words) => {
    if (!listening) throw new Error(`${about} The switch is under Settings.`);
    words.value = (await listen("en-US")) ?? (await tell("listen")).heard;
  };
  const read = async (key) => { const body = await mine("its-mark", { key }); say(body.say, "en-US"); return body; };
  const next = async () => {
    const got = await mine("question");
    if (!got.turn) { place.replaceChildren(...home(got.say)); return; }
    pair(item, help, { read, send: (sent) => tell("its-answer", sent), heard })(got.turn, place, next);
    place.querySelector(".choices").append(button("Again", () => say(got.say, "en-US")));
    say(got.say, "en-US");
  };
  await next();
  return [place];
}

const KINDS = {
  pairs, letters, voice: aloud,
  draw: async ({ letters: which }) => (await import("./stroke.js")).pads(which, run, home),
  claims: async () => run((await mine("claims")).claims, claim, () => home("That is all for now")),
};

export async function show(asked) {
  if (!KINDS[asked.train]) throw new Error("There is no such exercise.");
  return { title: "Practice", look: "trainer", body: await KINDS[asked.train](asked) };
}
