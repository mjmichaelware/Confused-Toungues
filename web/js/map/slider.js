// From the words as they were written to Greek, to Latin, to English. Links that a translation loses go dark as you move it, and a ring stays where each one stood.

import { make } from "../make.js";
import { glide } from "../motion.js";

export const ORDER = ["original", "greek", "latin", "english"];
const SECOND = 1000; // thousandths of a second from one language to the next: slow enough to see what sinks

/** 1.25 -> [["greek", .75], ["latin", .25]] */
export function mix(at) {
  const k = Math.min(ORDER.length - 2, Math.floor(at)), part = at - k;
  return [[ORDER[k], 1 - part], [ORDER[k + 1], part]].filter(([, share]) => share > 0);
}

/** The slider with its four names. move is called with each place on the way, settle with the last one. */
export function slider(told, start, move, settle) {
  const bar = make("input", { type: "range", min: 0, max: ORDER.length - 1, step: 0.01, value: start, list: "tongues", "aria-label": "Language of the map" });
  const label = () => { bar.setAttribute("aria-valuetext", told.maps[mix(Number(bar.value)).reduce((a, b) => (b[1] > a[1] ? b : a))[0]].name); };
  const put = (at) => { bar.value = at; label(); move(at); };
  const go = (to) => { const from = Number(bar.value); glide(SECOND * Math.max(1, Math.abs(to - from)), (t) => { put(from + (to - from) * t); if (t === 1) settle(to); }); };
  bar.addEventListener("input", () => { label(); move(Number(bar.value)); });
  bar.addEventListener("change", () => go(Math.round(Number(bar.value)))); // let go between two and it runs to the nearer
  label();
  return { go, host: make("div", { class: "slider" }, bar, make("div", { class: "tongues" }, ORDER.map((name, i) => make("button", { type: "button", class: "quiet", onclick: () => go(i) }, told.maps[name].name)))) };
}
