// The page of the map: every pair of verses in the Bible has a place on it, and the ones that are tied together have a light.

import { make } from "../make.js";
import { map } from "./page.js";

export async function show({ map: asked, in: tongue = "" }) {
  return { title: "The map", look: "mapped", body: [make("section", null, make("h1", null, "Every verse beside every other"),
    make("p", null, "Each light is two verses that share rare words. Touch one to read both.")), await map({ pair: asked === "all" ? "" : asked, tongue, address: true })] };
}
