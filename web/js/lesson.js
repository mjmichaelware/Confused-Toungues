// The lessons, each one page you can scroll, and the page of today. A rule, a look, a contrast, a try, and your own word that it is done.

import { record } from "./data.js";
import { added, make, number } from "./make.js";
import { mine, shown, tell } from "./mine.js";
import { curly, hebrew, mixed } from "./rtl.js";

const DAYS = ["Monday", "Tuesday", "Wednesday", "Thursday", "Friday", "Saturday", "Sunday"];
const HELP = [["letters", "English letters under the words"], ["glosses", "Meanings under the words"], ["vowels", "Vowel marks"]];
const PRACTICE = {
  draw: (what) => [`?train=draw&letters=${what}`, "Draw the letters"],
  sort: (what) => [`?train=letters&pair=${what}`, `Tell ${what[0]} from ${what[1]}`],
  verse: (what, name) => [`?read=${what}`, `Read ${name}`],
  bare: (what, name) => [`?read=${what}&bare=1`, `Read ${name} with no vowels`],
  front: (what, name) => [`?read=${what}&find=front`, `What stands in front in ${name}?`],
  verb: (what, name) => [`?read=${what}&find=verb`, `Find the verb in ${name}`],
  claims: () => ["?train=claims", "Answer something people say"],
};
const part = (name, ...inside) => make("section", null, make("h2", null, name), ...inside);
const sentence = (head) => head[0] + head.slice(1).toLowerCase();

const form = ([, text, sound, n], large) => make(n ? "a" : "span", { class: large ? "pole" : "form", href: n ? `?word=H${n}` : null }, hebrew(text), large ? make("span", { class: "sound" }, sound) : [" ", make("i", null, sound)]);

function table([head, ...rows]) {
  return make("div", { class: "scroll" }, make("table", null, make("thead", null, make("tr", null, head.map((x) => make("th", { scope: "col" }, x)))),
    make("tbody", null, rows.map((row) => make("tr", null, row.map((x) => make("td", null, mixed(x))))))));
}

function whole(verse) {
  return make("div", { class: "passage" }, make("p", null, make("a", { href: `?read=${verse.verse}` }, verse.title)),
    make("div", { class: "line" }, verse.words.map(([text, after, sound, n, gloss]) => make("a", { class: "one", href: n ? `?word=H${n}` : null }, hebrew(text + (after.startsWith("־") ? "־" : "")), make("span", { class: "sound" }, sound), make("span", { class: "means" }, gloss)))),
    make("p", null, added(verse.versions.kjv ?? verse.versions.web)));
}

function line([head, pieces], body) {
  if (pieces[0][0] === "table") return make("section", null, table(pieces[0][1]));
  const verses = pieces.filter((p) => p[0] === "verse").map((p) => body.verses[p[1]]), forms = pieces.filter((p) => p[0] === "form");
  const only = pieces.length === 1 && verses.length === 1;
  const text = only ? null : make("p", null, pieces.map((p) => (p[0] === "form" ? form(p) : p[0] === "verse" ? make("a", { href: `?read=${p[1]}` }, body.verses[p[1]].title) : mixed(p))));
  return part(sentence(head), head === "CONTRAST" && forms.length > 1 ? make("div", { class: "poles" }, forms.slice(0, 4).map((f) => form(f, true))) : null, text, head === "READ" || only ? verses.map(whole) : null);
}

function done(body) {
  const note = make("p", { class: "label", role: "status" });
  const button = make("button", { type: "button", class: "wide-button", onclick: async () => {
    button.disabled = true;
    try {
      const got = await tell("lesson", { number: body.number });
      note.replaceChildren(`Kept. You have met ${number(got.words)} words. `, got.after ? make("a", { href: `?lesson=${got.after}` }, `Go on to lesson ${got.after}`) : make("a", { href: "?learn=today" }, "Go to today"));
    } catch (err) { note.textContent = err.message; }
    button.disabled = false;
  } }, "I am done with this lesson");
  return make("section", null, button, note);
}

async function one(which) {
  const body = await record(`lesson/${which}`), last = body.lines.findLastIndex(([head]) => head === "DONE WHEN");
  const tries = body.practice.map(([kind, what, name]) => PRACTICE[kind](what, name));
  if (body.pairs.length) tries.push([`?train=pairs&lesson=${body.number}`, "Say what tells the pairs apart"]);
  const turn = (to, word) => (to ? make("a", { href: `?lesson=${to}` }, word) : make("span", null));
  return { title: body.title, look: "lesson", body: [
    make("section", null, make("p", { class: "label" }, `Lesson ${body.number} of 55`), make("h1", null, curly(body.title)),
      body.needs.length ? make("p", { class: "label" }, "After ", body.needs.flatMap(([n, name], i) => [i ? " and " : "", make("a", { href: `?lesson=${n}` }, curly(name))]), ".") : null),
    ...body.lines.slice(0, last).map((x) => line(x, body)),
    tries.length ? part("Practice", make("ul", { class: "claims" }, tries.map(([to, text]) => make("li", null, make("a", { href: to }, mixed(text)))))) : null,
    line(body.lines[last], body), done(body),
    make("nav", { class: "turn", "aria-label": "Nearby lessons" }, turn(body.before, "Before"), make("a", { href: "?lesson=all" }, "All lessons"), turn(body.after, "After"))].filter(Boolean) };
}

async function everything() {
  const sections = await record("lessons"), own = await mine("today").catch(() => null), past = new Set(own?.done);
  return { title: "Lessons", body: [make("section", null, make("h1", null, "Lessons"), make("p", null, "From the first letter to reading a chapter. Each is one page.")),
    ...sections.map(([name, rows]) => part(name, make("ol", { class: "claims" }, rows.map(([n, title]) => make("li", null, make("a", { href: `?lesson=${n}` }, `${n}. ${curly(title)}`), past.has(n) ? make("span", { class: "label" }, "done") : null)))))] };
}

/** A switch that is a plain checkbox with its words beside it. */
const box = (text, on, change) => make("label", { class: "check" }, make("input", { type: "checkbox", checked: on, onchange: (e) => change(e.target.checked) }), text);

function offer(given) {
  if (!given) return null;
  const at = make("section", { class: "mark" }, make("p", null, given.line), make("p", { class: "row" },
    make("button", { type: "button", onclick: async () => { await tell("switch", { name: given.switch, on: false }); at.replaceChildren(make("p", null, "They are off. You can turn them on again below.")); } }, "Turn them off"),
    make("button", { type: "button", onclick: async () => { await tell("switch", { name: given.switch, asked: true }); at.remove(); } }, "Leave them on")));
  return at;
}

function plan(day) {
  if (day.rest) return [make("p", null, day.line)];
  const go = (to, ...text) => make("li", null, make("a", { href: to }, text));
  return [make("ul", { class: "claims" },
    day.lesson ? go(`?lesson=${day.lesson.number}`, `Lesson ${day.lesson.number}: ${curly(day.lesson.title)}`) : null,
    day.pairs ? go("?train=pairs", `${day.pairs} ${day.pairs === 1 ? "pair" : "pairs"} to tell apart`) : null,
    day.verses.map((v) => go(`?read=${v.verse}`, `Read ${v.title}`, v.new.length ? [", with one new word, ", hebrew(v.new[0].word)] : "")),
    day.claims.length ? go("?train=claims", `Answer ${day.claims.length === 1 ? "one thing" : "two things"} people say`) : null),
  day.chapter ? make("p", null, make("a", { href: `?verse=${day.chapter.chapter}` }, day.chapter.title), ` is next on the reading path. ${day.chapter.line} `,
    make("button", { type: "button", class: "plain", onclick: async (e) => { await tell("chapter", { chapter: day.chapter.chapter, skip: true }); e.target.replaceWith("Skipped."); } }, "Skip it")) : null];
}

const inside = (day) => (day.rest ? "rest" : [day.lesson ? `lesson ${day.lesson.number}` : "", "pairs", day.reading ? "a verse" : "", day.claims ? "claims" : ""].filter(Boolean).join(", "));

async function today() {
  const own = await mine("today"), held = await mine("switches"), { method } = own;
  const rest = make("select", { onchange: (e) => tell("rest", { day: Number(e.target.value) }).then(async () => page.replaceChildren(...(await today()).body)) }, DAYS.map((d, i) => make("option", { value: i, selected: i === own.rest }, d)));
  const page = document.getElementById("page");
  return { title: "Today", look: "two", body: [
    make("section", { class: "wide" }, make("p", { class: "label" }, shown(own.today.date)), make("h1", null, "Today"), plan(own.today)), offer(own.offer),
    make("div", { class: "side" }, part("The week", make("ul", { class: "week" }, own.week.map((d) => make("li", null, make("span", null, d.day), make("span", { class: "label" }, inside(d))))), make("label", { class: "check" }, "Day of rest ", rest)),
      part("Your words", make("p", null, `You have met ${number(own.words)} different words and done ${own.done.length} of 55 lessons.`), make("p", null, make("a", { href: "?lesson=all" }, "All lessons")), make("p", null, make("a", { href: "?notes=all" }, "Your notes")))),
    make("div", { class: "side" }, part("Help on the page", HELP.map(([name, text]) => box(text, held.help[name], (on) => tell("switch", { name, on })))),
      part("Listening", make("p", null, held.about), box("Let the phone listen", held.listening, (on) => tell("switch", { name: "listening", on }))),
      part("Try out the method", make("p", null, "This book mixes the kinds of pairs. For thirty days it can give you half of them one kind at a time, and then show you both side by side."),
        method.report ? make("p", null, method.report.line) : null, box("Try both ways", Boolean(method.began), (on) => tell("method", { on }))))].filter(Boolean) };
}

export async function show(asked) {
  if (asked.learn) return today();
  return asked.lesson === "all" ? everything() : one(asked.lesson);
}
