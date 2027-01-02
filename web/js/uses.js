// Every place a word is used, each line with the word lit. In Bible order, by form, or by who does it.

import { record } from "./data.js";
import { make, number, times } from "./make.js";
import { written } from "./line.js";
import { mixed, script } from "./rtl.js";

const PAGE = 100, AROUND = 6; // rows at a time, and words shown on each side of a use in a long verse
const ORDERS = { book: "By book", form: "By form", doer: "By who does it" };

function use(row, words, code) {
  const from = Math.max(0, row.at - 1 - AROUND), to = Math.min(words.length, row.at + AROUND), language = code[0];
  return make("li", null, make("a", { href: `?verse=${row.verse}&word=${code}` }, row.title), " ", make("span", { class: "means" }, words[row.at - 1][2]),
    make("p", { class: `plain-line${language === "G" ? " ltr" : ""}` }, from ? "… " : "", words.slice(from, to).flatMap(([text, after], i) => [make("span", { class: from + i + 1 === row.at ? "lit" : null }, script(language, written(text, after))), written("", after) ? null : " "]), to < words.length ? "…" : ""));
}

export async function show({ uses: code, by = "book", rows = PAGE }) {
  const pages = [await record(`uses/${code}.${by}.0`)], body = pages[0], wanted = Math.min(Number(rows) || PAGE, body.count);
  for (let at = PAGE; at < wanted; at += PAGE) pages.push(await record(`uses/${code}.${by}.${at}`));
  const list = make("div", { class: "uses-list" }), sizes = new Map(body.groups), told = make("p", { class: "label", role: "status" });
  let last = null, held = null, shown = 0;
  const add = (page) => {
    for (const row of page.rows) {
      if (row.group !== last) {
        held = make("ul", { class: "uses" });
        list.append(make("h2", null, mixed(row.group), " ", make("span", { class: "count label" }, number(sizes.get(row.group)))), held);
        last = row.group;
      }
      held.append(use(row, page.lines[row.verse], code));
    }
    shown += page.rows.length;
    told.textContent = shown < body.count ? `${number(shown)} of ${number(body.count)} shown.` : "";
    more.hidden = shown >= body.count;
  };
  const more = make("button", { type: "button", onclick: async () => {
    more.disabled = true;
    add(await record(`uses/${code}.${by}.${shown}`));
    more.disabled = false;
    history.replaceState(history.state, "", `?uses=${code}&by=${by}&rows=${shown}`); // so that coming back finds the same rows
  } }, `Show ${PAGE} more`);
  pages.forEach(add);
  const language = code[0];
  return { title: `Every use of ${body.sound}`, body: [
    make("section", null, make("h1", null, make("a", { href: `?word=${code}` }, script(language, body.form)), " ", make("i", { class: "sound" }, body.sound)), make("p", null, `${body.gloss}. Used ${times(body.count)}.`),
      make("nav", { class: "row", "aria-label": "Order" }, body.orders.map((o) => make("a", { href: `?uses=${code}&by=${o}`, "aria-current": o === by ? "true" : null }, ORDERS[o]))),
      by === "doer" && body.silent ? make("p", { class: "label" }, `In ${number(body.silent)} of them the source does not say who does it. Those come last, so look for yourself.`) : null),
    list, make("div", null, told, more)] };
}
