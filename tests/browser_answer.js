// The answer desk in a real browser.
const assert = require("node:assert/strict");

module.exports = ({ test, open, still }) => {
  test("C-015 a claim is answered in two taps, and the keyboard is out of the way", async (browser) => {
    const page = await open(browser, "", { hasTouch: true });
    await page.fill("header input", "eve ate an apple");
    await page.press("header input", "Enter"); // the first tap
    await page.tap('#page a[href="?claim=20"]'); // the second
    await page.waitForFunction(() => /claim=20/.test(location.search) && document.querySelector(".aloud"));
    await still(page);
    assert.notEqual(await page.evaluate(() => document.activeElement.tagName), "INPUT");
    const heads = await page.$$eval("h2", (all) => all.map((h) => h.textContent)), order = ["The word", "What the words say", "What they do not say", "Say it aloud"].map((h) => heads.findIndex((x) => x.startsWith(h)));
    assert.ok(order.every((at, i) => at >= 0 && (i === 0 || at > order[i - 1])), heads.join(", "));
    assert.ok(await page.$(".passage a[href^='?verse=Gen.3']"));
    assert.ok(await page.$(".one.chosen"));
    assert.deepEqual(page.faults, []);
  });

  test("C-011 a claim nobody checked says so, and so does a proposed one", async (browser) => {
    const page = await open(browser, "?ask=john%2011%3A35%20jesus%20wept%20because%20he%20was%20sad");
    assert.match(await page.textContent(".mark"), /Nobody has checked this one/);
    assert.match(await page.textContent(".answer"), /does not mean that nobody argues/);
    assert.equal(await page.$("text=Make a picture to send"), null);
    await page.route("**/mine/answer", (route) => route.fulfill({ status: 404, json: {} })); // where no agent runs, the facts still come
    await page.route("**/ask?*", async (route) => { const came = await route.fetch(), body = await came.json(); await route.fulfill({ json: { ...body, state: "proposed", says: "It is used once." } }); });
    await page.goto(page.url());
    await still(page);
    assert.match(await page.textContent(".mark"), /Proposed\. It waits for your yes/);
  });

  test("C-016 no card without its reference", async (browser) => {
    const page = await open(browser, "?claim=16");
    await page.click("text=Make a picture to send");
    await page.waitForSelector(".card img");
    assert.match(await page.getAttribute(".card img", "alt"), /^Genesis 2:21: And the LORD God/);
    assert.deepEqual(await page.evaluate(() => { const i = document.querySelector(".card img"); return [i.naturalWidth, i.naturalHeight]; }), [1080, 1350]);
    assert.match(await page.getAttribute(".card a", "download"), /^Genesis-2-21\.png$/);
    const made = await page.evaluate(async () => {
      const { parts, draw } = await import("./js/share.js"), out = { bad: [], small: [] }, sections = await (await fetch("data/claims.json")).json();
      const pen = Object.assign(document.createElement("canvas"), { width: 1080, height: 1350 }).getContext("2d");
      await document.fonts.ready;
      for (const [n] of sections.flatMap(([, rows]) => rows)) {
        const written = [], card = parts(await (await fetch(`data/claim/${n}.json`)).json()), real = pen.fillText.bind(pen);
        pen.fillText = (line, x, y) => { written.push(line); if (y > 1350 - 60 || y < 60) out.bad.push([n, "off the card"]); real(line, x, y); };
        const size = draw(card, pen);
        delete pen.fillText;
        if (!written.some((line) => line.startsWith(card.title))) out.bad.push([n, card.title]);
        if (size < 0.5) out.small.push([n, size]);
      }
      try { parts({ verses: [], words: [], aloud: "" }); out.bad.push("made without a verse"); } catch { /* as it should */ }
      return out;
    });
    assert.deepEqual(made, { bad: [], small: [] });
    assert.deepEqual(page.faults, []);
  });

  test("all 355 answers open, and none is wider than a small phone", async (browser) => {
    const page = await open(browser, "?claim=all", { viewport: { width: 320, height: 700 } });
    const all = await page.$$eval(".claims a", (links) => links.map((a) => a.getAttribute("href")));
    assert.equal(all.length, 355);
    const bad = await page.evaluate(async (list) => {
      const { open: show } = await import("./js/router.js"), out = [];
      for (const address of list) {
        await show(address);
        const text = document.getElementById("page").textContent;
        if (document.querySelector(".problem") || !document.querySelector(".aloud") || /undefined|NaN|[{}]|\[object/.test(text)) out.push([address, text.slice(0, 80)]);
        if (document.documentElement.scrollWidth > innerWidth) out.push([address, "too wide", document.documentElement.scrollWidth]);
      }
      return out;
    }, all);
    assert.deepEqual(bad, []);
    assert.deepEqual(page.faults, []);
  });

  test("an answer is readable with scripts off", async (browser) => {
    for (const [address, words] of [["?claim=16", ["Genesis 2:21", "tsela", "Does not say", "Say it"]], ["?ask=jesus%20wept", ["Nobody has checked"]], ["?claim=all", ["Eve ate an apple"]], ["?find=eve%20ate%20an%20apple", ["Eve ate an apple"]]]) {
      const page = await open(browser, address, { javaScriptEnabled: false }), text = await page.textContent("#page");
      for (const word of words) assert.ok(text.includes(word), `${address} does not show ${word}`);
      await page.context().close();
    }
  });
};
