// Fetch little and keep what came. One request for one record, and none at all the second time.

const held = new Map();
const packs = JSON.parse(document.documentElement.dataset.packs ?? "null"); // on the public site, where every record is a plain file: how many of a kind share one file
/** True on the public site, where no server answers and nothing of yours is kept but in the browser. */
export const AWAY = Boolean(packs);
const SHELF = `book-${document.documentElement.dataset.book ?? ""}`; // src/serve/shell.py writes the mark of this program and its data into the page, so records of an older book are never shown
globalThis.caches?.keys().then((names) => Promise.all(names.filter((name) => name.startsWith("book-") && name !== SHELF).map((name) => caches.delete(name)))).catch(() => null);

async function bring(address, as) {
  const shelf = await globalThis.caches?.open(SHELF).catch(() => null);
  const kept = await shelf?.match(address);
  if (kept) return kept[as]();
  const came = await fetch(address);
  if (!came.ok) throw new Error((await came.json().catch(() => null))?.problem ?? (AWAY ? "This page is not on the public site. The book on your own phone has it." : "This page could not be opened."));
  await shelf?.put(address, came.clone()).catch(() => null);
  return came[as]();
}

function once(address, as) {
  if (!held.has(address)) held.set(address, bring(address, as).catch((err) => { held.delete(address); throw err; }));
  return held.get(address);
}

/** A record such as "word/H6763" or "chapter/Exod.26". */
export async function record(name) {
  const [kind, key] = [name.slice(0, name.indexOf("/")), name.slice(name.indexOf("/") + 1)], number = packs?.[kind] && key.match(/\d+$/);
  if (!number) return once(`data/${name}.json`, "json");
  const body = (await once(`data/${kind}/${key.slice(0, number.index)}${Math.floor(number[0] / packs[kind])}.json`, "json"))[key]; // src/serve/export.py packs them the same way
  if (!body) throw new Error("There is nothing at this address.");
  return body;
}

/** A piece of a map, such as "map/original/0/3.5". */
export const bytes = (name) => once(`data/${name}`, "arrayBuffer");

/** Look something up. Answers to typed words are not kept. */
async function typed(address, text) {
  const came = await fetch(`${address}?q=${encodeURIComponent(text)}`);
  if (!came.ok) throw new Error((await came.json().catch(() => null))?.problem ?? "The search did not answer.");
  return came.json();
}
export const find = async (text) => (AWAY ? (await import("./away.js")).find(text) : typed("find", text));
export const ask = (text) => typed("ask", text);

/** [[book, English name, plane, [verses in each chapter]]] */
export const books = () => record("books");

/** "Exod.26.20" -> "Exodus 26:20" */
export async function title(ref) {
  const [book, chapter, verse] = ref.split(".");
  const name = (await books()).find((b) => b[0] === book)?.[1] ?? book;
  return `${name} ${chapter}${verse ? `:${verse}` : ""}`;
}
