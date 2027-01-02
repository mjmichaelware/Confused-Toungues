// Hebrew inside an English line jumps about unless each run is set apart and says what language it is.

import { make } from "./make.js";

const RUN = /([\u0590-\u05FF](?:[\u0590-\u05FF\s]*[\u0590-\u05FF])?)|([\u0370-\u03FF\u1F00-\u1FFF](?:[\u0370-\u03FF\u1F00-\u1FFF\s\u2019]*[\u0370-\u03FF\u1F00-\u1FFF])?)/g;

export const hebrew = (text) => make("bdi", { lang: "he", dir: "rtl" }, text);
export const greek = (text) => make("bdi", { lang: "grc", dir: "ltr" }, text);
export const script = (language, text) => (language === "G" ? greek(text) : hebrew(text));

/** The letters alone, as the scrolls have them. The stroke that joins two words is not a vowel, so it stays. */
export const bare = (text) => text.replace(/[\u0591-\u05BD\u05BF-\u05C7]/g, "");

/** Typed quotation marks as a printer sets them. */
export const curly = (line) => line.replace(/(^|[\s([—])"/g, "$1“").replaceAll('"', "”").replace(/(^|[\s([“])'/g, "$1‘").replaceAll("'", "’");

/** An English line with Hebrew or Greek in it, as a list of pieces ready to put on the page. */
export function mixed(typed) {
  const line = curly(typed);
  const out = [];
  let at = 0;
  for (const run of line.matchAll(RUN)) {
    out.push(line.slice(at, run.index), run[1] ? hebrew(run[1]) : greek(run[2]));
    at = run.index + run[0].length;
  }
  out.push(line.slice(at));
  return out.filter(Boolean);
}
