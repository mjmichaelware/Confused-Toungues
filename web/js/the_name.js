// The four letters, said as you choose. Nobody knows for certain how they were said. src/read/the_name.py holds the same table for the voice.

import { keep, now } from "./keep.js";
import { make } from "./make.js";
import { hebrew } from "./rtl.js";

const LETTERS = "YHWH", AS_GOD = /\u05D5\u05B4/; // the vowels of Elohim, which the scribes gave the four letters beside the word Adonai
export const CHOICES = {
  lord: ["Adonai", "Elohim", "My Lord. What is read aloud in synagogues, and what LORD in English Bibles stands for."],
  name: ["HaShem", "HaShem", "The Name. What many Jews say outside of prayer."],
  sound: ["Yahweh", "Yahweh", "A guess at the old sound, from Greek spellings and from names that end in yah. It is not certain."],
};

/** A line of sounds with the four letters said as chosen. beside is the Hebrew it belongs to. */
export function said(text, beside = "") {
  const choice = CHOICES[now().name];
  return choice ? text.replaceAll(LETTERS, choice[AS_GOD.test(beside) ? 1 : 0]) : text;
}

function change(root) {
  for (const el of [root, ...(root.querySelectorAll?.(".sound, i") ?? [])]) {
    if (el.matches?.(".sound, i") && !el.children.length && el.textContent.includes(LETTERS)) el.textContent = said(el.textContent, el.parentElement?.querySelector("bdi[lang=he]")?.textContent);
  }
}

/** Watch the page, so that every view obeys the choice without knowing about it. */
export function watch(page) {
  new MutationObserver((found) => found.forEach((one) => one.addedNodes.forEach(change))).observe(page, { childList: true, subtree: true });
}

/** The three ways, in no order of merit. done is called after one is chosen. */
export function choose(done) {
  return make("fieldset", { class: "pick tall" }, make("legend", { class: "shown" }, "How do you want to say ", hebrew("יהוה"), "?"),
    Object.entries(CHOICES).map(([key, [word, , about]]) => make("label", null, make("input", { type: "radio", name: "the-name", value: key, checked: now().name === key, onchange: async () => { await keep("name", key); done(); } }),
      make("span", null, word, make("span", { class: "label small block" }, about)))));
}
