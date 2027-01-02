// What you have opened once opens again with no network, even when the book itself is closed. It asks the book first, and falls back on what it kept.

const SHELF = `site-${"RELEASE"}`; // the book writes the number of the release here, so a new release starts with an empty shelf
const FILES = ["FILES"];
const PATIENCE = 4000; // thousandths of a second to wait for an answer before using the kept one
const own = (address) => address.pathname.includes("/mine/"); // your own part is never kept here

self.addEventListener("install", (event) => {
  event.waitUntil(caches.open(SHELF).then((shelf) => shelf.addAll(["./", ...FILES])).then(() => self.skipWaiting()));
});

self.addEventListener("activate", (event) => {
  event.waitUntil(caches.keys().then((names) => Promise.all(names.filter((name) => name.startsWith("site-") && name !== SHELF).map((name) => caches.delete(name)))).then(() => self.clients.claim()));
});

const late = () => new Promise((_, fail) => { setTimeout(() => fail(new Error("late")), PATIENCE); });

async function bring(asked, address) {
  const page = asked.mode === "navigate", shelf = await caches.open(SHELF);
  const kept = () => shelf.match(page ? "./" : asked); // every page is the same page; what it shows comes after it
  try {
    const fresh = fetch(asked), came = await ((await kept()) ? Promise.race([fresh, late()]) : fresh);
    if (came.ok && !page && !address.pathname.includes("/data/")) shelf.put(asked, came.clone()); // records have a shelf of their own
    return came;
  } catch (err) {
    const held = await kept();
    if (held) return held;
    throw err;
  }
}

self.addEventListener("fetch", (event) => {
  const address = new URL(event.request.url);
  if (event.request.method !== "GET" || address.origin !== location.origin || own(address) || address.pathname.endsWith("/sw.js")) return;
  event.respondWith(bring(event.request, address));
});
