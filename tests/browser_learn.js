// Lessons and practice in a real browser.
const assert = require("node:assert/strict");

module.exports = ({ test, open, still }) => {
  const at = (page) => page.evaluate(() => location.search);

  test("T-28 a lesson is one page: rule, look, contrast, try, done", async (browser) => {
    const page = await open(browser, "?lesson=1");
    const heads = await page.$$eval("h2", (all) => all.map((h) => h.textContent));
    assert.deepEqual(heads, ["Rule", "Look", "Contrast", "Try", "Practice", "Done when"]);
    const size = await page.evaluate(() => { const px = (x) => parseFloat(getComputedStyle(x).fontSize); return [px(document.querySelector(".form bdi")), px(document.querySelector(".pole bdi")), px(document.querySelector("main p"))]; });
    assert.ok(size[0] >= size[2] * 1.2 && size[1] >= size[2] * 1.2, `Hebrew ${size[0]} and ${size[1]}, English ${size[2]}`);
    const light = await page.evaluate(() => { // how far text stands out from the page, for reading in the sun
      const shade = (c) => { const [r, g, b] = c.match(/\d+/g).slice(0, 3).map((v) => { const x = v / 255; return x <= .03928 ? x / 12.92 : ((x + .055) / 1.055) ** 2.4; }); return .2126 * r + .7152 * g + .0722 * b; };
      const ground = shade(getComputedStyle(document.body).backgroundColor);
      return [...document.querySelectorAll("main *")].filter((x) => x.childNodes.length && [...x.childNodes].some((n) => n.nodeType === 3 && n.data.trim())).map((x) => (shade(getComputedStyle(x).color) + .05) / (ground + .05));
    });
    assert.ok(Math.min(...light) >= 7, `least contrast ${Math.min(...light).toFixed(1)}`);
    await page.click("text=I am done with this lesson");
    await page.click("text=Go on to lesson 2");
    await page.waitForFunction(() => /Lesson 2 of 55/.test(document.body.textContent));
    assert.deepEqual(page.faults, []);
  });

  test("T-28 from lesson 1 to reading Genesis 1:1, with nothing in the way", async (browser) => {
    const page = await open(browser, "?lesson=1");
    for (let n = 1; n <= 10; n++) {
      await page.waitForFunction((want) => new RegExp(`Lesson ${want} of 55`).test(document.body.textContent), n);
      await still(page);
      const links = await page.$$eval("main a[href^='?train='], main a[href^='?read=']", (all) => all.map((a) => a.getAttribute("href")));
      for (const link of new Set(links)) { // every exercise of the lesson opens and asks something
        const other = await page.context().newPage(), faults = [];
        other.on("pageerror", (err) => faults.push(String(err)));
        await other.goto(new URL(link, page.url()).href);
        await still(other);
        assert.ok(await other.$("main button"), link);
        assert.equal(await other.$(".problem"), null, link);
        assert.deepEqual(faults, [], link);
        await other.close();
      }
      await page.click("text=I am done with this lesson");
      if (n < 10) await page.click(`text=Go on to lesson ${n + 1}`);
    }
    await page.click("main a[href='?read=Gen.1.1']");
    await page.waitForSelector(".halves");
    await page.click("text=I have read it");
    await page.click("text=Back to today");
    await page.waitForFunction(() => /done 10 of 55 lessons/.test(document.body.textContent));
  });

  test("T-27 one question, one field, one thumb", async (browser) => {
    const page = await open(browser, "?train=pairs&lesson=4", { viewport: { width: 360, height: 640 }, hasTouch: true });
    const count = async (what) => (await page.$$(`main ${what}`)).length;
    assert.deepEqual([await count("h1"), await count("textarea"), await count("button")], [1, 1, 1]);
    const low = await page.$eval(".choices", (x) => x.getBoundingClientRect().bottom);
    assert.ok(low <= 640, `the button ends at ${low}`);
    const mark = async () => page.textContent("h1");
    assert.equal(await mark(), "What tells them apart?");
    await page.fill("textarea", "<b>the last letter</b>");
    await page.tap(".choices button");
    await page.waitForSelector(".passage");
    assert.ok((await page.textContent("main")).includes("<b>the last letter</b>"));
    assert.ok(!(await page.textContent("main")).includes("null"));
    const small = await page.$$eval("main button", (all) => all.filter((b) => b.getBoundingClientRect().height < 44 || b.getBoundingClientRect().width < 44).length);
    assert.equal(small, 0);
    for (let i = 2; i <= 12; i++) {
      await page.tap(".choices button >> nth=0");
      await page.waitForFunction((n) => document.querySelector("main .label")?.textContent === `${n} of 12`, i);
      await page.tap(".choices button");
      await page.waitForSelector(".passage");
    }
    await page.tap(".choices button >> nth=1");
    await page.waitForFunction(() => /That is all for now/.test(document.body.textContent));
    assert.deepEqual(page.faults, []);
  });

  test("T-05 the scribe's own strokes are the same, and nothing is called wrong", async (browser) => {
    const page = await open(browser, "?train=draw&letters=ד");
    const found = await page.evaluate(async () => {
      const { STROKES, scribe, different } = await import("./js/stroke.js"), out = { same: [], turned: [], order: [], shapes: Object.keys(STROKES).length, words: [] };
      const shaken = (lines) => lines.map((s) => s.map(([x, y], i) => [x * 2.3 + 40 + (i % 2), y * 2.3 - 15 - (i % 2)])); // larger, elsewhere, a little unsteady
      for (const letter of Object.keys(STROKES)) {
        const model = scribe(letter), same = different(shaken(model), letter), turned = different(model.map((s) => [...s].reverse()), letter);
        if (same.length) out.same.push([letter, same]);
        if (!turned.some((x) => x.includes("other way"))) out.turned.push(letter);
        if (model.length > 1 && !different([...model].reverse(), letter).some((x) => x.includes("another order"))) out.order.push(letter);
        out.words.push(...same, ...turned, ...different([[[0, 0], [100, 100]], [[3, 3], [8, 90]], [[50, 0], [50, 9]]], letter));
      }
      return out;
    });
    assert.deepEqual([found.same, found.turned, found.order, found.shapes], [[], [], [], 27]);
    assert.ok(!found.words.some((x) => /wrong|mistake|bad|incorrect/i.test(x)));
    const box = await (await page.$(".pad")).boundingBox(), spot = (x, y) => [box.x + ((x + 5) / 110) * box.width, box.y + ((y + 14) / 128) * box.height];
    for (const [from, to] of [[[18, 24], [86, 24]], [[74, 24], [74, 80]]]) {
      await page.mouse.move(...spot(...from));
      await page.mouse.down();
      await page.mouse.move(...spot(...to), { steps: 12 });
      await page.mouse.up();
    }
    await page.click("text=Lay over");
    assert.match(await page.textContent("[role=status]"), /The two run the same way/);
  });

  test("T-04 dalet or resh, in three faces", async (browser) => {
    const page = await open(browser, `?train=letters&pair=${encodeURIComponent("דר")}`), faces = new Set();
    for (let i = 0; i < 6; i++) {
      faces.add(await page.$eval(".one-word bdi", (x) => getComputedStyle(x).fontFamily));
      const shown = await page.textContent(".one-word bdi");
      await page.click(".choices button >> nth=0");
      const lit = await page.$$eval(".lit", (all) => all.map((x) => x.textContent[0]));
      assert.deepEqual(lit, ["ד", "ר"]);
      assert.match(await page.textContent("h1"), /That is the one|This one was/);
      assert.ok(shown.includes("ד") || shown.includes("ר"));
      await page.click("text=Go on");
    }
    assert.equal(faces.size, 3);
  });

  test("T-12 T-15 T-16 T-20 a verse in halves, with the help you chose", async (browser) => {
    const page = await open(browser, "?read=Gen.1.1"), lines = () => page.$$eval(".halves .line", (all) => all.length);
    assert.equal(await lines(), 2);
    await page.click("text=Quarters");
    assert.equal(await lines(), 4);
    await page.click("text=Letters only");
    assert.ok((await page.$$eval(".word bdi", (all) => all.map((x) => x.textContent))).every((w) => /^[א-ת]+$/.test(w)));
    await page.click(".word >> nth=1");
    assert.match(await page.textContent(".told"), /bara, he created/);
    await page.click("text=Verbs");
    await page.click("text=Show me");
    assert.deepEqual(await page.$$eval(".word.chosen", (all) => all.map((x) => x.textContent)), ["ברא"]);
    assert.match(await page.textContent(".told"), /The second half has no verb of its own/);
    await page.goto(new URL("?learn=today", page.url()).href);
    await still(page);
    await page.click("text=Meanings under the words");
    await page.waitForTimeout(150);
    await page.goto(new URL("?read=Gen.1.3", page.url()).href);
    await still(page);
    assert.deepEqual([await page.$(".means"), Boolean(await page.$(".word .sound"))], [null, true]);
    await page.goto(new URL("?learn=today", page.url()).href);
    await still(page);
    await page.click("text=Meanings under the words");
  });

  test("T-18 T-19 with no voice the spelling does the work, and listening asks first", async (browser) => {
    const page = await open(browser, "?read=Gen.1.1");
    await page.click("text=Hear it");
    await page.waitForFunction(() => /bereshit bara elohim|modern Israeli/.test(document.querySelector(".told").textContent));
    await page.click("text=Say it");
    await page.waitForFunction(() => /sending the sound to the company/.test(document.querySelector(".told").textContent));
    assert.ok(await page.$("text=Turn it on"));
  });

  test("T-22 T-25 the side you do not hold, and a note that stays yours", async (browser) => {
    const page = await open(browser, "?read=Ps.23.1");
    await page.fill("textarea", "<i>No is.</i>");
    await page.click("text=Keep it");
    await page.waitForSelector(".notes li");
    assert.match(await page.textContent(".notes"), /<i>No is\.<\/i>Yours, /);
    await page.goto(new URL("?notes=all", page.url()).href);
    await still(page);
    assert.match(await page.textContent(".notes"), /Ps 23:1/);
    await page.goto(new URL("?train=claims", page.url()).href);
    await still(page);
    await page.click("text=I have answered");
    await page.waitForSelector(".side-button");
    const [first, second] = await page.$$eval(".side-button", (all) => all.map((x) => x.textContent));
    await page.click(".side-button >> nth=0");
    const left = await page.textContent("main");
    assert.ok(left.includes(second) && !left.includes(first));
    assert.equal(await at(page), "?train=claims");
  });
};
