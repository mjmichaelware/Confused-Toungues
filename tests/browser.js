// The pages in a real browser: node tests/browser.js. Needs Node and Playwright, which a phone does not have; python3 -m tests says so when they are missing.
const { chromium } = require("playwright");
const { spawn } = require("node:child_process");
const assert = require("node:assert/strict");
const fs = require("node:fs");
const os = require("node:os");
const path = require("node:path");

const ROOT = path.resolve(__dirname, ".."), PORT = 8700 + (process.pid % 200), BASE = `http://127.0.0.1:${PORT}/`;
const BOOK = process.env.HEBREW_BOOK_HOME ?? path.join(os.homedir(), "hebrew-book");

/** A home for one server: the book itself, and a part that is nobody's. */
function room() {
  const at = fs.mkdtempSync(path.join(os.tmpdir(), "hebrew-book-"));
  for (const name of ["book.db", "links", "sources"]) if (fs.existsSync(path.join(BOOK, name))) fs.symlinkSync(fs.realpathSync(path.join(BOOK, name)), path.join(at, name));
  return at;
}

async function serve(port, home = room()) {
  const server = spawn(process.env.PYTHON ?? "python3", ["-m", "src.serve.server"], { cwd: ROOT, env: { ...process.env, HEBREW_BOOK_PORT: String(port), HEBREW_BOOK_HOME: home, HEBREW_BOOK_MINE: path.join(home, "mine.db") }, stdio: ["ignore", "pipe", "inherit"] });
  await new Promise((ready, fail) => { server.stdout.once("data", ready); server.once("exit", () => fail(new Error("The server did not start."))); });
  return server;
}
const LONGEST = 90000; // thousandths of a second for one test
const tests = [];
const test = (name, run) => tests.push([name, run]);
module.exports = { test, BASE, PORT, ROOT, assert, serve };

const still = (page) => page.waitForFunction(() => !document.getElementById("page").hasAttribute("aria-busy"));
async function open(browser, address, settings = {}) {
  const room = await browser.newContext({ viewport: { width: 390, height: 844 }, serviceWorkers: "block", ...settings });
  const page = await room.newPage();
  page.setDefaultTimeout(15000);
  page.faults = [];
  page.on("pageerror", (err) => page.faults.push(String(err)));
  page.on("console", (line) => { if (line.type() === "error") page.faults.push(line.text()); });
  await page.goto(BASE + address);
  if (settings.javaScriptEnabled !== false) await still(page);
  return page;
}

test("X-23 tsela: 41 uses, 19 in Exodus, each opens its verse", async (browser) => {
  const page = await open(browser, "?word=H6763");
  const found = await page.$$eval(".places section", (all) => all.map((s) => [s.id, [...s.querySelectorAll(".refs a")].map((a) => [a.getAttribute("href"), Number(a.querySelector("sup")?.textContent.slice(1) ?? 1)])]));
  const count = (rows) => rows.reduce((sum, [, n]) => sum + n, 0);
  assert.equal(count(found.flatMap(([, rows]) => rows)), 41);
  assert.equal(count(found.find(([book]) => book === "Exod")[1]), 19);
  for (const [address, n] of found.flatMap(([, rows]) => rows)) {
    await page.click(`.places a[href="${address}"]`);
    await page.waitForFunction((want) => location.search === want && document.querySelector(".one.chosen"), address);
    await still(page);
    const words = await page.$$eval(".one.chosen bdi", (all) => all.map((x) => x.textContent.replace(/[^\u05D0-\u05EA]/g, "")));
    assert.equal(words.length, n, address);
    assert.ok(words.every((w) => w.includes("צל")), `${address}: ${words}`);
    await page.goBack();
    await page.waitForSelector(".places");
  }
  assert.deepEqual(page.faults, []);
});

test("V-04 every Hebrew run says it is Hebrew and is set apart", async (browser) => {
  for (const address of ["?word=H2617", "?word=G4102", "?verse=Ezek.1.4", "?find=hesed", "?claim=16", "?claim=122", "?ask=jesus%20wept%20because%20he%20was%20sad", "?lesson=3", "?lesson=10", "?train=pairs&lesson=6", "?read=Gen.1.1", ""]) {
    const page = await open(browser, address);
    const loose = await page.evaluate(() => {
      const out = [], walk = document.createTreeWalker(document.body, NodeFilter.SHOW_TEXT);
      while (walk.nextNode()) {
        const text = walk.currentNode.data, at = walk.currentNode.parentElement;
        if (/[\u05D0-\u05EA]/.test(text) && !at.closest("bdi[lang=he][dir=rtl]")) out.push(text);
        if (/[\u0370-\u03FF\u1F00-\u1FFF]/.test(text) && !at.closest("[lang=grc]")) out.push(text);
      }
      return out;
    });
    assert.deepEqual(loose, [], address);
    await page.context().close();
  }
});

test("V-06 a second visit asks for nothing", async (browser) => {
  const page = await open(browser, "?word=H6763"), asked = [];
  page.on("request", (r) => asked.push(new URL(r.url()).pathname));
  await page.click('.places a[href="?verse=Gen.2.22&word=H6763"]');
  await page.waitForSelector(".turn");
  assert.equal(asked.filter((a) => a.startsWith("/data/")).length, 1);
  await page.goBack();
  await page.waitForSelector(".places");
  await page.reload();
  await still(page);
  assert.equal(asked.filter((a) => a.startsWith("/data/")).length, 1);
});

test("V-07 each view has an address, and back returns to the same place", async (browser) => {
  const page = await open(browser, "?word=H6763");
  await page.evaluate(() => scrollTo(0, 700));
  await page.evaluate(() => document.querySelector('.places a[href^="?verse=Ezek.41.5&"]').click());
  await page.waitForSelector(".turn");
  await still(page);
  assert.match(page.url(), /\?verse=Ezek\.41\.5&word=H6763$/);
  assert.match(await page.title(), /^Ezekiel 41:5/);
  await page.goBack();
  await page.waitForSelector(".places");
  await still(page);
  assert.ok(Math.abs((await page.evaluate(() => scrollY)) - 700) < 3);
  await page.fill("header input", "gen 2:22");
  await page.press("header input", "Enter");
  await page.waitForFunction(() => location.search === "?find=gen%202%3A22" && /Genesis 2:22/.test(document.getElementById("page").textContent));
});

for (const width of [320, 390, 768, 1280, 1600]) {
  test(`V-03 nothing is wider than a screen of ${width}`, async (browser) => {
    for (const address of ["", "?word=H6763", "?word=H430", "?word=H3068", "?word=G2316", "?verse=Exod.26.20&word=H6763", "?verse=Ps.23", "?find=mercy", "?claim=16", "?claim=all", "?lesson=4", "?lesson=38", "?lesson=all", "?learn=today", "?train=pairs&lesson=4", "?read=Gen.1.2"]) {
      const page = await open(browser, address, { viewport: { width, height: 800 } });
      const [wide, screen] = await page.evaluate(() => [document.documentElement.scrollWidth, innerWidth]);
      assert.ok(wide <= screen, `${address} is ${wide} wide on a screen of ${screen}`);
      assert.deepEqual(page.faults, [], address);
      await page.context().close();
    }
  });
}

test("P-05 readable with scripts off", async (browser) => {
  for (const [address, words] of [["", ["What did someone tell you", "tsela"]], ["?word=H6763", ["tsela", "41 uses", "πλευρά", "Ezekiel 41:5"]], ["?verse=Gen.2.22", ["Genesis 2:22", "hatsela", "And the rib"]],
    ["?find=hesed", ["chesed", "loyal love"]], ["?lesson=10", ["Read your first verse", "bereshit", "you can read the verse aloud".replace("y", "Y")]], ["?lesson=all", ["Letters that look alike"]]]) {
    const page = await open(browser, address, { javaScriptEnabled: false }), text = await page.textContent("#page");
    for (const word of words) assert.ok(text.includes(word), `${address || "home"} does not show ${word}`);
    assert.ok(await page.$$eval("#page a[href]", (all) => all.length) > 0);
    await page.context().close();
  }
});

test("nothing typed can become code", async (browser) => {
  const page = await open(browser, `?find=${encodeURIComponent("<img src=x onerror=document.title='broken'>")}`);
  assert.equal(await page.$$eval("#page img", (all) => all.length), 0);
  await page.goto(BASE + "?word=H999999");
  await still(page);
  assert.match(await page.textContent("#page"), /No word has the number H999999/);
});

test("first screen under 300 KB", async (browser) => {
  const room = await browser.newContext({ serviceWorkers: "block" }), page = await room.newPage();
  let size = 0;
  page.on("response", async (r) => { size += Number(r.headers()["content-length"] ?? 0); });
  await page.goto(BASE, { waitUntil: "networkidle" });
  assert.ok(size < 300000, `${size} bytes`);
});

async function main() {
  const server = await serve(PORT), browser = await chromium.launch();
  for (const file of fs.readdirSync(__dirname).filter((f) => /^browser_.*\.js$|^map_speed\.js$|^access_test\.js$/.test(f))) require(path.join(__dirname, file))({ test, open, still, serve });
  const wanted = process.argv.slice(2), broken = [], queue = tests.filter(([name]) => !wanted.length || wanted.some((w) => name.includes(w))), all = queue.length;
  await Promise.all([0, 1, 2].map(async () => {
    while (queue.length) {
      const [name, run] = queue.shift();
      const late = new Promise((_, fail) => { setTimeout(() => fail(new Error(`It took longer than ${LONGEST / 1000} seconds.`)), LONGEST).unref(); });
      try { await Promise.race([run(browser), late]); } catch (err) { broken.push(name); console.log(`FAIL  ${name}\n${err.stack}`); }
    }
  }));
  await browser.close();
  server.kill();
  console.log(`Ran ${all} tests, ${broken.length} broken`);
  process.exit(broken.length || !all ? 1 : 0);
}
if (require.main === module) main();
