// What the map does not show is said beside it, always: how many links are on the screen, how many are not, and how many luck alone would make.

import { make, number } from "../make.js";

/** Keep the strongest this many links: the number of bits at which a map has no more than that. All of them when many is 0. */
export function cut({ real }, many) {
  const at = many ? real.findIndex((n) => n <= many) : 0;
  return at < 0 ? real.length - 1 : at;
}

/** One line under the map. seen is what the map says when it comes to rest. */
export function line(told, places, seen) {
  const { real, luck } = told.maps[seen.map], links = real[seen.cut], by_luck = luck[seen.cut], pairs = (places.total * (places.total - 1)) / 2;
  const weak = real[0] - links, chance = by_luck >= 1 ? `Luck alone would make about ${number(Math.round(by_luck))} of them.` : "Luck made none this strong in three tries.";
  return make("p", { class: "hidden-share small", role: "status" }, `${number(seen.shown)} ${seen.shown === 1 ? "light" : "lights"} here, from ${number(links)} links on the whole map. ${chance} Not shown: ${weak ? `${number(weak)} weaker links, and ` : ""}${number(pairs - real[0])} pairs that share too little to count.`);
}
