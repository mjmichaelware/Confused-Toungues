// One picture with the verse, its words and its place. The place stands inside the text, so cropping the picture cannot lose it.

import { make } from "./make.js";

const WIDE = 1080, TALL = 1350, EDGE = 96;
const COLOR = { ground: "#12100e", paper: "#efe6d6", quiet: "#b9ad97", chosen: "#c8a24a", rule: "#3b352c" };
const FACE = '"Garamond", "Ruhl", Georgia, serif';

/** Break words into lines no wider than the card. */
function lines(pen, text, wide = WIDE - 2 * EDGE) {
  const out = [""];
  for (const word of text.split(/\s+/)) {
    const longer = `${out.at(-1)} ${word}`.trim();
    if (pen.measureText(longer).width <= wide || !out.at(-1)) out[out.length - 1] = longer;
    else out.push(word);
  }
  return out;
}

/** What goes on the card, as text. Without a place there is no card. */
export function parts(body) {
  const lit = new Set(body.words.map((w) => `${w.language}${w.number}`));
  const verse = body.verses.find((v) => v.words.some((w) => lit.has(`${v.language}${w[3]}`))) ?? body.verses[0], english = verse?.versions.kjv ?? verse?.versions.web;
  if (!verse?.title || !english) throw new Error("This one has no verse, so there is no picture to make.");
  const word = body.words.find((w) => verse.words.some((v) => `${verse.language}${v[3]}` === `${w.language}${w.number}`)) ?? body.words[0];
  return {
    language: verse.language, title: verse.title, original: verse.words.map((w) => w[0] + w[1]).join("").replaceAll("׀ ", "").trim(),
    english: `${verse.title}: ${english.replace(/[[\]]/g, "")}`, // the place first, in the same line as the words
    word: word ? [word.word, `${word.sound}, ${word.gloss}. ${word.count === 1 ? "Used once" : `Used ${word.count.toLocaleString("en-US")} times`}.`] : null, aloud: body.aloud,
  };
}

/** Choose the largest size at which everything fits. Long verses make smaller letters, never a cut verse. */
export function draw(card, pen) {
  for (let size = 1; size > 0.3; size -= 0.04) {
    const todo = [];
    let y = EDGE + 20;
    const block = (text, px, color, { face = FACE, rtl = false, left = !rtl, tall = 1.35, space = 40 } = {}) => {
      pen.font = `${Math.round(px * size)}px ${face}`;
      for (const line of lines(pen, text)) {
        y += px * size * tall;
        todo.push({ line, font: pen.font, color, rtl, left, y });
      }
      y += space * size;
    };
    const old = card.language === "H";
    block(card.original, old ? 66 : 54, COLOR.chosen, { face: old ? '"Ruhl", serif' : FACE, rtl: old, tall: old ? 1.75 : 1.4, space: 56 });
    block(card.english, 44, COLOR.paper);
    if (card.word) { block(card.word[0], 76, COLOR.chosen, { face: old ? '"Ruhl", serif' : FACE, rtl: old, left: true, tall: 1.6, space: 0 }); block(card.word[1], 40, COLOR.quiet); }
    if (card.aloud) block(card.aloud, 44, COLOR.paper, { space: 0 });
    if (y > TALL - EDGE) continue;
    pen.fillStyle = COLOR.ground;
    pen.fillRect(0, 0, WIDE, TALL);
    const down = (TALL - EDGE - y) / 2;
    for (const one of todo) {
      pen.font = one.font;
      pen.fillStyle = one.color;
      pen.direction = one.rtl ? "rtl" : "ltr";
      pen.textAlign = one.left ? "left" : "right";
      pen.fillText(one.line, one.left ? EDGE : WIDE - EDGE, one.y + down);
    }
    return size;
  }
  throw new Error("This verse is too long for one picture.");
}

/** The picture on the page, with a button that sends it where the phone can, and a link that saves it everywhere. */
export async function offer(body) {
  const card = parts(body), canvas = make("canvas", { width: WIDE, height: TALL });
  await Promise.all([document.fonts.load('60px "Ruhl"', "א"), document.fonts.load('40px "Garamond"', "a"), document.fonts.load('40px "Garamond"', "λἀ")]);
  draw(card, canvas.getContext("2d"));
  const blob = await new Promise((done) => canvas.toBlob(done, "image/png")), name = `${card.title.replace(/[^A-Za-z0-9]+/g, "-")}.png`;
  const file = new File([blob], name, { type: "image/png" }), address = URL.createObjectURL(blob);
  const out = [make("img", { src: address, alt: `${card.english} ${card.word?.join(" ") ?? ""} ${card.aloud}`, width: WIDE, height: TALL })];
  if (navigator.canShare?.({ files: [file] })) out.push(make("button", { type: "button", onclick: () => navigator.share({ files: [file] }).catch(() => null) }, "Send the picture"));
  return [...out, make("a", { href: address, download: name }, "Save the picture")];
}
