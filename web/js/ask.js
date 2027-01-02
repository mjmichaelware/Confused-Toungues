// One box: type it, say it, or hold up a page. Each step is shown as it happens, and the verse stands beside every answer.

import { draw } from "./answer.js";
import { ask, record, title } from "./data.js";
import { make } from "./make.js";
import { give, mine, shown, tell, told } from "./mine.js";
import { curly, mixed, script } from "./rtl.js";
import { listen } from "./voice.js";

const DOTS = 1600; // the longer side of a photo; more only makes it slow
const held = new Map(); // what was answered since the page was opened, so that going back asks nothing again
let way = "typed";

const button = (text, act, kind) => make("button", { type: "button", class: kind, onclick: act }, text);
const part = (name, ...inside) => make("section", null, make("h2", null, name), ...inside);
const go = (text, how) => { way = how; held.delete(text); import("./router.js").then((r) => r.go(`?ask=${encodeURIComponent(text)}`)); };

/** The photo, upright and no larger than it has to be. */
async function shrink(file) {
  const photo = await createImageBitmap(file, { imageOrientation: "from-image" }), by = Math.min(1, DOTS / Math.max(photo.width, photo.height));
  const canvas = make("canvas", { width: Math.round(photo.width * by), height: Math.round(photo.height * by) });
  canvas.getContext("2d").drawImage(photo, 0, 0, canvas.width, canvas.height);
  return new Promise((done) => { canvas.toBlob(done, "image/jpeg", 0.85); });
}

async function look(file, note) {
  note.textContent = "Reading the page.";
  const got = await give("photo", await shrink(file), "image/jpeg");
  note.textContent = got.line;
  if (got.verses.length === 1) go(await title(got.verses[0].verse), "photo");
  else note.after(make("p", { class: "row" }, got.verses.map((v) => make("a", { href: `?ask=${encodeURIComponent(v.title)}`, onclick: () => { way = "photo"; } }, v.title))));
}

async function hear(box, note) {
  const { listening, about } = await mine("switches");
  if (!listening) {
    note.replaceChildren(about, " ", button("Turn it on", async () => { await tell("switch", { name: "listening", on: true }); hear(box, note); }));
    return;
  }
  note.textContent = "Listening.";
  const said = (await listen("en-US")) ?? (await tell("listen")).heard;
  note.textContent = said ? "" : "I did not hear anything. Try again closer to the phone.";
  if (said) { box.value = said; go(said, "spoken"); }
}

/** The one box, with its three ways in. */
function entry(text = "", photo = "") {
  const note = make("p", { class: "label", role: "status" }), box = make("textarea", { rows: 2, "aria-label": "Your question", placeholder: "What did somebody say the Bible says?" });
  const send = () => { if (box.value.trim()) go(box.value.trim(), "typed"); };
  const safe = (act) => () => act().catch((err) => { note.textContent = err.message; });
  const file = make("input", { type: "file", accept: "image/*", capture: "environment", hidden: true, "aria-label": "A photo of a page", onchange: () => file.files[0] && safe(() => look(file.files[0], note))() });
  box.value = text;
  box.addEventListener("keydown", (event) => { if (event.key === "Enter" && !event.shiftKey) { event.preventDefault(); send(); } });
  return make("section", { class: "entry" }, box, make("div", { class: "choices three" }, button("Ask", send), button("Say it", safe(() => hear(box, note))), button("Photo", () => (photo ? (note.textContent = photo) : file.click()))), file, note);
}

const sentence = (s, packet) => make("p", null, mixed(s.text), " ", s.ids.map((id) => {
  const [kind, name, other] = id.split(":"), verse = packet.verses.find((v) => v.verse === name);
  return [make("a", { class: "label small", href: kind === "word" ? `?word=${name}` : `?verse=${name}` }, kind === "word" ? "word" : verse?.title ?? [name, other].filter(Boolean).join(" and ")), " "];
}));

/** What a model wrote is always marked as such, and stands apart from what the book says. */
function written({ sentences, by, why, preview, entry: kept }, packet, again) {
  if (sentences.length) {
    return [make("section", { class: "mark model" }, make("h2", null, "In short"), sentences.map((s) => sentence(s, packet)),
      make("p", { class: "label small" }, `${by} put these facts into sentences. The book then checked every name, number and word in them against what stands below.`), kept ? waiting({ entry: kept }) : null)];
  }
  if (!preview) return why && !why.startsWith("No model is chosen") ? [make("p", { class: "label" }, why)] : [];
  const at = make("section", { class: "mark" }, make("h2", null, `Let ${preview.title} put it in a few sentences?`), make("p", null, `${preview.says} This is every word that would leave your phone:`), make("blockquote", { class: "leaves small" }, preview.text),
    make("div", { class: "choices" }, button("Yes, send it", async () => { await tell("choice", { name: "yes send", maker: preview.maker, value: true }); again(); }), button("No", async () => { await tell("choice", { name: "model", value: "none" }); at.replaceChildren(make("p", null, "Nothing was sent, and no model is used now. Settings has the choice.")); })));
  return [at];
}

/** The words two verses share, each a link. Their forms come a moment later. */
function shared(codes) {
  return codes.map((code) => {
    const at = make("a", { href: `?word=${code}` }, code);
    record(`card/${code}`).then((c) => at.replaceChildren(script(code[0], c.form), " ", make("i", null, c.sound))).catch(() => null);
    return [at, " "];
  });
}

/** What the verses are tied to. A number of strength never stands without its odds. */
function ties({ links, bridge }) {
  const out = [], spot = (ref, name) => make("a", { href: `?verse=${ref}` }, name);
  if (bridge?.direct) out.push(make("p", null, `${bridge.titles.join(" and ")} share `, shared(bridge.direct.words), ". ", make("span", { class: "label" }, bridge.odds)));
  else if (bridge?.middle) out.push(make("p", null, `${bridge.titles[0]} shares `, shared(bridge.middle.first.words), "with ", spot(bridge.middle.verse, bridge.middle_title), `, and that shares `, shared(bridge.middle.second.words), `with ${bridge.titles[1]}. `, make("span", { class: "label" }, bridge.odds)));
  else if (bridge) out.push(make("p", null, bridge.odds));
  for (const l of links ?? []) out.push(make("p", null, spot(l.a, l.titles[0]), " and ", spot(l.b, l.titles[1]), " share ", shared(l.shared), ". ", make("span", { class: "label" }, l.odds)));
  return out.length ? [make("div", { class: "side" }, part(bridge ? "Between the two" : "Tied to", out))] : [];
}

/** Your yes or no to a written answer that is not part of the book yet. */
function waiting({ entry: number }, done = () => null) {
  const at = make("p", { class: "row" }), act = (keep) => async () => { await tell("draft", { entry: number, keep }); at.replaceChildren(keep ? "Kept as yours." : "Thrown away."); done(); };
  at.append(button("Keep it", act(true)), button("Throw it away", act(false)));
  return at;
}

const care = ({ line, help, near }) => (line || help ? [make("section", { class: "wide mark care" }, line ? make(near ? "h1" : "p", null, line) : null, help ? make("p", null, help.split(/(988|116 123|findahelpline\.com|1-800-799-7233)/).map((bit, i) => (i % 2 ? make("a", { href: bit.includes(".") ? `https://${bit}` : `tel:${bit.replace(/\D/g, "")}` }, bit) : bit))) : null)] : []);

/** The page for each kind of answer. */
function page(got, text, again) {
  const heed = care(got.care ?? {}), box = make("div", { class: "side" }, part("Ask something else", entry()));
  if (got.kind === "answer") return [...heed, ...draw(got.packet, written(got.written, got.packet, again)), ...ties(got.packet), box];
  const head = make("section", { class: "wide" }, make("p", { class: "label" }, "You asked"), make("h1", null, curly(text)));
  if (got.kind === "lesson") return [...heed, head, make("section", null, make("p", null, "The trainer asks, and you say what you see."), make("ul", { class: "claims" }, [["?train=pairs", "Pairs to tell apart"], ["?train=voice", "Be asked aloud, one at a time"], ["?train=claims", "Answer something people say"], ["?learn=today", "Today"]].map(([to, name]) => make("li", null, make("a", { href: to }, name))))), box];
  if (got.kind === "unsure") return [...heed, head, make("section", null, make("p", null, curly(got.line)), make("ul", { class: "claims" }, [...got.read.claims.map((c) => [`?claim=${c.number}`, c.claim]), ...got.read.titles.map((name, i) => [`?verse=${got.read.verses[i]}`, name]),
    ...got.read.words.slice(0, 4).map((w) => [`?word=${w.language}${w.number}`, `${w.sound}, ${w.gloss}`])].map(([to, name]) => make("li", null, make("a", { href: to }, curly(name)))))), box];
  if (got.kind === "care") return [...heed, make("section", { class: "wide" }, make("p", null, got.line), make("p", null, make("a", { href: `?verse=${got.care.near.verse.replace(/\.\d+$/, "")}&from=4` }, "Read it"))), box];
  return [...heed, head, got.line ? make("section", null, make("p", null, got.line)) : null, box].filter(Boolean);
}

/** What you open from an answer is kept beside the question, so that you find your way back. */
function keep(parts, number) {
  if (number) parts.forEach((at) => at.addEventListener("click", (event) => { const to = event.target.closest("a[href^='?']"); if (to) tell("opened", { number, address: to.getAttribute("href") }).catch(() => null); }));
  return parts;
}

/** Ask, and show each step while it happens. */
async function run(text, place) {
  const steps = make("ol", { class: "steps", "aria-live": "polite" }), stop = button("Stop", () => tell("stop", { only: "answer" })), again = () => { held.delete(text); return run(text, place); };
  place.replaceChildren(make("section", { class: "wide" }, make("p", { class: "label" }, "You asked"), make("h1", null, curly(text)), steps, make("p", null, stop)));
  const show = (got) => { place.className = "two"; place.replaceChildren(...keep(page(got, text, again), got.number)); };
  let last = null;
  try {
    await told("answer", { text, way }, (step) => { last = step; if (step.line && !["hear", "show"].includes(step.step)) steps.append(make("li", null, curly(step.line))); });
  } catch (err) {
    last = await ask(text).then((packet) => ({ step: "show", kind: "answer", packet, written: { sentences: [] } }), () => ({ step: "problem", line: err.message })); // where no agent runs, the facts still do
  }
  way = "typed";
  if (!place.isConnected) return;
  if (last?.step !== "show") { stop.closest("p").replaceWith(button("Ask again", again)); return; }
  held.set(text, last);
  show(last);
}

async function before() {
  const { asked, drafts, photo } = await mine("questions"), list = make("div", { class: "side" }), open = drafts.filter((d) => d.state === "proposed");
  const past = () => (asked.length ? part("What you asked", make("ul", { class: "claims past" }, asked.map((a) => make("li", null, make("a", { href: `?ask=${encodeURIComponent(a.text)}` }, curly(a.text)), make("span", { class: "label small" }, `${a.way === "typed" ? "" : `${a.way}, `}${shown(a.time.slice(0, 10))}`), a.opened.length ? make("span", { class: "label small" }, a.opened.length === 1 ? "1 page opened" : `${a.opened.length} pages opened`) : null))),
    make("p", { class: "label" }, "These stay on this phone. The book keeps what you asked and nothing about who you are."),
    make("p", null, button("Erase all of it", async () => { const { gone } = await tell("erase"); held.clear(); list.replaceChildren(make("p", null, `${gone} ${gone === 1 ? "question is" : "questions are"} gone, here and in the nightly copies.`)); }))) : null);
  list.append(...[open.length ? part("Waiting for your yes", open.map((d) => make("div", { class: "passage" }, make("p", null, make("a", { href: `?ask=${encodeURIComponent(d.claim)}` }, curly(d.claim))), make("p", null, mixed(d.says)), waiting(d)))) : null, past()].filter(Boolean));
  return [list, photo];
}

export async function show({ ask: text = "" }) {
  const asked = text.trim().slice(0, 300);
  if (!asked) {
    const [list, photo] = await before().catch(() => [make("div", { class: "side" }), ""]);
    return { title: "Ask", look: "two", body: [make("div", { class: "side" }, make("section", null, make("h1", null, "Ask"), make("p", null, "Something you heard, a place, a word, or a page in Hebrew.")), entry("", photo)), list] };
  }
  const place = document.getElementById("page"), got = held.get(asked);
  if (got) return { title: asked, look: "two", body: keep(page(got, asked, () => run(asked, place)), got.number) };
  return { title: asked, look: "two", body: [], ready: () => run(asked, place) };
}
