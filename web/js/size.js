// Four sizes, dark or paper, and how much help stands under the words. One small panel, folded away from the text.

import { keep, now, turn } from "./keep.js";
import { make } from "./make.js";
import { choose } from "./the_name.js";

const GROUND = { dark: "#12100e", paper: "#f8f2e6" };
const HELP = [["letters", "Sounds"], ["glosses", "Meanings"], ["vowels", "Vowel marks"]];

/** Dress the whole page in the size and the light that were chosen. */
export function dress({ size, light } = now()) {
  Object.assign(document.documentElement.dataset, { size, light });
  document.querySelector("meta[name=theme-color]").content = GROUND[light];
}

const one = (name, legend, options, act) => make("fieldset", { class: "pick" }, make("legend", { class: "shown" }, legend), options.map(([value, shown]) => make("label", null,
  make("input", { type: "radio", name, value, checked: now()[name] === value, onchange: () => act(value) }), make("span", null, shown))));

/** Help, size, light and the Name. redraw is called when the text itself has to be set again. */
export function looks(redraw = () => null, hebrew = true) {
  const set = (name) => async (value) => { const saved = keep(name, value); dress(); redraw(); await saved; };
  return [make("fieldset", { class: "pick" }, make("legend", { class: "shown" }, "Under the words"), HELP.filter(([key]) => hebrew || key !== "vowels").map(([key, shown]) => make("label", null,
      make("input", { type: "checkbox", checked: now().help[key], onchange: async (event) => { const saved = turn(key, event.target.checked); redraw(); await saved; } }), make("span", null, shown)))),
    one("size", "Size", [["1", "Small"], ["2", "Middle"], ["3", "Large"], ["4", "Largest"]], set("size")),
    one("light", "Light", [["dark", "Dark"], ["paper", "Paper"]], set("light")),
    hebrew ? choose(redraw) : null];
}

/** The same, folded away beside a chapter. */
export const panel = (redraw, hebrew = true) => make("details", { class: "panel" }, make("summary", null, "Size, light and help"), ...looks(redraw, hebrew).filter(Boolean),
  make("p", null, make("button", { type: "button", onclick: () => print() }, "Print this chapter")));
