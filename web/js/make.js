// Build page elements without writing HTML by hand, so nothing typed by a person can ever become code.

const DRAWN = new Set(["svg", "g", "path", "text", "circle", "line", "rect", "title"]);

/** make("p", {class: "small"}, "Hello ", make("b", null, "you")) */
export function make(tag, settings, ...inside) {
  const drawn = DRAWN.has(tag) && settings?.drawn !== false;
  const el = drawn ? document.createElementNS("http://www.w3.org/2000/svg", tag) : document.createElement(tag);
  for (const [name, value] of Object.entries(settings ?? {})) {
    if (value === null || value === undefined || value === false || name === "drawn") continue;
    if (name.startsWith("on")) el.addEventListener(name.slice(2), value);
    else if (name === "style") for (const [key, to] of Object.entries(value)) el.style.setProperty(key, to);
    else el.setAttribute(name, value === true ? "" : value);
  }
  el.append(...inside.flat(Infinity).filter((x) => x !== null && x !== undefined && x !== false));
  return el;
}

/** A link inside a drawing. */
export function drawnLink(href, settings, ...inside) {
  const el = document.createElementNS("http://www.w3.org/2000/svg", "a");
  el.setAttribute("href", href);
  for (const [name, value] of Object.entries(settings)) el.setAttribute(name, value);
  el.append(...inside);
  return el;
}

/** King James words in [brackets] were added by the translators; the King James prints them in italic. */
export const added = (text) => text.split(/(\[[^\]]*\])/).map((bit) => (bit.startsWith("[") ? make("i", null, bit.slice(1, -1)) : bit));

export const number = (n) => n.toLocaleString("en-US");
export const times = (n) => (n === 1 ? "once" : n === 2 ? "twice" : `${number(n)} times`);
