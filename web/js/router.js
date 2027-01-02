// Every view has an address that can be sent to a friend. The view is named by the first word of the address: ?word=H6763

const views = new Map();
let turn = 0;

/** load is given the address and brings the module of a view only when it is first opened; the module exports show(asked). */
export const view = (name, load) => views.set(name, load);

export async function open(address = location.search, { back = null } = {}) {
  const mine = ++turn;
  const page = document.getElementById("page");
  const asked = Object.fromEntries(new URLSearchParams(address));
  const name = Object.keys(asked).find((key) => views.has(key)) ?? "home";
  page.setAttribute("aria-busy", "true");
  let drawn;
  try {
    drawn = await (await views.get(name)(asked)).show(asked);
  } catch (err) {
    const line = (tag, textContent, className = "") => Object.assign(document.createElement(tag), { textContent, className });
    drawn = { title: "Not found", body: [line("h1", "This page did not open"), line("p", err.message, "problem")] };
  }
  if (mine !== turn) return; // another view was opened while this one was loading
  page.className = drawn.look ?? "";
  page.replaceChildren(...drawn.body);
  page.removeAttribute("aria-busy");
  document.title = drawn.title ? `${drawn.title} · Confused Tongues` : "Confused Tongues";
  if (back === null && turn > 1) { scrollTo(0, 0); page.focus({ preventScroll: true }); }
  drawn.ready?.(); // a view may go to a place of its own
  if (back !== null) scrollTo(0, back);
}

export function go(address) {
  history.replaceState({ scroll: scrollY }, "");
  history.pushState({ scroll: 0 }, "", address || "./");
  return open(location.search);
}

export function start() {
  history.scrollRestoration = "manual";
  addEventListener("popstate", (event) => { if (!location.hash) open(location.search, { back: event.state?.scroll ?? 0 }); });
  document.addEventListener("click", (event) => {
    const link = event.target.closest?.("a");
    const to = link?.getAttribute("href");
    if (!to || event.defaultPrevented || event.button || event.metaKey || event.ctrlKey || event.shiftKey || link.target) return;
    if (to.startsWith("?") || to === "./") { event.preventDefault(); go(to === "./" ? "" : to); }
  });
  document.addEventListener("submit", (event) => {
    const box = event.target.elements.find;
    if (!box) return;
    event.preventDefault();
    if (box.value.trim()) { box.blur(); go(`?find=${encodeURIComponent(box.value.trim())}`); }
  });
  return open();
}
