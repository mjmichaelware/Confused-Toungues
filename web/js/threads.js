// Lines drawn between words that stand on the page, behind the text. The bridge and the visions both use them.

import { make } from "./make.js";

/** A picture as large as its host, which lies behind the words. pairs: [{from, to, look}], elements of the page. */
export function threads(host) {
  const picture = make("svg", { class: "threads", "aria-hidden": "true" });
  host.prepend(picture);
  return (pairs, across = false) => {
    const box = host.getBoundingClientRect(), bend = across ? 0.45 : 0.5;
    picture.setAttribute("width", box.width);
    picture.setAttribute("height", box.height);
    picture.replaceChildren(...pairs.map(({ from, to, look = "" }) => {
      const a = from.getBoundingClientRect(), b = to.getBoundingClientRect();
      const [x1, y1, x2, y2] = across ? [a.right - box.left + 2, (a.top + a.bottom) / 2 - box.top, b.left - box.left - 2, (b.top + b.bottom) / 2 - box.top] : [(a.left + a.right) / 2 - box.left, a.bottom - box.top + 2, (b.left + b.right) / 2 - box.left, b.top - box.top - 2];
      const [dx, dy] = across ? [(x2 - x1) * bend, 0] : [0, (y2 - y1) * bend];
      return make("path", { class: look, d: `M${x1} ${y1}C${x1 + dx} ${y1 + dy} ${x2 - dx} ${y2 - dy} ${x2} ${y2}` });
    }));
  };
}
