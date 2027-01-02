// A verse to paste into a message: the Hebrew, how it sounds, the English and the place, each on its own line so that it lands the right way round anywhere.

import { written } from "./line.js";
import { make } from "./make.js";
import { bare } from "./rtl.js";
import { said } from "./the_name.js";

/** The four lines. Some phones and chats pile the vowel marks up wrongly, so the letters alone can be had instead. */
export function lines(body, version, lettersOnly = false) {
  const text = body.words.map(([word, after]) => written(lettersOnly ? bare(word) : word, after) + (after.startsWith("־") ? "" : " ")).join("").trim();
  const sounds = body.words.map(([word, after, sound]) => said(sound, word) + (after.startsWith("־") ? "-" : " ")).join("").trim();
  return [text, sounds, version?.text.replace(/[[\]]/g, ""), version ? `${body.name}, ${version.name.replace(/,.*/, "")}` : body.name].filter(Boolean).join("\n");
}

/** A button, and a choice beside it. shown tells which English is on the page now. */
export function offer(body, shown) {
  const told = make("p", { class: "label", role: "status" }), only = make("input", { type: "checkbox" });
  const copy = async () => {
    const text = lines(body, shown(), only.checked);
    try { await navigator.clipboard.writeText(text); told.textContent = "Copied. Paste it where you like."; }
    catch {
      const box = make("textarea", { rows: 5, readonly: true, "aria-label": "The verse to copy" }, text);
      told.replaceChildren("This browser does not let a page copy. Here is the text:", box);
      box.select();
    }
  };
  return [make("p", { class: "row" }, make("button", { type: "button", onclick: copy }, "Copy the verse"), body.plane === "greek" ? null : make("label", { class: "check" }, only, "Letters only, if the vowels break in your chat")), told];
}
