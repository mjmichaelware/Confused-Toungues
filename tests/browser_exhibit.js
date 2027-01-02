// The exhibits as a visitor meets them: what moves under the finger, what opens, and the plain table behind each picture.
const assert = require("node:assert/strict");

module.exports = ({ test, open, still }) => {
  const texts = (page, at) => page.$$eval(at, (all) => all.map((el) => el.textContent.trim().replace(/\s+/g, " ")));
  const text = async (page, at) => (await texts(page, at))[0];
  const slide = (page, to) => page.$eval(".exhibit-part input[type=range]", (el, value) => { el.value = value; el.dispatchEvent(new Event("input", { bubbles: true })); }, String(to));
  const clean = (page) => assert.deepEqual(page.faults, []);

  test("E-01 each of the 41 sides opens its verse", async (browser) => {
    const page = await open(browser, "?exhibit=tsela"), to = await page.$$eval(".uses a[href^='?verse=']", (all) => all.map((a) => a.getAttribute("href")));
    assert.equal(to.length, 41);
    await page.click(`.uses a[href="${to[40]}"]`);
    await page.waitForSelector(".one.chosen");
    clean(page);
  });

  test("E-02 the three stand in a triangle, with threads between the same words", async (browser) => {
    const page = await open(browser, "?exhibit=longing", { viewport: { width: 1280, height: 900 } });
    await page.waitForFunction(() => document.querySelectorAll(".laid svg path").length === 4); // three pairs share longing, one pair shares ruling
    const [a, b, c] = await page.$$eval(".passage", (all) => all.map((el) => { const r = el.getBoundingClientRect(); return [r.left + r.width / 2, r.top]; }));
    assert.ok(Math.abs(a[1] - b[1]) < 2 && c[1] > a[1] && c[0] > a[0] && c[0] < b[0], JSON.stringify([a, b, c]));
    clean(page);
  });

  test("E-07 the color turns with the sense, and a line of its own says so without color", async (browser) => {
    const page = await open(browser, "?exhibit=ruach"), looks = await page.$$eval(".turned-into p .sense", (all) => all.map((el) => { const s = getComputedStyle(el); return `${s.color} ${s.borderBottomStyle}`; }));
    assert.equal(new Set(looks).size, 3);
    assert.ok((await texts(page, ".turned-into dd")).every((line) => line.length > 40));
  });

  test("E-11 two changed letters in each pair, and it all reads with no voice", async (browser) => {
    const page = await open(browser, "?exhibit=pun");
    assert.deepEqual(await page.$$eval(".letter-pair", (all) => all.map((el) => el.querySelectorAll(".changed").length)), [2, 2]);
    assert.ok((await texts(page, ".spelled .sound")).every(Boolean));
    assert.ok(await page.$$eval(".letter-pair button", (all) => all.every((b) => b.hidden || b.textContent)));
  });

  test("E-12 the seam between the chapters can be seen", async (browser) => {
    const page = await open(browser, "?exhibit=arum"), seam = await page.$eval(".seam", (el) => ({ wide: el.getBoundingClientRect().width, line: getComputedStyle(el).borderInlineStartStyle, before: el.previousElementSibling.textContent, after: el.nextElementSibling.textContent }));
    assert.ok(seam.wide > 20 && seam.line === "dashed" && seam.before && seam.after);
  });

  test("E-14 the slider says where both numbers are right", async (browser) => {
    const page = await open(browser, "?exhibit=sea");
    for (const [width, both] of [[9.5, true], [9.6, true], [9.7, true], [9.72, false], [10, false], [10.5, false]]) {
      await slide(page, width);
      assert.equal((await text(page, ".bowl-host .head")).includes("Both are as written"), both, String(width));
    }
    const [all, overlap] = await page.$$eval(".range b", (bars) => bars.map((b) => b.getBoundingClientRect().width));
    assert.ok(Math.abs(overlap / all - 0.208) < 0.01, `${overlap / all}`); // 9.5 to 9.708 of 9.5 to 10.5
  });

  test("E-15 what differs has a broken line", async (browser) => {
    const page = await open(browser, "?exhibit=throne"), lines = await page.$$eval(".matched .pair-row:not(.heads)", (all) => all.map((el) => [el.classList.contains("same"), getComputedStyle(el, "::after").borderTopStyle]));
    assert.ok(lines.length > 8 && lines.every(([same, style]) => style === (same ? "solid" : "dashed")), JSON.stringify(lines));
  });

  test("E-17 both cities on one sheet, at one scale", async (browser) => {
    const page = await open(browser, "?exhibit=reed"), [large, small, glass] = await page.$$eval(".cities rect", (all) => all.map((r) => Number(r.getAttribute("width"))));
    assert.ok(Math.abs(large / small / (2220 / 2.34) - 1) < 0.02, `${large / small}`);
    assert.ok(Math.abs(glass / small - 250) < 1e-6);
  });

  test("E-18 first the sound, then the sight", async (browser) => {
    const page = await open(browser, "?exhibit=lamb"), seen = () => page.$$eval(".passage", (all) => all.map((el) => !el.hidden));
    assert.deepEqual(await seen(), [true, false]);
    await page.click(".turns > button");
    assert.deepEqual(await seen(), [true, true]);
    clean(page);
  });

  test("E-21 the stroke grows and the word changes", async (browser) => {
    const page = await open(browser, "?exhibit=lion"), tall = () => page.$eval(".one-letter path", (el) => el.getBBox().height);
    const short = [await tall(), await text(page, ".by-hand .head")];
    await slide(page, 100);
    const long = [await tall(), await text(page, ".by-hand .head")];
    assert.ok(long[0] > short[0] * 1.8 && /lion/.test(short[1]) && /dug/.test(long[1]), JSON.stringify([short, long]));
  });

  test("E-22 the letter lifts, and the name under it is Moses", async (browser) => {
    const page = await open(browser, "?exhibit=nun"), top = () => page.$eval(".big-word .moving", (el) => el.getBoundingClientRect().top);
    await slide(page, 0);
    const low = await top();
    assert.match(await text(page, ".by-hand .head"), /Manasseh/);
    await slide(page, 50);
    assert.ok(await top() < low - 20);
    await slide(page, 100);
    assert.match(await text(page, ".by-hand .head"), /Moses/);
    assert.equal(await page.$eval(".big-word .moving", (el) => getComputedStyle(el).opacity !== "1" || el.style.opacity === "0"), true);
  });

  test("E-23 the one who moved David stands out", async (browser) => {
    const page = await open(browser, "?exhibit=census"), size = (at) => page.$eval(at, (el) => parseFloat(getComputedStyle(el).fontSize));
    assert.ok(await size(".acts bdi") > await size(".one:not(.acts) bdi"));
    assert.match((await texts(page, ".acts")).join(" "), /anger.*adversary/);
  });

  test("E-26 each touch opens one more cut, down to the smallest", async (browser) => {
    const page = await open(browser, "?exhibit=accents"), parts = () => page.$eval(".fold", (el) => el.querySelectorAll(".whole").length), cut = ".fold-host button:not(.quiet)", words = await page.$eval(".fold", (el) => el.querySelectorAll(".one").length);
    const seen = [await parts()];
    while (!(await page.$eval(cut, (el) => el.disabled))) { await page.click(cut); seen.push(await parts()); }
    assert.ok(seen[0] === 1 && seen[1] === 2 && seen.every((n, i) => !i || n > seen[i - 1]), String(seen));
    assert.equal(seen.at(-1), words);
    assert.equal(await page.$eval(".fold", (el) => el.querySelectorAll(".one").length), words); // no word is lost on the way
  });

  test("E-27 luck stands beside what was counted", async (browser) => {
    const page = await open(browser, "?exhibit=mirrors"), rows = await page.$$eval(".beside-luck .track", (all) => all.map((el) => [el.querySelector("b").getBoundingClientRect().right, el.querySelector("i").getBoundingClientRect().left]));
    assert.ok(rows.length === 2 && rows[0][0] > rows[0][1] && rows[1][0] < rows[1][1], JSON.stringify(rows));
    assert.ok((await texts(page, ".beside-luck p")).every((line) => /in the text.*by luck/.test(line)));
  });

  test("E-28 a lost word opens its river", async (browser) => {
    const page = await open(browser, "?exhibit=lost");
    await page.click(".lost-words a");
    await page.waitForSelector(".river svg, svg.river, .streams svg, main svg");
    assert.match(page.url(), /\?river=H\d+/);
    clean(page);
  });

  test("E-29 no count of comments, likes or shares anywhere", async (browser) => {
    const page = await open(browser, "?exhibit=week");
    assert.equal((await page.$$(".seven-days li")).length, 7);
    assert.doesNotMatch(await text(page, "#page"), /\b(comment|like|share|view)s\b/i);
  });

  test("E-30 29 exhibits in one frame, each with its table, none wider than a small phone", async (browser) => {
    const page = await open(browser, "?exhibit=all", { viewport: { width: 320, height: 640 }, reducedMotion: "reduce" }), all = await page.$$eval(".exhibits a", (links) => links.map((a) => a.getAttribute("href")));
    assert.equal(all.length, 29);
    for (const address of all) {
      await page.click(`.exhibits a[href="${address}"]`);
      await page.waitForFunction((to) => location.search === to, address);
      await still(page);
      const found = await page.evaluate(() => ({ wide: document.documentElement.scrollWidth - innerWidth, heads: document.querySelectorAll("h1").length, not: document.body.textContent.includes("What this does not say"), source: Boolean(document.querySelector("#page p.label.small")?.textContent) }));
      assert.ok(found.wide <= 0 && found.heads === 1 && found.not && found.source, `${address} ${JSON.stringify(found)}`);
      for (const button of await page.$$(".exhibit-part .behind > button, .exhibit-part .behind > .row button, .exhibit-part .behind > p button")) {
        if (!/table/.test(await button.textContent())) continue;
        await button.click();
        await page.waitForSelector(".exhibit-part table td");
        assert.ok(await page.evaluate(() => document.documentElement.scrollWidth <= innerWidth), `${address} table`);
      }
      await page.goBack();
      await page.waitForSelector(".exhibits");
    }
    clean(page);
  });
};
