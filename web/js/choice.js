// The switches that stand on more than one page, each written once.

import { make } from "./make.js";
import { tell } from "./mine.js";

const DAYS = ["Monday", "Tuesday", "Wednesday", "Thursday", "Friday", "Saturday", "Sunday"];

/** A switch that is a plain checkbox with its words beside it. */
export const box = (text, on, change) => make("label", { class: "check" }, make("input", { type: "checkbox", checked: on, onchange: (e) => change(e.target.checked, e.target) }), text);

/** One day in seven with nothing on it. */
export const restDay = (rest, done = () => null) => make("label", { class: "check" }, "Day of rest ",
  make("select", { onchange: (e) => tell("rest", { day: Number(e.target.value) }).then(done) }, DAYS.map((d, i) => make("option", { value: i, selected: i === rest }, d))));

/** Off until you turn it on, with what it means beside it. */
export const listening = (on, about) => [make("p", null, about), box("Let the phone listen", on, (now) => tell("switch", { name: "listening", on: now }))];
