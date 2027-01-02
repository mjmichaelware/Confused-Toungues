// Flat first. The land is offered, never forced; the choice is remembered, and a phone that cannot keep up is told so and offered the flat map again.

import { make } from "../make.js";

const SHELF = "land", SLOW = 1000 / 50, ENOUGH = 40; // thousandths of a second for a frame, and how many frames to watch before saying anything

export const wanted = () => { try { return localStorage.getItem(SHELF) === "land"; } catch { return false; } };
const hold = (on) => { try { localStorage.setItem(SHELF, on ? "land" : "flat"); } catch { /* it holds for this visit */ } };

/** Watches the time between frames while something moves. slow is called once if the middle frame is too long. */
export function watch(slow) {
  const waits = [];
  let last = 0, told = false;
  return (now) => {
    if (last && now - last < 250) waits.push(now - last);
    last = now;
    if (!told && waits.length >= ENOUGH && waits.sort((a, b) => a - b)[waits.length >> 1] > SLOW * 1.05) { told = true; slow(Math.round(1000 / waits[waits.length >> 1])); }
    if (waits.length >= 3 * ENOUGH) waits.length = 0;
  };
}

/** Two buttons, flat and land. turn is called with the choice. */
export function choice(on, turn) {
  const one = (land, name) => make("label", null, make("input", { type: "radio", name: "shape", checked: on === land, onchange: () => { hold(land); turn(land); } }), make("span", null, name));
  return make("fieldset", { class: "pick" }, make("legend", { class: "shown" }, "Shape"), one(false, "Flat"), one(true, "Land"));
}

/** What to say on a phone that is too slow. */
export const offer = (frames, flat) => make("p", { class: "small", role: "status" }, `The land is drawn ${frames} times a second on this phone, which is slow. `, make("button", { type: "button", class: "quiet", onclick: () => { hold(false); flat(); } }, "Use the flat map"));
