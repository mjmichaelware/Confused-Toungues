// Where you left off and how you like the page. The book keeps it where it runs; on the public site the browser does.

import { mine, tell } from "./mine.js";

const SHELF = "page", START = { place: "", size: "2", light: "dark", name: "", asked: "", help: { letters: true, glosses: true, vowels: true }, today: null };
let asked = null, held = null, home = true; // home: the book itself answers, so it holds the truth

function local() {
  try { return JSON.parse(localStorage.getItem(SHELF)) ?? {}; } catch { return {}; }
}

function hold(found) {
  held = { ...START, ...held, ...found };
  try { localStorage.setItem(SHELF, JSON.stringify(held)); } catch { /* a browser that keeps nothing still reads */ }
  return held;
}

/** What is known at once, with no wait. */
export const now = () => held ?? { ...START, ...local() };

/** What is kept, asked for once. */
export function kept() {
  asked ??= mine("kept").then(hold, () => { home = false; return hold(local()); });
  return asked;
}

/** Keep one thing: the place, the size, the light or the name. */
export async function keep(name, value) {
  hold({ [name]: value });
  await kept();
  if (home) hold(await tell("page", { name, value }));
  return hold({ [name]: value });
}

/** Turn one kind of help on or off. */
export async function turn(name, on) {
  const help = { ...now().help, [name]: on };
  hold({ help });
  await kept();
  if (home) await tell("switch", { name, on });
  return hold({ help });
}
