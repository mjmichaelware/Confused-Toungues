// Atom Q-14: the book for someone who hears it, or sees little. What a program can check on every page; whether it is good to use, only a person who reads this way can say (tests/people.md).
const assert = require("node:assert/strict");

const PAGES = ["", "?word=H2617", "?word=G4102", "?verse=Gen.1", "?verse=Gen.1.1", "?chapter=Gen.1", "?uses=H6763", "?claim=16", "?claim=all", "?ask=", "?ask=jesus%20wept%20because%20he%20was%20sad", "?find=hesed", "?find=zzqq", "?word=H999999", "?lesson=1", "?lesson=10", "?lesson=all",
  "?learn=today", "?train=pairs&lesson=6", "?read=Gen.1.1", "?notes=all", "?map=all", "?map=Gen.3.16-Gen.4.7", "?map=time", "?bridge=Gen.3.16-Gen.4.7", "?bridge=", "?visions=Ezek.1-Rev.4", "?visions=all", "?river=H2617", "?exhibit=all", "?exhibit=tsela", "?exhibit=sea", "?exhibit=mirrors", "?log=all", "?settings=all", "how.html", "help.html"];

/** Everything wrong on the page now, in words. Runs inside it. */
function look() {
  const wrong = [], say = (what, el) => wrong.push(`${what}: ${el ? el.outerHTML.replace(/\s+/g, " ").slice(0, 110) : ""}`), all = (query, root = document) => [...root.querySelectorAll(query)];
  const shown = (el) => el.getClientRects().length > 0 && getComputedStyle(el).visibility !== "hidden", silent = (el) => Boolean(el.closest("[aria-hidden=true]"));
  const words = (el) => [...el.childNodes].map((n) => (n.nodeType === 3 ? n.data : n.nodeType !== 1 || n.getAttribute("aria-hidden") === "true" ? "" : n.getAttribute("aria-label") ?? n.getAttribute("alt") ?? words(n))).join(" ").trim();
  const name = (el) => (el.getAttribute("aria-labelledby") ?? "").split(" ").filter(Boolean).map((id) => document.getElementById(id)?.textContent ?? "").join(" ").trim() || el.getAttribute("aria-label")?.trim() || [...(el.labels ?? [])].map(words).join(" ").trim() || (el.matches("input, select, textarea") ? "" : words(el)) || el.title?.trim() || (el.type === "submit" && el.value) || "";

  // names
  for (const el of all("a[href], button, input:not([type=hidden]), select, textarea, summary, [role=button], [role=slider], [role=application], [role=img], [tabindex='0'], dialog[open], iframe")) if (shown(el) && !silent(el) && !name(el)) say("no name", el);
  for (const el of all("img")) if (!el.hasAttribute("alt")) say("a picture without words", el);
  for (const el of all("svg, canvas")) if (shown(el) && !silent(el) && !el.closest("[role=img], [role=application]") && !name(el)) say("a drawing that is neither named nor set aside", el);
  for (const el of all("a[href], button, input, select, textarea, [tabindex='0']")) if (shown(el) && silent(el) && el.tabIndex >= 0) say("can be reached but is not spoken", el);
  for (const el of all("[role=img]")) if (el.querySelector("a[href], button")) say("called one picture, and holds things to touch", el);
  for (const el of all("*")) if (/auto|scroll/.test(getComputedStyle(el).overflowX) && el.scrollWidth > el.clientWidth + 1 && el.tabIndex < 0 && !el.querySelector("a[href], button, input, [tabindex='0']")) say("slides sideways, but not by keys", el);
  const parts = all("[role=search], nav, form[aria-label], [role=region]").filter(shown).map((el) => `${el.getAttribute("role") ?? el.tagName} ${name(el).slice(0, 60)}`);
  if (new Set(parts).size !== parts.length) say(`two parts of the page have one name: ${parts.find((one, k) => parts.indexOf(one) !== k)}`);
  for (const el of all("fieldset")) if (shown(el) && !el.querySelector("legend")?.textContent.trim()) say("a group without a name", el);
  for (const el of all("table")) if (!el.querySelector("th") || !(el.caption || name(el) || el.closest("section, details"))) say("a table without heads or name", el);

  // order
  if (document.documentElement.lang !== "en") say("the page does not say its language", document.documentElement);
  if (document.title.trim().length < 5) say("no title");
  const heads = all("h1, h2, h3, h4, h5, h6").filter((h) => shown(h) && !silent(h));
  if (heads.filter((h) => h.tagName === "H1").length !== 1) say(`${heads.filter((h) => h.tagName === "H1").length} first headings`);
  heads.reduce((before, h) => { const at = Number(h.tagName[1]); if (at > before + 1) say(`a heading that skips from ${before} to ${at}`, h); return at; }, 0);
  for (const h of heads) if (!words(h)) say("an empty heading", h);
  if (all("main").length !== 1 || all("header").length < 1) say("the page has no one main part");
  for (const el of all("[tabindex]")) if (el.tabIndex > 0) say("jumps the order of Tab", el);
  for (const el of all("main, main *")) { const look_ = getComputedStyle(el); if (look_.order !== "0" || /reverse/.test(look_.flexDirection)) say("is seen in another order than it is spoken", el); }
  for (const el of all("li")) if (!el.parentElement.matches("ul, ol, menu")) say("a list item outside a list", el);
  for (const el of all("ul, ol")) for (const c of el.children) if (!c.matches("li, script, template")) say("in a list but no item", c);
  const ids = all("[id]").map((el) => el.id), twice = ids.filter((id, k) => ids.indexOf(id) !== k);
  if (twice.length) say(`two things are called ${twice}`);
  for (const key of ["aria-labelledby", "aria-describedby", "aria-controls", "for"]) for (const el of all(`[${key}]`)) for (const id of el.getAttribute(key).split(" ").filter(Boolean)) if (!document.getElementById(id)) say(`${key} points at nothing`, el);

  // contrast: each piece of text against what lies behind it
  const pen = document.createElement("canvas").getContext("2d", { willReadFrequently: true });
  const color = (text) => { pen.clearRect(0, 0, 1, 1); pen.fillStyle = text; pen.fillRect(0, 0, 1, 1); return [...pen.getImageData(0, 0, 1, 1).data]; };
  const light = (c) => c.slice(0, 3).map((v) => v / 255).map((v) => (v <= 0.03928 ? v / 12.92 : ((v + 0.055) / 1.055) ** 2.4)).reduce((sum, v, k) => sum + v * [0.2126, 0.7152, 0.0722][k], 0);
  const over = (top, under) => top.slice(0, 3).map((v, k) => v * (top[3] / 255) + under[k] * (1 - top[3] / 255)).concat(255);
  const behind = (el) => { const stack = []; for (let at = el; at; at = at.parentElement) { const c = color(getComputedStyle(at).backgroundColor); if (c[3]) stack.push(c); if (c[3] === 255) break; } return stack.reverse().reduce((under, c) => over(c, under), [18, 16, 14, 255]); };
  const walk = document.createTreeWalker(document.body, NodeFilter.SHOW_TEXT), seen = new Set();
  while (walk.nextNode()) {
    const el = walk.currentNode.parentElement;
    if (!walk.currentNode.data.trim() || seen.has(el) || !shown(el) || el.closest("script, style, :disabled")) continue;
    seen.add(el);
    let faint = 1;
    for (let at = el; at; at = at.parentElement) faint *= Number(getComputedStyle(at).opacity);
    const under = behind(el), look_ = getComputedStyle(el), ink = color(el.closest("svg") ? look_.fill : look_.color);
    ink[3] *= faint;
    const [a, b] = [light(over(ink, under)), light(under)], times = (Math.max(a, b) + 0.05) / (Math.min(a, b) + 0.05);
    if (times < 6.95) say(`${times.toFixed(1)} to 1`, el);
  }

  // language marks
  const text = document.createTreeWalker(document.body, NodeFilter.SHOW_TEXT);
  while (text.nextNode()) {
    const el = text.currentNode.parentElement, marked = el.closest("[lang]").getAttribute("lang");
    if (/[\u05D0-\u05EA]/.test(text.currentNode.data) && !/^(he|arc)$/.test(marked)) say("Hebrew that a voice would not know for Hebrew", el);
    if (/[\u0370-\u03FF\u1F00-\u1FFF]/.test(text.currentNode.data) && marked !== "grc") say("Greek that a voice would not know for Greek", el);
  }
  for (const el of all("[aria-label], [title], [placeholder], [alt]")) for (const key of ["aria-label", "title", "placeholder", "alt"]) if (/[\u05D0-\u05EA]/.test(el.getAttribute(key) ?? "") && !el.closest("[lang=he]")) say("Hebrew inside a spoken name", el);
  return wrong;
}

module.exports = ({ test, open, still }) => {
  const PARTS = 4;
  for (let part = 0; part < PARTS; part += 1) {
    test(`Q-14 names, order, contrast and language on every page, part ${part + 1} of ${PARTS}`, async (browser) => {
      const page = await open(browser, ""), home = new URL("./", page.url()), faults = [], titles = new Map();
      for (const address of PAGES.filter((_, k) => k % PARTS === part)) {
        for (const light of ["dark", "paper"]) {
          await page.evaluate((one) => localStorage.setItem("light", one), light);
          await page.goto(new URL(address || "./", home).href);
          if (!address.endsWith(".html")) await still(page);
          await page.evaluate((one) => { document.documentElement.dataset.light = one; }, light);
          await page.waitForTimeout(address.startsWith("?map") ? 500 : 60);
          for (const found of new Set(await page.evaluate(look))) faults.push(`${address || "home"} (${light}) ${found}`);
        }
        const title = await page.title();
        if (titles.has(title)) faults.push(`${address} has the same title as ${titles.get(title)}: ${title}`);
        titles.set(title, address);
      }
      assert.deepEqual([...new Set(faults)], []);
    });
  }

  test("Q-14 a page that is bad on purpose is seen to be bad", async (browser) => {
    const page = await open(browser, "");
    await page.evaluate(() => {
      document.querySelector("main").innerHTML = "<h1>One</h1><h3>Three</h3><h1>Two</h1><button></button><img src='x'><a href='#' aria-hidden='true'>hidden</a><p id='a'>צלע</p><p id='a'>λόγος</p><li>alone</li><input><table><tr><td>1</td></tr></table><button tabindex='3'>first</button><p class='faint'>too faint to read</p>";
      document.querySelector(".faint").style.color = "#555";
    });
    const found = (await page.evaluate(look)).join("\n");
    for (const want of ["no name", "a picture without words", "not spoken", "2 first headings", "skips from 1 to 3", "two things are called a", "outside a list", "a table without", "jumps the order", "to 1:", "Hebrew that", "Greek that"]) assert.ok(found.includes(want), `${want}\n${found}`);
  });
};
