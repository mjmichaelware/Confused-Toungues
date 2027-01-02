// Every place a word is used, each line with the word lit. In Bible order, by form, or by who does it.

import { record } from "./data.js";
import { make, number, times } from "./make.js";
import { written } from "./line.js";
import { mixed, script } from "./rtl.js";

const PAGE = 100; // rows at a time
const ORDERS = { book: "By book", form: "By form", doer: "By who does it" };

export function use(row, code) {
  const language = code[0], [before, after_] = row.cut;
  return make("li", null, make("a", { href: `?verse=${row.verse}&word=${code}` }, row.title), " ", make("span", { class: "means" }, row.gloss),
    make("p", { class: `plain-line${language === "G" ? " ltr" : ""}` }, before ? "… " : "", row.words.flatMap(([text, after], i) => [make("span", { class: i === row.lit ? "lit" : null }, script(language, written(text, after))), written("", after) ? null : " "]), after_ ? "…" : ""));
}

export async function show({ uses: code, by = "book", rows = PAGE }) {
  const pages = [await record(`uses/${by}.0.${code}`)], body = pages[0], most = body.held ?? body.count, wanted = Math.min(Number(rows) || PAGE, most); // the public site holds the first two hundred
  for (let at = PAGE; at < wanted; at += PAGE) pages.push(await record(`uses/${by}.${at}.${code}`));
  const list = make("div", { class: "uses-list" }), sizes = new Map(body.groups), told = make("p", { class: "label", role: "status" });
  let last = null, held = null, shown = 0;
  const add = (page) => {
    for (const row of page.rows) {
      if (row.group !== last) {
        held = make("ul", { class: "uses" });
        list.append(make("h2", null, mixed(row.group), " ", make("span", { class: "count label" }, number(sizes.get(row.group)))), held);
        last = row.group;
      }
      held.append(use(row, code));
    }
    shown += page.rows.length;
    told.replaceChildren(shown < body.count ? `${number(shown)} of ${number(body.count)} shown.` : "", ...(shown >= most && most < body.count ? [" ", make("a", { href: `?word=${code}` }, "The page of the word names every place"), "."] : []));
    more.hidden = shown >= most;
  };
  const more = make("button", { type: "button", onclick: async () => {
    more.disabled = true;
    add(await record(`uses/${by}.${shown}.${code}`));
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
