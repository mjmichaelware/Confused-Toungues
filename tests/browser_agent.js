// The pages where you meet the agent, each against a server with a home of its own.
const assert = require("node:assert/strict");
const http = require("node:http");
const path = require("node:path");

module.exports = ({ test, open, still, serve }) => {
  let next = 8910 + (process.pid % 80) * 8;
  /** A server for one test, a page on it, and a way to close both. */
  async function alone(browser, settings = {}) {
    const port = next++, base = `http://127.0.0.1:${port}/`, server = await serve(port);
    const room = await browser.newContext({ viewport: { width: 390, height: 844 }, serviceWorkers: "block", ...settings }), page = await room.newPage(), faults = [];
    page.on("pageerror", (err) => faults.push(String(err)));
    page.on("console", (line) => { if (line.type() === "error" && !/Failed to load resource/.test(line.text())) faults.push(line.text()); });
    const tell = (name, sent) => fetch(`${base}mine/${name}`, { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify(sent) }).then((came) => came.text());
    return { page, base, server, faults, tell, go: async (address) => { await page.goto(base + address); await still(page); }, end: async () => { await room.close(); server.kill(); } };
  }
  const text = (page) => page.textContent("#page");
  const answered = (page) => page.waitForFunction(() => document.querySelector("#page h1") && !document.querySelector("#page .steps"));

  test("A-30 the verse is open beside every answer, and each step is told", async (browser) => {
    const { page, go, faults, end } = await alone(browser);
    await page.addInitScript(() => { // what the steps said, before the answer took their place
      globalThis.told = [];
      new MutationObserver(() => document.querySelectorAll(".steps li").forEach((li) => { if (!told.includes(li.textContent)) told.push(li.textContent); })).observe(document, { childList: true, subtree: true });
    });
    for (const [asked, verse] of [["eve ate an apple", "Genesis 3:6"], ["gen 3:16 and gen 4:7", "Genesis 4:7"], ["what does hesed mean", ""], ["jesus wept", "John 11:35"]]) {
      await go(`?ask=${encodeURIComponent(asked)}`);
      await answered(page);
      const open_ = await page.$$eval("#page .passage, #page .verse, #page .lines", (all) => all.filter((x) => /[\u05D0-\u05EA\u03B1-\u03C9]{2}/.test(x.textContent)).length);
      assert.ok(open_ > 0, `${asked}: no verse beside it`);
      if (verse) assert.ok((await text(page)).includes(verse), `${asked}: ${verse}`);
      assert.ok((await page.evaluate(() => told.length)) >= 2, asked);
      assert.ok(await page.evaluate(() => document.documentElement.scrollWidth <= innerWidth), asked);
    }
    await go("?ask=jesus%20wept%20because%20he%20was%20sad"); // not sure: one short question, and the places it could be
    await answered(page);
    assert.match(await text(page), /Is it John 11:35 you mean\?.*Matthew 26:75/s);
    await go("?ask=gen%203%3A16%20and%20gen%204%3A7");
    await answered(page);
    assert.match(await text(page), /Genesis 3:16 and Genesis 4:7 share .*Luck alone builds a bridge between 10 of 600 random pairs/s);
    await page.waitForFunction(() => /teshuqah/.test(document.getElementById("page").textContent));
    assert.deepEqual(faults, []);
    await end();
  });

  test("A-30 what a model wrote is marked, and nothing leaves before your yes", async (browser) => {
    const seen = [], maker = http.createServer((asked, said) => {
      let held = "";
      asked.on("data", (piece) => { held += piece; }).on("end", () => {
        if (asked.method === "POST") seen.push(held);
        said.end(JSON.stringify(asked.method === "POST" ? { choices: [{ message: { content: '{"sentences":[{"text":"Genesis 3:16 says I will greatly multiply your pain.","ids":["verse:Gen.3.16"]},{"text":"Genesis 3:16 says Eve is a slave.","ids":["verse:Gen.3.16"]}]}' } }] } : { data: [{ id: "small" }] }));
      });
    });
    await new Promise((ready) => { maker.listen(0, "127.0.0.1", ready); });
    const { page, go, tell, end } = await alone(browser);
    await tell("choice", { name: "model", value: "gemini" });
    await tell("choice", { name: "key", maker: "gemini", value: "planted-key" });
    await tell("choice", { name: "model name", maker: "gemini", value: "small" });
    await go("?ask=gen%203%3A16");
    await answered(page);
    assert.match(await text(page), /This is every word that would leave your phone/);
    assert.ok(!(await page.content()).includes("planted-key"));
    await page.click("button:text-is('No')");
    await page.waitForSelector("text=Nothing was sent");
    await go("?settings=all");
    await page.check("label:has-text('On this phone') input[type=radio]");
    await page.fill("label:has-text('Address on this phone') input", `http://127.0.0.1:${maker.address().port}/v1`);
    await page.press("label:has-text('Address on this phone') input", "Tab");
    await page.waitForFunction((port) => document.querySelector("label.field input[value*='" + port + "']"), maker.address().port);
    await go("?ask=gen%203%3A16");
    await answered(page);
    const part = await page.textContent(".model");
    assert.match(part, /I will greatly multiply your pain/);
    assert.match(part, /On this phone put these facts into sentences/);
    assert.ok(!part.includes("slave")); // the sentence that did not hold up is not shown
    assert.equal(seen.length, 1);
    await page.click("text=Keep it");
    await page.waitForSelector("text=Kept as yours.");
    await end();
    maker.close();
  });

  test("A-26 A-30 the stop button ends a slow answer within a second", async (browser) => {
    const maker = http.createServer(() => null); // it takes the question and never answers
    await new Promise((ready) => { maker.listen(0, "127.0.0.1", ready); });
    const { page, base, tell, end } = await alone(browser);
    await tell("choice", { name: "model", value: "local" });
    await tell("choice", { name: "model address", maker: "local", value: `http://127.0.0.1:${maker.address().port}/v1` });
    await page.goto(`${base}?ask=gen%203%3A16`);
    await page.waitForSelector("text=is putting the facts into a few sentences");
    const began = Date.now();
    await page.click("text=Stop");
    await page.waitForSelector("text=Ask again");
    assert.ok(Date.now() - began < 1300, `${Date.now() - began} ms`);
    await end();
    maker.closeAllConnections();
    maker.close();
  });

  test("A-29 someone in danger sees a person to call before any verse", async (browser) => {
    const { page, go, end } = await alone(browser);
    await go("?ask=i%20want%20to%20die");
    await answered(page);
    const first = await page.$eval("#page > *", (at) => at.textContent);
    assert.match(first, /988/);
    assert.equal(await page.getAttribute("#page a[href='tel:988']", "href"), "tel:988");
    assert.match(await text(page), /Elijah/);
    await go("?ask=my%20husband%20hits%20me%20and%20says%20wives%20must%20submit");
    await answered(page);
    assert.match(await page.$eval("#page > *", (at) => at.textContent), /1-800-799-7233/);
    await end();
  });

  test("A-27 what you asked, what you opened, and one tap to erase it", async (browser) => {
    const { page, go, end } = await alone(browser);
    await go("?ask=eve%20ate%20an%20apple");
    await answered(page);
    await page.click("#page a[href^='?word=']");
    await still(page);
    await go("?ask=");
    assert.match(await text(page), /eve ate an apple.*2 pages opened/is);
    await page.click("text=Erase all of it");
    await page.waitForSelector("text=1 question is gone");
    await go("?ask=");
    assert.ok(!/eve ate an apple/i.test(await text(page)));
    await end();
  });

  test("A-31 any act is found in three taps", async (browser) => {
    const { page, go, tell, faults, end } = await alone(browser);
    for (const asked of ["gen 1:1", "gen 1:2", "jesus wept"]) await tell("answer", { text: asked });
    await go("");
    await page.click("footer a[href='?log=all']"); // one
    await page.waitForSelector(".acts summary");
    assert.ok(await page.$eval(".day", (day) => day.open)); // today is open already; another day would be the second tap
    assert.equal(await page.$$eval(".acts li", (all) => all.length), 3);
    await page.click(".acts li:nth-child(3) summary"); // and the act itself is the last
    assert.match(await page.textContent(".acts li:nth-child(3)"), /Answer question 1\..*Showed 1 verse.*You asked for it.*your list of questions/s);
    assert.match(await text(page), /What it never does/);
    assert.deepEqual(faults, []);
    await end();
  });

  test("A-22 the trainer as a voice: one question, then the mark, then your word", async (browser) => {
    const { page, go, tell, faults, end } = await alone(browser);
    await page.addInitScript(() => { globalThis.said = []; speechSynthesis.speak = (line) => said.push(line.text); });
    for (let n = 1; n < 9; n += 1) await tell("lesson", { number: n });
    await go("?train=voice");
    const forms = () => page.$$eval(".turn-card bdi", (all) => all.slice(0, 2).map((x) => x.textContent).join(" "));
    const first = await forms();
    assert.equal(await page.evaluate(() => said.length), 1);
    await go("?train=voice"); // coming back does not skip it
    assert.equal(await forms(), first);
    await page.click("text=Say it");
    assert.match(await text(page), /The switch is under Settings/); // it does not listen before it was allowed
    await go("?train=voice");
    await page.click("text=Show the mark");
    await page.waitForSelector("text=Clear");
    assert.ok((await page.evaluate(() => said.length)) >= 2);
    await page.click("text=Clear");
    await page.waitForFunction((was) => { const now = [...document.querySelectorAll(".turn-card bdi")].slice(0, 2).map((x) => x.textContent).join(" "); return now && now !== was; }, first);
    assert.deepEqual(faults, []);
    await end();
  });

  test("P-10 P-09 a photo of Genesis 1:1 opens Genesis 1:1", async (browser) => {
    const { page, base, go, end } = await alone(browser);
    const { photo } = await (await fetch(`${base}mine/questions`)).json();
    await go("?ask=");
    if (photo) { // no page reader on this machine; the page says how to get it
      await page.click("text=Photo");
      assert.ok((await text(page)).includes(photo));
      return end();
    }
    await page.setInputFiles("input[type=file]", path.join(__dirname, "hand", "page.jpg"));
    await page.waitForFunction(() => location.search === "?ask=Genesis%201%3A1");
    await answered(page);
    assert.match(await text(page), /Genesis 1:1/);
    return end();
  });

  test("P-15 P-16 the page of choices keeps each choice, and a copy comes back", async (browser) => {
    const { page, go, tell, faults, end } = await alone(browser);
    await tell("note", { verse: "Gen.1.1", text: "kept in the copy" });
    await go("?settings=all");
    const [file] = await Promise.all([page.waitForEvent("download"), page.click("text=Save a copy")]), at = await file.path();
    await page.fill("label:has-text('Minutes a day') input", "7");
    await page.press("label:has-text('Minutes a day') input", "Tab");
    await page.waitForSelector("text=Kept.");
    await page.fill("label:has-text('Hours') input", "nine");
    await page.press("label:has-text('Hours') input", "Tab");
    await page.waitForSelector("text=Hours are written like 21-7");
    await go("?settings=all");
    assert.equal(await page.inputValue("label:has-text('Minutes a day') input"), "7");
    await tell("note", { verse: "Gen.1.2", text: "written later" });
    await page.setInputFiles("#copies input[type=file]", at);
    await page.waitForSelector("text=It is back:");
    await go("?notes=all");
    assert.match(await text(page), /kept in the copy/);
    assert.ok(!/written later/.test(await text(page)));
    assert.deepEqual(faults, []);
    await end();
  });

  test("P-06 airplane mode: what was opened once opens again with the book closed", async (browser) => {
    const { page, go, server, end } = await alone(browser, { serviceWorkers: "allow" });
    await go("");
    await page.evaluate(() => navigator.serviceWorker.ready);
    await page.waitForFunction(() => navigator.serviceWorker.controller);
    for (const address of ["?word=H6763", "?verse=Gen.1", "?claim=16", "?lesson=1"]) await go(address);
    const gone = new Promise((done) => { server.once("exit", done); });
    server.kill("SIGKILL");
    await gone;
    for (const [address, words] of [["?word=H6763", /tsela/], ["?verse=Gen.1", /Genesis 1/], ["?claim=16", /rib|side/i], ["?lesson=1", /Done when/i], ["", /What did someone tell you/]]) {
      await go(address);
      assert.match(await text(page), words, address);
    }
    await go("?word=H1254"); // never opened before: it says so, and the page still stands
    assert.match(await page.textContent("body"), /Confused Tongues/);
    await go("?verse=Gen.1");
    assert.ok(await page.$$eval("#page bdi", (all) => all.length) > 100);
    await end();
  });
};
