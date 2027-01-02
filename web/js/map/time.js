// How smooth the map is on this phone, measured by moving it. ?map=time, from the settings. Nothing of it is kept or sent.

import { make } from "../make.js";
import { map } from "./page.js";

const LONGEST = 60, ENOUGH = 50; // seconds to move, because a phone that runs warm slows down; and drawings a second that look smooth

/** Turns, leans, zooms and slides by what the clock says, and returns the thousandths of a second between one drawing and the next. */
function dance(picture, seconds, told) {
  return new Promise((done) => {
    const waits = [];
    let first = 0, last = 0;
    requestAnimationFrame(function next(now) {
      first ||= now;
      if (last) waits.push(now - last);
      last = now;
      const t = (now - first) / 1000;
      if (t >= seconds || !picture.host.isConnected) { done(waits); return; }
      told(Math.ceil(seconds - t));
      picture.eye?.drag(3 * Math.cos(t * 0.7), 2 * Math.sin(t * 0.9));
      picture.view.zoom(1 + 0.012 * Math.sin(t * 0.5));
      picture.view.slide(5 * Math.sin(t * 0.8), 5 * Math.cos(t * 0.6));
      requestAnimationFrame(next);
    });
  });
}

/** Drawings a second over the whole time, and in the worst second of it. */
function count(waits) {
  const each = [0];
  let at = 0;
  for (const wait of waits) { at += wait; each[Math.floor(at / 1000)] = (each[Math.floor(at / 1000)] ?? 0) + 1; }
  const whole = Array.from(each.slice(0, Math.floor(at / 1000)), (n) => n ?? 0);
  return { times: Math.round((1000 * waits.length) / at), worst: Math.min(...whole) };
}

export async function show({ for: asked = "" }) {
  const seconds = Math.min(LONGEST, Math.max(3, Number(asked) || LONGEST)), said = make("p", { role: "status" }), body = await map();
  const go = make("button", { type: "button", onclick: async () => {
    const { picture } = body.querySelector(".stage"), name = picture.land ? "land" : "flat map";
    go.disabled = true;
    said.textContent = "";
    await picture.ready;
    picture.host.scrollIntoView({ block: "center" });
    const { times, worst } = count(await dance(picture, seconds, (left) => { go.textContent = `${left} seconds to go`; }));
    go.textContent = "Move it again";
    go.disabled = false;
    said.textContent = `The ${name} was drawn ${times} times a second. In its slowest second, ${worst}. ${times >= ENOUGH ? "That is smooth." : picture.land ? "That is not smooth. The flat map is lighter." : "That is not smooth."}`;
    picture.back();
  } }, "Move the map for a minute");
  return { title: "How smooth is the map", look: "mapped", body: [make("section", null, make("h1", null, "How smooth is the map on this phone?"),
    make("p", null, "The map moves by itself for a minute while the drawings are counted. Fifty a second or more looks smooth. Choose the flat map or the land below it first."), go, said), body] };
}
