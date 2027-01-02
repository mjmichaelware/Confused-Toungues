// Everything that stands around the map: the slider, how much to keep, flat or land, the line about what is hidden, and the card. The first page and the page of the map both use it.

import { record, title } from "../data.js";
import { choice, offer, wanted } from "../land/choice.js";
import { rings } from "../land/fall.js";
import { make, number } from "../make.js";
import { behind } from "../table.js";
import { square } from "./canvas.js";
import { card, facts, short } from "./card.js";
import { places as placesOf } from "./edges.js";
import { cut, line } from "./hidden.js";
import { mix, ORDER, slider } from "./slider.js";

const SHARES = [[484, "the library"], [4837, "the shelf"], [0, "the page"]]; // the names the book gives to one pair in a million, one in a hundred thousand, and all that is kept
const held = { at: 0, many: 0, view: null, chosen: null }; // the map as you left it, for when you come back
const ROWS = 50;

/** pair: "Ps.35.4-Ps.40.15" to open with, tongue: one of ORDER, address: whether the address of the page should follow the chosen pair. */
export async function map({ pair = "", tongue = "", address = false, hand = false } = {}) {
  const [told, books] = await Promise.all([record("maps"), record("books")]), places = placesOf(books, told.gaps);
  if (tongue) held.at = Math.max(0, ORDER.indexOf(tongue));
  const first = /^[\w.]+-[\w.]+$/.test(pair) ? pair.split("-").map((ref) => places.at(ref)).sort((a, b) => a - b) : null;
  const note = make("div", { class: "beside", "aria-live": "polite" }), under = make("div", { class: "about" }), slow = make("div"), share = make("div"), stage = make("div", { class: "stage" });
  let picture = null, last = null, drawn = null;
  const made = new Promise((done) => { drawn = done; });

  const cuts = () => Object.fromEntries(ORDER.map((name) => [name, cut(told.maps[name], held.many)]));
  const say = () => history.replaceState(history.state, "", held.chosen ? `?map=${places.ref(held.chosen.a)}-${places.ref(held.chosen.b)}${held.at ? `&in=${ORDER[Math.round(held.at)]}` : ""}` : "?map=all");
  const fall = () => { const blend = mix(held.at); return rings(told, blend.filter(([name]) => name !== ORDER[0]), picture.view.now(), picture.long()); };

  async function picked(chosen) {
    held.chosen = chosen;
    if (address) say();
    note.replaceChildren();
    if (!chosen) { under.replaceChildren(); return; }
    under.replaceChildren(make("p", { class: "wait" }, "Opening"));
    try {
      const f = await facts(chosen, places), body = await card(chosen, places, told, () => { picture.set({ chosen: null }); picked(null); });
      if (held.chosen !== chosen) return;
      note.replaceChildren(...short(f));
      under.replaceChildren(body);
      fit();
    } catch (err) { under.replaceChildren(make("p", { class: "problem" }, err.message)); }
  }

  /** The few words beside the light stand in the empty half, and only while there is room for them. */
  function fit() {
    const room = last ? last.free : 0;
    note.hidden = !note.childNodes.length || room < 120;
    note.style.setProperty("max-width", `${Math.floor(room)}px`);
  }
  function rested(seen) {
    last = seen;
    held.view = seen.view;
    share.replaceChildren(line(told, places, seen));
    const rings_ = fall();
    if (JSON.stringify(rings_) !== JSON.stringify(picture.state.rings)) picture.set({ rings: rings_ });
    fit();
  }

  function move(at) {
    held.at = at;
    picture.set({ mix: mix(at), rings: fall() });
  }

  async function shape(land) {
    const start = { view: held.view, chosen: held.chosen }, settings = { told, places, start, hand, onpick: picked, onrest: rested, onslow: (frames) => slow.replaceChildren(offer(frames, () => shape(false))) };
    picture?.end?.();
    slow.replaceChildren();
    picture = (land && (await import("../land/land.js")).land(settings)) || square(settings);
    picture.set({ mix: mix(held.at), cuts: cuts() });
    stage.replaceChildren(picture.host, note);
    stage.picture = picture; // for whoever wants to ask the picture itself, such as a test
    for (const radio of shapes.querySelectorAll("input")) radio.checked = (radio.parentElement.textContent === "Land") === Boolean(picture.land);
  }

  /** The strongest links in view, as rows. */
  async function rows() {
    await made;
    if (!last) { const name = ORDER[Math.round(held.at)], least = cuts()[name]; share.replaceChildren(line(told, places, { shown: told.maps[name].real[least], map: name, cut: least })); } // a picture that was never shown has not said it
    const found = await picture.list(ROWS);
    return Promise.all(found.map(async (p) => {
      const refs = [places.ref(p.a), places.ref(p.b)], names = await Promise.all(refs.map(title));
      return [make("a", { href: `?map=${refs.join("-")}${held.at ? `&in=${ORDER[Math.round(held.at)]}` : ""}` }, names[0]), names[1], number(p.bits), ["no", "yes", "perhaps"][p.listed]];
    }));
  }

  /** The map a pair stands on: this one, or the first one with a note that this one has lost it. */
  async function onMap([a, b]) {
    const [ref, chapter, verse] = [places.ref(b), ...places.ref(a).split(/\.(?=\d+$)/)], found = (await record(`pairs/${chapter}`)).maps, here = ORDER[Math.round(held.at)], has = (name) => found[name]?.[`${verse}-${ref}`]?.[0];
    if (has(here)) return { map: here, bits: Math.round(has(here)[2]) };
    return has(ORDER[0]) ? { map: ORDER[0], bits: Math.round(has(ORDER[0])[2]), lost: here } : { map: here };
  }

  const many = make("fieldset", { class: "pick" }, make("legend", { class: "shown" }, "Keep the strongest"), SHARES.map(([n]) => make("label", null,
    make("input", { type: "radio", name: "many", checked: held.many === n, onchange: () => { held.many = n; picture.set({ cuts: cuts() }); } }), make("span", null, n ? number(n) : "All"))));
  const tongues = slider(told, held.at, move, () => { if (address) say(); }), shapes = choice(wanted(), async (land) => { await shape(land); stage.scrollIntoView({ block: "nearest" }); }); // the choice stands below the picture, so bring the picture back
  const act = (name, text, go) => make("button", { type: "button", "aria-label": name, title: name, onclick: () => go(picture) }, text);
  const whole = behind(stage, ["One verse", "The other", "Bits", "On the public list"], rows, "The strongest links in view, at most fifty",
    [act("Closer", "+", (p) => p.closer()), act("Farther", "−", (p) => p.farther()), act("The whole map", "Whole", (p) => p.back())]);
  await shape(wanted());
  drawn();
  if (first) {
    const on = await onMap(first);
    const chosen = { a: first[0], b: first[1], bits: 0, ...on };
    picture.ready.then(() => picture.show(chosen));
    picture.set({ chosen });
    picked(chosen);
  }
  return make("div", { class: "all-pairs" }, make("div", { class: "map-side" }, whole, slow), make("div", { class: "map-side" }, tongues.host, share, under, make("div", { class: "row" }, many, shapes)));
}
