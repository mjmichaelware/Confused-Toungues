// A verse that opens like a folding rule: whole at first, then cut in two, and each part again, where the chant marks cut it.

import { stack } from "../line.js";
import { make } from "../make.js";

const deep = (node) => (Array.isArray(node) ? 1 + Math.max(deep(node[0]), deep(node[1])) : 0);
const leaves = (node) => (Array.isArray(node) ? [...leaves(node[0]), ...leaves(node[1])] : [node]);

export function fold({ verse, tree }) {
  const most = deep(tree), host = make("div", { class: "fold", dir: "rtl" }), told = make("p", { class: "label", role: "status" });
  let level = 0;
  const more = make("button", { type: "button", onclick: () => set(level + 1) }, "Cut"), back = make("button", { type: "button", class: "quiet", onclick: () => set(level - 1) }, "Fold back");
  /** A part that is still whole, or its two parts with a gap that narrows as the cuts get weaker. */
  const part = (node, at) => (Array.isArray(node) && at < level ? make("div", { class: `cut d${Math.min(at, 4)}` }, part(node[0], at + 1), part(node[1], at + 1))
    : make("div", { class: "whole" }, leaves(node).map((i) => stack(verse.language, verse.words[i - 1]))));
  const count = (node, at) => (Array.isArray(node) && at < level ? count(node[0], at + 1) + count(node[1], at + 1) : 1);
  function set(to) {
    level = Math.max(0, Math.min(most, to));
    host.replaceChildren(part(tree, 0));
    const parts = count(tree, 0);
    told.textContent = level ? `Cut ${level} of ${most}: ${parts} parts.` : "The verse in one piece.";
    more.disabled = level === most;
    back.disabled = !level;
  }
  set(0);
  host.addEventListener("click", (event) => { if (!event.target.closest("a")) set(level === most ? 0 : level + 1); });
  return make("div", { class: "fold-host" }, make("p", null, make("a", { href: `?verse=${verse.verse}` }, verse.title)), host, told, make("p", { class: "row" }, more, back));
}
