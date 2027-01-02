// Fetch little and keep what came. One request for one record, and none at all the second time.

const held = new Map();
const SHELF = "book-4"; // change the number when the records change

async function bring(address) {
  const shelf = await globalThis.caches?.open(SHELF).catch(() => null);
  const kept = await shelf?.match(address);
  if (kept) return kept.json();
  const came = await fetch(address);
  if (!came.ok) throw new Error((await came.json().catch(() => null))?.problem ?? "This page could not be opened.");
  await shelf?.put(address, came.clone()).catch(() => null);
  return came.json();
}

/** A record such as "word/H6763" or "chapter/Exod.26". */
export function record(name) {
  if (!held.has(name)) held.set(name, bring(`data/${name}.json`).catch((err) => { held.delete(name); throw err; }));
  return held.get(name);
}

/** Look something up. Answers to typed words are not kept. */
async function typed(address, text) {
  const came = await fetch(`${address}?q=${encodeURIComponent(text)}`);
  if (!came.ok) throw new Error((await came.json().catch(() => null))?.problem ?? "The search did not answer.");
  return came.json();
}
export const find = (text) => typed("find", text);
export const ask = (text) => typed("ask", text);

/** [[book, English name, plane, [verses in each chapter]]] */
export const books = () => record("books");

/** "Exod.26.20" -> "Exodus 26:20" */
export async function title(ref) {
  const [book, chapter, verse] = ref.split(".");
  const name = (await books()).find((b) => b[0] === book)?.[1] ?? book;
  return `${name} ${chapter}${verse ? `:${verse}` : ""}`;
}
