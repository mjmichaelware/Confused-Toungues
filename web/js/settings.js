// One page of choices. Each is kept the moment it is made.

import { box, listening, restDay } from "./choice.js";
import { AWAY } from "./data.js";
import { make } from "./make.js";
import { give, mine, shown, tell } from "./mine.js";
import { dress, looks } from "./size.js";

const part = (name, ...inside) => make("section", null, make("h2", null, name), ...inside);
const button = (text, act) => make("button", { type: "button", onclick: act }, text);
const note = () => make("p", { class: "label", role: "status" });
const change = (name, value, more = {}) => tell("choice", { name, value, ...more });

/** An act whose fault is told beside it. */
const safe = (at, act) => async (...given) => { at.textContent = ""; try { await act(...given); } catch (err) { at.textContent = err.message; } };

function limits(held) {
  const said = note(), fields = {};
  const one = (name, text, kind = {}) => make("label", { class: "field" }, text, fields[name] = make("input", { value: held[name], autocomplete: "off", inputmode: "numeric", onchange: safe(said, keep), ...kind }));
  async function keep() {
    await change("limits", Object.fromEntries(Object.entries(fields).map(([name, el]) => [name, el.value.trim()])));
    said.textContent = "Kept.";
  }
  return [make("div", { class: "fields" }, one("minutes", "Minutes a day"), one("steps", "Steps in one run"), one("battery", "Lowest battery, in percent"), one("hours", "Hours, from and until", { inputmode: "text" })), said];
}

/** One maker of models: its key, which of its models, and your yes to sending. */
function maker(m, draw) {
  const said = note(), key = make("input", { type: "password", autocomplete: "off", "aria-label": `Key for ${m.title}`, placeholder: m.key ? "A key is kept. Type a new one to change it." : "Key" }), list = make("div", { class: "row" });
  const put = (name, value) => safe(said, async () => draw(await change(name, value(), { maker: m.maker })));
  const pick = safe(said, async () => {
    said.textContent = "Asking.";
    const { names } = await tell("names", { maker: m.maker });
    said.textContent = "";
    list.replaceChildren(make("select", { "aria-label": "Model", onchange: (e) => put("model name", () => e.target.value)() }, ["", ...names].map((n) => make("option", { value: n, selected: n === m.name }, n || "Choose one"))));
  });
  return make("div", { class: "passage" }, make("p", null, m.says),
    m.needs_key ? make("p", { class: "row" }, key, button("Keep the key", put("key", () => key.value)), m.key ? button("Forget the key", put("key", () => "")) : null) : make("p", { class: "row" }, make("label", { class: "field" }, "Address on this phone", make("input", { value: m.address, onchange: (e) => put("model address", () => e.target.value)() }))),
    !m.needs_key || m.key ? make("p", { class: "row" }, m.name ? `It asks ${m.name}.` : "No model of it is chosen yet.", button("Show its models", pick)) : null, list,
    m.agreed ? make("p", { class: "row" }, "You said yes to sending questions to it.", button("Take that back", put("yes send", () => false))) : null, said);
}

function models(held, draw) {
  const chosen = held.makers.find((m) => m.maker === held.model), said = note();
  const one = (value, text) => make("label", null, make("input", { type: "radio", name: "model", checked: held.model === value, onchange: safe(said, async () => draw(await change("model", value))) }), make("span", null, text));
  return part("A model", make("p", null, "The book answers without one. A model can only put the book's facts into a few sentences, and each sentence is checked before you see it."),
    make("fieldset", { class: "pick tall" }, make("legend", null, "Which model"), one("none", "None"), held.makers.map((m) => one(m.maker, m.title))), chosen ? maker(chosen, draw) : null, said);
}

function copies(held, draw) {
  const said = note(), file = make("input", { type: "file", hidden: true, "aria-label": "A copy to take back", onchange: safe(said, async () => {
    said.textContent = "Opening it.";
    const { line } = await give("restore", file.files[0], "application/octet-stream");
    draw(await mine("choices"));
    document.getElementById("copies").append(make("p", { role: "status" }, line));
  }) });
  return make("section", { id: "copies" }, make("h2", null, "A copy of your part"), make("p", null, "Your notes, your lessons, what you asked and what you chose. It holds no key. Keep it where you will find it when the phone is lost."),
    make("p", { class: "row" }, make("a", { class: "start", href: "mine/copy", download: `hebrew-${new Date().toLocaleDateString("sv")}.db` }, "Save a copy"), button("Take a copy back", () => file.click())), file, said,
    make("p", { class: "label" }, held.copies.length ? `The agent keeps one for each of the last ${held.copies.length === 1 ? "nights" : `${held.copies.length} nights`} on this phone. The newest is from ${shown(held.copies[0])}.` : "The agent makes one each night. There is none yet."));
}

export async function show() {
  const place = make("div", { class: "side" }), other = make("div", { class: "side" }), said = note();
  const draw = (held) => {
    place.replaceChildren(part("The page", ...looks(() => dress()).filter(Boolean), make("p", null, make("a", { href: "?map=time" }, "See how smooth the map is on this phone"))), part("Sound", ...listening(held.listening, held.listening_says)), copies(held, draw));
    other.replaceChildren(models(held, draw), part("The agent", make("p", null, "It makes the next day ready, copies your part each night and checks the numbers. ", make("a", { href: "?log=all" }, "See what it did")), restDay(held.rest), ...limits(held.limits),
      box("One quiet line on the phone each day", held.notice, safe(said, (on) => change("notice", on))),
      held.daily === null ? make("p", { class: "label" }, "This phone has no timer the book can use, so the agent works only while Termux is open.") : box("Wake once a day, even when Termux is closed", held.daily, safe(said, (on) => change("daily", on))), said));
  };
  if (AWAY) return { title: "Settings", look: "narrow", body: [make("h1", null, "Settings"), part("The page", ...looks(() => dress()).filter(Boolean)), make("p", { class: "label" }, "Kept in this browser. Lessons, notes and the agent live in the book on your own phone.")] };
  draw(await mine("choices"));
  return { title: "Settings", look: "two", body: [make("section", { class: "wide" }, make("h1", null, "Settings"), make("p", { class: "label" }, "Each choice is kept the moment you make it, on this phone.")), place, other] };
}
