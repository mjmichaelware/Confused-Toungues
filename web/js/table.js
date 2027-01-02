// Every picture has words behind it. One button turns it into a plain table with the same facts, and the choice holds for every picture after it.

import { make } from "./make.js";

const SHELF = "tables";
const wanted = () => { try { return localStorage.getItem(SHELF) === "yes"; } catch { return false; } };

/** rows is asked for only when the table is opened: it gives [[cell, cell], ...], and a cell is text or something drawn. beside: buttons that stand in the same row. */
export function behind(picture, heads, rows, caption, beside = []) {
  const place = make("div", { class: "scroll", hidden: true }), turn = make("button", { type: "button", class: "quiet", "aria-pressed": "false" });
  async function show(open) {
    turn.textContent = open ? "Show the picture" : "Show it as a table";
    turn.setAttribute("aria-pressed", String(open));
    picture.hidden = open;
    place.hidden = !open;
    if (open) {
      place.replaceChildren(make("table", null, make("caption", null, caption), make("thead", null, make("tr", null, heads.map((head) => make("th", { scope: "col" }, head)))),
        make("tbody", null, (await rows()).map((row) => make("tr", null, row.map((cell) => make("td", null, cell)))))));
    }
  }
  turn.addEventListener("click", () => {
    const open = place.hidden;
    try { localStorage.setItem(SHELF, open ? "yes" : "no"); } catch { /* it holds for this picture */ }
    show(open);
  });
  show(wanted());
  return make("div", { class: "behind" }, picture, place, make("div", { class: "row" }, beside, turn));
}
