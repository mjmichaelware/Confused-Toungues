// Everything the agent did, by day: what it was going to do, and what came of it. Nothing in it can be changed.

import { make } from "./make.js";
import { mine, shown, tell } from "./mine.js";

const SAID = { "table:setting": "one line of its own notes", "table:met": "the days on which words come back", "table:turn": "what you said in the trainer", "table:asked": "your list of questions", "table:entry": "the drawer of answers that wait for you", "file:copies": "the nightly copies" };
const button = (text, act) => make("button", { type: "button", onclick: act }, text);
const at = (time) => new Date(time).toLocaleTimeString("en-US", { hour: "numeric", minute: "2-digit" });

const act = (a) => make("li", null, make("details", null, make("summary", null, make("span", { class: "count" }, at(a.time)), make("span", null, a.plan, " ", make("span", { class: "label" }, a.effect ? (a.effect.startsWith("Not done.") ? "It was not done." : "") : "Not finished yet."))),
  make("p", null, a.effect ?? "It goes on with this when it next runs."), make("p", { class: "label small" }, a.who === "you" ? "You asked for it. " : "It did this by itself. ", a.touched.length ? `It changed ${a.touched.map((t) => SAID[t] ?? t.split(":")[1]).join(" and ")}.` : "It changed nothing.")));

const day = ({ day: date, acts }, first) => make("details", { class: "day", open: first }, make("summary", null, make("h2", null, shown(date)), make("span", { class: "label" }, `${acts.length} ${acts.length === 1 ? "act" : "acts"}`)), make("ul", { class: "acts" }, acts.map(act)));

/** What holds it back, and the one button that lets it go on. */
function state(got, draw) {
  if (got.broken) return [make("p", null, got.broken), make("p", null, button("Keep the old log in a file and start a new one", async () => draw(await tell("looked"))))];
  if (got.held) return [make("p", null, got.held), make("p", null, button("I have looked. Let it go on", async () => draw(await tell("looked"))))];
  const stopped = got.waits.startsWith("You stopped it"), says = got.waits || (got.runs ? "It is waiting. Nothing is due." : "It is not running. Type hebrew start in Termux to start it.");
  return [make("p", null, says), !stopped && !got.runs ? null : make("p", null, stopped ? button("Let it go on", async () => draw(await tell("stop", { on: true }))) : button("Stop the agent", async () => draw(await tell("stop"))))];
}

const list = (name, lines) => make("section", null, make("h2", null, name), make("ul", { class: "claims" }, lines.map((x) => make("li", null, x))));
const begun = (text) => `${text[0].toUpperCase()}${text.slice(1)}.`;

export async function show() {
  const place = make("div", { class: "side" }), status = make("div", { class: "side" });
  const draw = (got) => {
    place.replaceChildren(...(got.days.length ? got.days.map((d, i) => day(d, i === 0)) : [make("p", null, "It has done nothing yet.")]),
      ...(got.days.length === 7 ? [button("Earlier", async (e) => { const more = await mine("done", { before: got.days.at(-1).day }); e.target.replaceWith(...more.days.map((d) => day(d, false))); })] : []));
    status.replaceChildren(make("section", { role: "status" }, make("h2", null, "Now"), ...state(got, draw).filter(Boolean)),
      list("What it may do by itself", Object.values(got.may).map(begun)), list("What needs your yes", Object.values(got.ask).map(begun)), list("What it never does", got.never),
      make("p", { class: "label" }, `At most ${got.limits.minutes} minutes a day, and nothing under ${got.limits.battery}% unless the phone is charging. `, make("a", { href: "?settings=all" }, "Change this")));
  };
  draw(await mine("done"));
  return { title: "What it did", look: "two", body: [make("section", { class: "wide" }, make("h1", null, "What it did"), make("p", null, "Every act of the agent, written down before it began and again when it ended.")), place, status] };
}
