// Two words letter by letter, and one letter that moves under the finger.

import { make } from "../make.js";
import { hebrew } from "../rtl.js";
import { hebrewVoice, say } from "../voice.js";

/** Two words, letter over letter, with the letters that changed lit. Their sounds are written, so it works with the sound off. */
export const letters = ({ pairs }) => make("div", { class: "letter-pairs" }, pairs.map((pair) => {
  const aloud = make("button", { type: "button", class: "quiet", hidden: true }, "Hear both");
  hebrewVoice().then((voice) => { if (!voice) return; aloud.hidden = false; aloud.addEventListener("click", () => say(pair.map((w) => w.text).join(", "), voice.lang, voice)); });
  return make("div", { class: "letter-pair" }, pair.map((word) => make("a", { class: "spelled", href: `?word=${word.word}`, "aria-label": `${word.sound}, ${word.gloss}` },
    make("span", { class: "row-of-letters", lang: "he", dir: "rtl", style: { "--many": word.letters.length } }, word.letters.map(([letter, kept]) => make("span", { class: kept ? null : "changed" }, letter))), make("i", { class: "sound" }, word.sound), make("span", { class: "means" }, word.gloss))), aloud);
}));

const slider = (name, from, moved) => make("label", { class: "sliding" }, make("span", { class: "label" }, name), make("input", { type: "range", min: 0, max: 100, step: 1, value: from, oninput: (event) => moved(Number(event.target.value)) }));

/** The yod and the vav are one stroke, short and long. */
function stroke({ letters: all, at, say: said }) {
  const last = make("path", { class: "moving" }), meaning = make("p", { class: "head", role: "status" }), drawn = make("svg", { viewBox: "0 0 40 100", class: "one-letter", "aria-hidden": "true" }, last);
  const set = (n) => {
    const foot = 42 + n * 0.5; // from a yod that stops high to a vav that stands on the line
    last.setAttribute("d", `M6 18C14 24 22 24 32 20C35 27 34 32 30 ${foot - 8}L25 ${foot}C25 ${foot - 10} 26 36 24 33C16 34 9 30 6 18Z`);
    meaning.textContent = n < 35 ? `The stroke is short: ${said[0]}.` : n > 65 ? `The stroke is long: ${said[1]}.` : "Is it short or long? A tired hand or a worn skin leaves it here.";
  };
  set(0);
  return make("div", { class: "by-hand" }, make("p", { class: "big-word", lang: "he", dir: "rtl" }, all.slice(0, at).join(""), drawn), slider("The length of the last stroke", 0, set), meaning);
}

/** The letter that hangs above the line can be set down, or taken away. */
function lift({ letters: all, at, say: said, other }) {
  const moving = make("span", { class: "moving" }, all[at]), meaning = make("p", { class: "head", role: "status" });
  const set = (n) => {
    moving.style.setProperty("--up", `${n * 0.011}em`);
    moving.style.opacity = n > 60 ? String(Math.max(0, 1 - (n - 60) / 35)) : "1";
    moving.style.maxWidth = n > 90 ? "0" : "";
    meaning.replaceChildren(...(n < 20 ? ["On the line: ", hebrew(all.join("")), `, ${said[0]}.`] : n > 90 ? ["Gone: ", hebrew(other), `, ${said[1]}.`] : ["Hung above the line, as the scribes wrote it."]));
  };
  set(50);
  return make("div", { class: "by-hand" }, make("p", { class: "big-word", lang: "he", dir: "rtl" }, all.slice(0, at).join(""), moving, all.slice(at + 1).join("")), slider("How high the letter hangs", 50, set), meaning);
}

export const hand = (block) => (block.do === "stroke" ? stroke : lift)(block);
