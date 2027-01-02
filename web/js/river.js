// One word splits into many, and many run together into one. Left the Hebrew, in the middle the old Greek, right the English; every stream is as wide as its share of the uses.

import { record } from "./data.js";
import { drawnLink, make, number, times } from "./make.js";
import { script } from "./rtl.js";
import { behind } from "./table.js";

const TALL = 330, BAR = 9, LINE = 21, LETTERS = 15; // points: the height of all uses together, a bar, the least room for a name, and its letters
const HEADS = ["Hebrew", "Greek", "English"];
const LANGUAGE = ["H", "G", "E"];
const name = (row) => row.text ?? row.sound ?? (row.key === "others" ? `${row.joined} ${row.joined === 1 ? "other" : "others"}` : "no word");

/** Where each bar of a column stands: as tall as its share, and far enough from the next for its name. */
function stack(column) {
  const all = column.reduce((sum, row) => sum + row.n, 0);
  let at = 0;
  return column.map((row, i) => {
    const tall = Math.max(2, (row.n / all) * TALL), before = i ? Math.max(2, (column[i - 1].n / all) * TALL) : 0;
    if (i) at += before + Math.max(5, LINE - (before + tall) / 2);
    return { ...row, top: at, tall, share: row.n / all };
  });
}

/** The streams between two columns, one under another at both ends. Both ends are as wide as their share of their own column, which are the same uses. */
function streams(flows, left, right, x1, x2, side) {
  const used = [left.map(() => 0), right.map(() => 0)], into = [left, right].map((column, k) => column.map((_, i) => flows.reduce((sum, f) => sum + (f[k] === i ? f[2] : 0), 0)));
  return flows.map(([a, b, n]) => {
    const wide = [(n / into[0][a]) * left[a].tall, (n / into[1][b]) * right[b].tall], y1 = left[a].top + used[0][a], y2 = right[b].top + used[1][b], m = (x1 + x2) / 2;
    used[0][a] += wide[0];
    used[1][b] += wide[1];
    const gone = left[a].key === "none" || right[b].key === "none";
    return make("path", { class: `stream ${side}${gone ? " gone" : ""}`, d: `M${x1} ${y1}C${m} ${y1} ${m} ${y2} ${x2} ${y2}V${y2 + wide[1]}C${m} ${y2 + wide[1]} ${m} ${y1 + wide[0]} ${x1} ${y1 + wide[0]}Z`, "data-from": a, "data-to": b },
      make("title", null, `${name(left[a])} to ${name(right[b])}: ${times(n)}`));
  });
}

function bars(column, x, k, says) {
  return column.map((row, i) => {
    const y = row.top + row.tall / 2 + 5, right = k === 2 ? x + BAR + 5 : k ? x + BAR + 4 : x, words = row.form && k < 2 ? [make("text", { class: `name ${LANGUAGE[k]}`, x: right, y: k ? y : row.top - 24, lang: k ? "grc" : "he", direction: k ? null : "rtl", "text-anchor": k ? "start" : "end" }, row.form),
      make("text", { class: "name", x: k ? right : x, y: k ? y + LETTERS + 1 : row.top - 7 }, k && row.tall < 2 * LINE ? "" : name(row))] : make("text", { class: `name${row.text ? "" : " faint"}`, x: right, y }, name(row));
    return make("g", { class: "bar", onclick: () => says(k, i) }, make("rect", { class: `b${k}${row.key === "none" ? " gone" : ""}`, x, y: row.top, width: BAR, height: row.tall }), row.word ? drawnLink(`?word=${row.word}`, { "aria-label": `${name(row)}, ${times(row.n)}` }, ...words) : words);
  });
}

/** The river of one word, or of several whose streams run together. */
export function river(body, wide = 350) {
  const columns = body.columns.map(stack), x = [0, Math.round(wide * 0.36), Math.round(wide * 0.66)], top = 66, tall = Math.max(...columns.map((c) => c.at(-1).top + c.at(-1).tall)) + top + 14, note = make("p", { class: "label small", role: "status" }, "Touch a word to follow its streams.");
  let lit = "";
  const says = (k, i) => {
    const row = columns[k][i], same = lit === `${k}.${i}`;
    lit = same ? "" : `${k}.${i}`;
    picture.classList.toggle("some", !same);
    for (const path of picture.querySelectorAll(".stream")) {
      const side = Number(path.classList.contains("second"));
      path.classList.toggle("lit", !same && ((side === k && Number(path.dataset.from) === i) || (side + 1 === k && Number(path.dataset.to) === i)));
    }
    note.textContent = same ? "Touch a word to follow its streams." : `${name(row)}: ${number(row.n)} of ${number(columns[k].reduce((sum, r) => sum + r.n, 0))}`;
  };
  const picture = make("svg", { class: "river", viewBox: `0 0 ${wide} ${tall}`, role: "group", "aria-label": `From Hebrew through Greek into English: ${body.columns.map((c) => c.map((r) => `${name(r)} ${r.n}`).join(", ")).join("; ")}` },
    HEADS.map((head, k) => make("text", { class: "name faint", x: x[k], y: 12 }, head)),
    make("g", { transform: `translate(0 ${top})` }, streams(body.flows[0], columns[0], columns[1], x[0] + BAR, x[1], "first"), streams(body.flows[1], columns[1], columns[2], x[1] + BAR, x[2], "second"), columns.map((column, k) => bars(column, x[k], k, says))));
  const rows = () => body.flows.flatMap((flows, k) => flows.map(([a, b, n]) => [name(body.columns[k][a]), name(body.columns[k + 1][b]), number(n)]));
  return make("div", { class: "river-host" }, behind(make("div", null, picture, note), ["From", "To", "Uses"], rows, "Every stream, with its number of uses"));
}

export async function show({ river: asked }) {
  const code = asked.replaceAll(" ", "+"), body = await record(`river/${code}`), words = body.columns[asked[0] === "G" ? 1 : 0], greek = asked[0] === "G";
  return { title: `The river of ${words.map(name).join(", ")}`, look: "narrow", body: [make("section", null, make("h1", null, words.map((w, i) => [i ? ", " : "", script(greek ? "G" : "H", w.form), " ", make("i", null, w.sound)])),
    make("p", null, greek ? "On the left, the Hebrew words it stood for in the old Greek Bible. On the right, what English makes of it in the New Testament." : `${number(body.uses)} uses, followed from the Hebrew through the old Greek into a word for word English. Streams under three in a hundred are joined as others.`),
    river(body), make("p", { class: "row" }, words.map((w) => make("a", { href: `?word=${w.word}` }, `Every use of ${w.sound}`))))] };
}
