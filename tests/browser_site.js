// The public site, as files behind a server that only hands out files. It must find the same things as the book at home.
const assert = require("node:assert/strict");
const path = require("node:path");
const { spawn } = require("node:child_process");

const TYPED = ["Eve ate an apple", "money is the root of all evil", "the rib", "is hell eternal", "gays go to hell", "what does john 3:16 mean", "god helps those who help themselves", "Jesus wept", "hesed", "khesed", "ruach", "spirit", "holy ghost", "love", "H7307", "g26", "7307", "fear of the lord", "virgin",
  "בראשית", "חסד", "רוּחַ", "והאדם", "λόγος", "agape", "constructor", "__proto__", "qq", "a", "Gen 1:1", "genesis 1", "1 cor 13", "First Samuel 3 v 4", "Jude 5", "ps 23:1-3", "mal 4:5", "joel 2:28", "gen 31:55", "2 John", "exodus 20:2-17", "gen 1-2", "hezekiah 3:4", "song of songs 2:1", "isaiah 7 14"];
const QUOTES = { "sin lieth at the door": "Gen.4.7", "the lord is my shepherd i shall not want": "Ps.23.1", "vanity of vanities": "Eccl.1.2", "a virgin shall conceive": "Isa.7.14", 
  "swords into plowshares": "Mic.4.3 Isa.2.4 Joel.4.10", "deep calls to deep": "Ps.42.8", "am i my brothers keeper": "Gen.4.9", "the truth shall make you free": "John.8.32", "be still and know that i am god": "Ps.46.11", "for god so loved the world": "John.3.16" };

module.exports = ({ test, still, serve }) => {
  let server = null, base = "";
  async function site(browser, address, settings = {}) {
    server ??= (async () => {
      const port = 9600 + (process.pid % 300), child = spawn(process.env.PYTHON ?? "python3", [path.join(__dirname, "site_server.py"), String(port)], { stdio: "ignore" });
      process.on("exit", () => child.kill());
      base = `http://127.0.0.1:${port}/`;
      for (let k = 0; k < 200; k += 1) { if (await fetch(base).then((r) => r.ok, () => false)) return; await new Promise((next) => { setTimeout(next, 100); }); }
      throw new Error("The public site did not start.");
    })();
    await server;
    const room = await browser.newContext({ viewport: { width: 390, height: 844 }, serviceWorkers: "block", ...settings }), page = await room.newPage();
    page.faults = [];
    page.asked = [];
    page.on("pageerror", (err) => page.faults.push(String(err)));
    page.on("response", (r) => page.asked.push([r.status(), new URL(r.url()).pathname, Number(r.headers()["content-length"])]));
    await page.goto(base + address);
    await still(page);
    return page;
  }

  test("V-05 the public site finds what the book at home finds", async (browser) => {
    const page = await site(browser, ""), port = 9950 + (process.pid % 40), home = await serve(port);
    for (const typed of TYPED) {
      const here = await (await fetch(`http://127.0.0.1:${port}/find?q=${encodeURIComponent(typed)}`)).json(), there = await page.evaluate(async (text) => (await import(new URL("js/away.js", location.href).href)).find(text), typed);
      for (const found of [here, there]) found.words = found.words.map(({ language, number, word, sound, gloss, count }) => [language, number, word, sound, gloss, count].join(" "));
      for (const kind of ["claims", "words", "place"]) assert.deepEqual(there[kind], here[kind], `${typed}: ${kind}`);
      assert.equal(there.verses.length > 0, here.verses.length > 0 && !["a"].includes(typed), typed);
    }
    home.kill();
    for (const [typed, verse] of Object.entries(QUOTES)) assert.ok(verse.split(" ").includes(await page.evaluate(async (text) => (await (await import(new URL("js/away.js", location.href).href)).find(text)).verses[0].id, typed)), typed);
  });

  test("V-05 every kind of page opens from plain files, and nothing asks for a server", async (browser) => {
    const page = await site(browser, "");
    assert.ok(!(await page.isVisible("text=What it did")) && await page.isVisible("footer >> text=How we know"));
    for (const [address, words] of [["?word=H6763", /tsela/], ["?word=G26", /agape/], ["?verse=Gen.2.22", /hatsela/], ["?verse=Ps.119.176", /Psalms? 119:176/], ["?verse=Gen.1", /bereshit|בְּ/], ["?chapter=Gen.1", /Genesis 1/], ["?uses=H6763", /Exodus/], ["?claim=16", /rib|side/i], ["?claim=all", /355|What people say/], ["?lesson=1", /Done when/i],
      ["?find=eve%20ate%20an%20apple", /Eve ate an apple/], ["?river=H2617", /eleos|ἔλεος/], ["?river=H2398+H5771+H6588", /hamartano/], ["?bridge=Gen.3.16-Gen.4.7", /teshuqatekh/], ["?visions=Ezek.1-Rev.4", /aetos|ἀετ/], ["?map=all", /36,032 links/], ["?settings=all", /Kept in this browser/], ["how.html", /What is not checked/]]) {
      await page.goto(base + address);
      await still(page);
      await page.waitForFunction((source) => new RegExp(source.slice(1, source.lastIndexOf("/")), source.slice(source.lastIndexOf("/") + 1)).test(document.getElementById("page").textContent), String(words)).catch(() => { throw new Error(`${address} does not show ${words}`); });
    }
    assert.deepEqual(page.faults, []);
    assert.deepEqual(page.asked.filter(([status, at]) => status >= 400 || /^\/(mine|find|ask)\b/.test(at)), []);
    for (const [status, at, size] of page.asked) assert.ok(status === 304 || size <= 200_000 || at.endsWith(".woff2"), `${at} is ${size} bytes`);
  });

  test("R-11 ten questions, and every way out of them leads somewhere", async (browser) => {
    const page = await site(browser, "help.html");
    assert.equal(await page.$$eval("details", (all) => all.length), 10);
    assert.equal(await page.$$eval("details[open]", (all) => all.length), 0);
    await page.click("text=Somebody told me the Bible says something");
    await page.click("text=Eve ate an apple");
    await page.waitForFunction(() => /What the words say about it/.test(document.getElementById("page").textContent));
    for (const from of ["", "how.html"]) { await page.goto(base + from); assert.equal(await page.getAttribute("footer >> text=Help", "href"), "help.html"); }
    await page.goto(`${base}help.html`);
    const ways = await page.$$eval("main a", (all) => all.map((a) => [a.getAttribute("href"), a.textContent]));
    assert.ok(ways.length >= 8);
    for (const [href, text] of ways) {
      await page.goto(base + href.replace(/^\.\//, ""));
      await still(page);
      assert.doesNotMatch(await page.textContent("#page"), /did not open|Nothing was found/, text);
      if (href.includes("#")) assert.ok(await page.$(href.slice(href.indexOf("#"))), href);
    }
    for (const [address, named] of [["?settings=all", ["Sounds", "Meanings", "Vowel marks", "Dark", "Paper"]], ["?map=all", ["Show it as a table", "Flat", "484"]]]) { // what the help calls by name is called that on the page
      await page.goto(base + address);
      await still(page);
      for (const one of named) await page.waitForSelector(`#page >> text="${one}"`, { timeout: 8000 }).catch(() => { throw new Error(`${address} has no ${one}`); });
    }
    assert.deepEqual(page.faults, []);
    const plain = await site(browser, "help.html", { javaScriptEnabled: false });
    await plain.click("text=I cannot read a single Hebrew letter");
    assert.ok(await plain.isVisible("text=so the first word of a line is the one on the right"));
  });

  test("V-05 what is not on the public site says where it is", async (browser) => {
    const page = await site(browser, "?bridge=Gen.1.1-Rev.1.1");
    assert.match(await page.textContent("#page"), /The book on your own phone has it/);
    await page.goto(`${base}?uses=H430`); // two hundred of 2,600
    await page.click("text=Show 100 more");
    await page.waitForFunction(() => document.querySelectorAll(".uses li").length === 200);
    assert.match(await page.textContent("#page"), /200 of 2,\d\d\d shown\. The page of the word names every place/);
    await page.goto(`${base}?map=all`);
    await page.waitForSelector(".hidden-share");
    await page.evaluate(() => document.querySelector(".stage").picture.pick(80, 160));
    await page.waitForSelector(".pair");
    assert.equal(await page.$$eval(".pair a[href^='?bridge']", (all) => all.length), 0);
    assert.deepEqual(page.faults, []);
  });
};
