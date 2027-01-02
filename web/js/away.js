// Finding things where no server answers: on the public site. The steps are those of src/claim/find.py, src/lex/search.py and src/lex/refs.py; their word lists and patterns come as data, and a test holds the answers of both side by side.

import { books, record } from "./data.js";

const VERSIONS = 3, TOP = { claims: 3, words: 12, verses: 8 }, // English versions in the index, and how many answers of each kind
  VOWELS = /[\u05b0-\u05bc\u05c1\u05c2\u05c7]/;
const plain = (text) => text.toLowerCase().replace(/[^a-z]/g, ""), hebrew = (text) => text.replace(/[^\u05d0-\u05ea]/g, ""), greek = (text) => [...text.toLowerCase().normalize("NFD")].filter((c) => /\p{L}/u.test(c)).join("");
const own = (table, key) => (Object.hasOwn(table, key) ? table[key] : undefined);
const sum = (all, worth) => all.reduce((total, x) => total + worth(x), 0);

/** English as it is searched: lower case, no marks, thou and its friends turned into you. */
const fold = (text, { old }) => (text.toLowerCase().replaceAll("’", "'").replaceAll("'s", "").match(/[a-z0-9]+/g) ?? []).map((w) => own(old, w) ?? (w.length > 5 && w.endsWith("eth") ? w.slice(0, -3) : w));

function shape(word, same) {
  if (own(same, word)) return same[word];
  let out = word;
  for (const [end, keep] of [["ies", "y"], ["sses", "ss"], ["ing", ""], ["ed", ""], ["s", ""]]) {
    if (word.endsWith(end) && word.length - end.length >= (end === "s" ? 3 : 4) && !word.endsWith("ss")) { out = word.slice(0, -end.length) + keep; break; }
  }
  out = own(same, out) ?? out;
  return out.endsWith("e") && out.length > 4 ? out.slice(0, -1) : out;
}

/** The telling words of a line, each in one shape. */
function tokens(text, lists) {
  const { common, same } = lists.claim, said = fold(text.replaceAll("’", "'").replaceAll("'s ", " "), lists), telling = said.filter((w) => !common.includes(w)).map((w) => shape(w, same)).filter((s) => !common.includes(s));
  return telling.length ? telling : said.map((w) => shape(w, same));
}

// Places

function bookOf(name, { names, order }) {
  const words = name.toLowerCase().replaceAll(".", " ").split(/\s+/).filter(Boolean);
  if (!words.length) return null;
  if (words.length > 1) words[0] = own(order, words[0]) ?? words[0];
  const key = words.join(""), near = new Set(Object.entries(names).filter(([n]) => key.length >= 3 && n.startsWith(key) && !n.startsWith("the")).map(([, osis]) => osis));
  return own(names, key) ?? (near.size === 1 ? [...near][0] : null);
}

function parse(text, lists) {
  const found = text.toLowerCase().split(/\s+/).filter(Boolean).join(" ").replace(/^[ ,;()[\]"'“”.!?]+|[ ,;()[\]"'“”.!?]+$/g, "").match(new RegExp(lists.place))?.groups, book = found && bookOf(found.book, lists);
  if (!book) return null;
  let [chapter, verse, end, last] = ["chapter", "verse", "end", "chapter2"].map((k) => (found[k] ? Number(found[k]) : null));
  if (lists.one.includes(book) && chapter && verse === null && (chapter !== 1 || end)) [chapter, verse] = [1, chapter];
  if (end && verse === null) [last, end] = [end, null];
  return chapter === null && verse === null && end ? null : { book, chapter, verse, last, end };
}

/** Every place named inside a longer sentence. */
function inside(text, lists) {
  const out = [], look = new RegExp(lists.inside, "gi");
  for (let m = look.exec(text); m; m = look.exec(text)) {
    const first = m[0].split(/\s+/)[0]; let place = parse(m[0], lists);
    if (place && place.verse === null && lists.also.includes(first.toLowerCase().replace(/^\.+|\.+$/g, ""))) place = null;
    if (place) out.push(place); else look.lastIndex = m.index + first.length;
  }
  return out;
}

let all = null;
/** Every verse in order, as [its name here, its name in English Bibles]. */
async function everyVerse({ english }) {
  const [list, { gaps }] = await Promise.all([books(), record("maps")]);
  all ??= list.flatMap(([code, , , chapters]) => chapters.flatMap((n, c) => {
    const out = [], left = gaps[`${code}.${c + 1}`] ?? [];
    for (let verse = 1; out.length < n; verse += 1) if (!left.includes(verse)) { const ref = `${code}.${c + 1}.${verse}`; out.push([ref, english[ref] ?? ref]); }
    return out;
  }));
  return all;
}

async function covered(place, lists) {
  const chapter = place.chapter ?? 1, last = place.last ?? chapter, low = place.verse ?? 1, high = place.end ?? (last === chapter ? place.verse : null) ?? 999;
  return (await everyVerse(lists)).filter(([, at]) => { const [book, c, v] = at.split("."); return book === place.book && (c > chapter || (+c === chapter && v >= low)) && (c < last || (+c === last && v <= high)); }).map(([ref]) => ref);
}

async function shown(place) {
  const name = (await books()).find((b) => b[0] === place.book)[1], rest = [place.last, place.end].filter(Boolean).join(":");
  return `${name}${place.chapter ? ` ${place.chapter}${place.verse ? `:${place.verse}` : ""}` : ""}${rest ? `-${rest}` : ""}`;
}

// What people say

async function claims(text, lists) {
  const rows = await record("find/claims"), asked = new Set(tokens(text, lists)), held = new Map();
  for (const [, , sets] of rows) for (const w of new Set(sets.flat())) held.set(w, (held.get(w) ?? 0) + 1);
  const worth = (w) => Math.log2(1 + rows.length / held.get(w)), rare = Math.log2(1 + rows.length), full = sum([...asked], (w) => (held.has(w) ? worth(w) : rare)) || 1;
  const places = new Set((await Promise.all(inside(text, lists).filter((p) => p.verse !== null).map((p) => covered(p, lists)))).flat()), score = [];
  for (const [number, claim, sets, verses] of rows) {
    const at = verses.findIndex((v) => places.has(v)), named = at < 0 ? 0 : at ? 5 : 9;
    let best = 0;
    sets.forEach((have, k) => {
      const both = have.filter((w) => asked.has(w)), got = sum(both, worth);
      if (both.length === 1 && !k && held.get(both[0]) <= 2 && asked.size < 4) best = Math.max(best, got / 2);
      if (both.length >= 2 || (both.length && (asked.size === 1 || (have.length <= 2 && held.get(both[0]) <= 3 && worth(both[0]) > 0.55 * full)))) best = Math.max(best, (got * (got / full + got / (sum(have, worth) || 1))) / 2);
    });
    const whole = [...new Set(sets.flat())].filter((w) => asked.has(w)), spread = whole.length >= 2 ? sum(whole, worth) : 0, total = best + (0.35 * spread * spread) / full + named;
    if (total >= 2) score.push({ number, claim, score: Math.round(total * 10) / 10, total });
  }
  return score.sort((a, b) => b.total - a.total || a.number - b.number).slice(0, TOP.claims).map(({ number, claim, score: points }) => ({ number, claim, score: points }));
}

// Words

function heard(sound, same) {
  const line = same.reduce((text, [a, b]) => text.replaceAll(a, b), sound.toLowerCase()).replace(/[^a-z]/g, "").replace(/(.)\1+/g, "$1");
  return /[aeo]h$/.test(line) && line.length > 3 ? line.slice(0, -1) : line;
}

/** True when one letter changed, missing or added turns one into the other. */
function near(a, b) {
  if (Math.abs(a.length - b.length) > 1) return false;
  let i = 0;
  while (i < a.length && i < b.length && a[i] === b[i]) i += 1;
  return a.slice(i + 1) === b.slice(i + 1) || a.slice(i + 1) === b.slice(i) || a.slice(i) === b.slice(i + 1);
}

function kingJames(line) {
  let flat = line.replace(/[×+]/g, "");
  for (let less = flat.replace(/\([^()]*\)/g, ""); less !== flat; less = flat.replace(/\([^()]*\)/g, "")) flat = less;
  return flat.replace(/[()]/g, "").split(/[,;]/).map(plain);
}

/** How well a word fits English letters, which are a sound or a meaning. */
function fits([, , , sound, gloss, count, , renderings], typed, lists) {
  const { text, ear, mind, tight } = typed, here = heard(sound, lists.heard);
  let best = here === ear ? (sound === text.toLowerCase() ? 31 : 27) : ear.length >= 4 && here && near(here, ear) ? 8 : 0;
  if (!mind) return best;
  const line = (x) => fold(x, lists).join(" "), glosses = gloss.split(",").map(line), at = glosses.indexOf(mind);
  if (at >= 0) best = Math.max(best, 28 - 0.15 * at);
  else if (` ${glosses.join(" ")} `.includes(` ${mind} `)) best = Math.max(best, 18);
  else if (kingJames(renderings).includes(tight) || (mind.length >= 8 && plain(renderings).includes(tight))) best = Math.max(best, 20 + Math.min(count, 400) / 60);
  else if (` ${line(renderings)} `.includes(` ${mind} `)) best = Math.max(best, 14);
  return best;
}

async function words(typed, lists) {
  const text = typed.trim(), rows = (await Promise.all(Array.from({ length: lists.parts }, (_, i) => record(`find/words-${i}`)))).flat(), number = text.toLowerCase().match(/^([hg]?)\s*0*(\d{1,4})$/), want = hebrew(text), old = greek(text);
  let points = null;
  if (number) points = (r) => (r[1] === Number(number[2]) && ["", r[0]].includes(number[1].toUpperCase()) ? 50 : 0);
  else if (want) {
    const written = new Map(own(await record(`find/form-${want.at(-1).charCodeAt(0)}`).catch(() => ({})), want) ?? []);
    points = (r) => {
      if (r[0] !== "H") return 0;
      const have = hebrew(r[2]), one = have === want ? 40 + (VOWELS.test(text) && r[2].normalize("NFC") === text.normalize("NFC")) : want.length >= 3 && have.length >= 3 && (want.startsWith(have) || want.endsWith(have)) ? 10 + have.length : 0;
      return Math.max(one, written.has(r[1]) ? 30 + Math.min(written.get(r[1]), 9) : 0);
    };
  } else if (/[α-ωἀ-῾]/.test(text.toLowerCase())) points = (r) => (r[0] === "G" && greek(r[2]) === old ? 40 : 0);
  else { const mind = fold(text, lists).join(" "), asked = { text, ear: heard(text, lists.heard), mind, tight: plain(mind) }; points = (r) => fits(r, asked, lists); }
  const score = rows.map((r) => { const got = points(r); return [got && got + Math.min(r[5], 900) / 1000 - 0.5 * r[6], r]; }).filter(([got]) => got > 0);
  return score.sort((a, b) => b[0] - a[0] || (a[1][0] !== "H") - (b[1][0] !== "H") || a[1][1] - b[1][1]).slice(0, TOP.words).map(([, r]) => ({ language: r[0], number: r[1], word: r[2], sound: r[3], gloss: r[4], count: r[5] }));
}

// A verse half remembered

/** src/serve/seek.py cuts the words of the index the same way. */
function stem(word, { ends }) {
  const end = ends.find((x) => word.endsWith(x) && word.length - x.length >= 3), out = end ? word.slice(0, -end.length) : word;
  return out.endsWith("y") && out.length > 3 ? `${out.slice(0, -1)}i` : out;
}

async function verses(text, lists) {
  const telling = [...new Set(fold(text, lists).filter((w) => !lists.common.includes(w)).map((w) => stem(w, lists)))];
  if (!telling.length) return [];
  const [longs, ...found] = await Promise.all([record("find/longs"), ...telling.map((w) => record(`find/verse-${w.slice(0, 2)}`).then((shelf) => own(shelf, w) ?? [], () => []))]), score = new Map(), usual = sum(longs, (n) => n) / longs.length;
  for (const flat of found) {
    const rare = Math.log(1 + longs.length / (flat.length / 2 + 1));
    for (let i = 0, at = 0; i < flat.length; i += 2) {
      at += flat[i];
      const held = score.get(at) ?? [0, 0];
      const often = flat[i + 1] / VERSIONS;
      score.set(at, [held[0] + 1, held[1] + (rare * often * 2.2) / (often + 1.2 * (0.25 + (0.75 * longs[at]) / usual))]);
    }
  }
  const order = await everyVerse(lists), whole = [...score].some(([, [n]]) => n === telling.length), best = [...score].filter(([, [n]]) => !whole || n === telling.length).sort((a, b) => b[1][1] - a[1][1] || a[0] - b[0]).slice(0, TOP.verses);
  return Promise.all(best.map(async ([at]) => { const [id, verse] = order[at], body = await record(`verse/${id}`); return { id, verse, plane: "kjv", text: body.versions.find((v) => v.code === "kjv")?.text ?? "" }; }));
}

/** What a person typed, read four ways, as the address /find answers it. */
export async function find(typed) {
  const text = typed.slice(0, 300), lists = await record("find/lists"), place = parse(text, lists), here = place ? await covered(place, lists) : [], few = text.split(/\s+/).filter(Boolean).length;
  return { asked: text, place: here.length ? { shown: await shown(place), verses: here.slice(0, 200) } : null, claims: await claims(text, lists), words: few && few < 4 ? await words(text, lists) : [], verses: here.length ? [] : await verses(text, lists) };
}
