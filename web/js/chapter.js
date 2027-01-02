// What to know before you read a chapter: five lines, a verse to begin with, and a way in. The rest is folded.

import { record, title } from "./data.js";
import { line } from "./line.js";
import { make, number } from "./make.js";
import { hebrew } from "./rtl.js";

const STORY = { "sequential imperfect": "It is told as a story, one step after another", perfect: "Most of its verbs look at a thing as done", imperfect: "Most of its verbs are open: will, would, may", "sequential perfect": "Most of its verbs say what will or should follow",
  imperative: "Most of its verbs are commands", participle: "Most of its verbs name the one who does a thing", "infinitive construct": "Most of its verbs are of the kind to do" };
const word = (w) => [make("a", { href: `?word=H${w.number}` }, hebrew(w.word)), " ", make("i", { class: "sound" }, w.sound), ` ${w.gloss.split(",")[0]}`];
const listed = (words, times = false) => words.flatMap((w, i) => [i ? "; " : "", word(w), times && w.times > 1 ? `, ${w.times} times` : ""]);
const verse = async (ref) => make("a", { href: `?verse=${ref}` }, await title(ref));

async function five(body, at) {
  const [form, share] = body.shapes[0] ?? [];
  return [
    `${body.verses} verses and ${number(body.words)} words, ${number(body.different)} of them different. A verse has about ${Math.round(body.long)}.`,
    body.aramaic > 0.5 ? "It is in Aramaic, so the Hebrew word lists do not help here." : `Number ${body.place} of ${body.of}, from the easiest chapter to the hardest. Know the 300 commonest words and you know ${Math.round(body.early)} in 100 here.`,
    form ? `${STORY[form] ?? `Most of its verbs are in the ${form}`}: ${Math.round(share)} in 100 are the ${form}.` : null,
    body.own.length ? ["Its own words: ", listed(body.own, true), "."] : null,
    body.reaches ? ["Its strongest tie to another chapter: ", await verse(body.reaches.from), " and ", await verse(body.reaches.to), "."] : null,
  ].filter(Boolean);
}

function rest(body) {
  return [
    body.learn.length ? ["Worth learning first: ", listed(body.learn), "."] : null,
    body.only.count ? [`${body.only.count} ${body.only.count === 1 ? "word is" : "words are"} found in no other chapter, such as `, listed(body.only.words), "."] : null,
    body.rests[0] ? `${body.rests[0]} of its ${body.verses} verses are cut in two by the scribes' main mark, with ${Math.round(body.rests[1])} in 100 of the words before the cut.` : null,
    body.names >= 10 ? `${Math.round(body.names)} in 100 of its words are names.` : null,
    `Know the 800 commonest words and you know ${Math.round(body.later)} in 100 here.`,
  ].filter(Boolean);
}

export async function show({ chapter: asked }) {
  const at = asked.split(".").slice(0, 2).join("."), start = make("p", null, make("a", { class: "start", href: `?verse=${at}` }, "Start reading"));
  let body;
  try { body = await record(`about/${at}`); }
  catch (err) { // the Greek chapters have no page of facts, but they can be read
    const text = await record(`chapter/${at}`);
    return { title: text.title, body: [make("section", null, make("h1", null, text.title), make("p", { class: "label" }, err.message), start)] };
  }
  const [first, more] = [await five(body, at), rest(body)];
  return { title: `Before you read ${body.title}`, body: [
    make("section", null, make("h1", null, body.title), make("ul", { class: "five" }, first.map((x) => make("li", null, x))), start),
    body.start ? make("section", null, make("h2", null, "A verse to begin with"), make("p", null, make("a", { href: `?verse=${body.start.verse}` }, body.start.title)), line("H", body.start.words.map(([text, after, sound]) => [text, after, sound, null, ""]), { glosses: false })) : null,
    make("details", null, make("summary", null, "More about it"), make("ul", { class: "five" }, more.map((x) => make("li", null, x))))].filter(Boolean) };
}
