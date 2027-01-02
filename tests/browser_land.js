// The land, the river, the bridge, the visions, and the rules every page of the public site keeps.
const assert = require("node:assert/strict");

module.exports = ({ test, open, still }) => {
  const settled = (page) => page.waitForSelector(".hidden-share");
  const ask = (page, run, ...rest) => page.evaluate(`(${run})(document.querySelector(".stage").picture, ...${JSON.stringify(rest)})`);
  const rested = (page) => page.evaluate(() => new Promise((done) => { const look = () => { const now = JSON.stringify(document.querySelector(".stage").picture.view.kept()); setTimeout(() => (JSON.stringify(document.querySelector(".stage").picture.view.kept()) === now ? done() : look()), 260); }; look(); }));
  const EVERY = ["", "?word=H2617", "?verse=Gen.1.1", "?verse=Gen.1", "?chapter=Gen.1", "?claim=16", "?claim=all", "?ask=", "?find=hesed", "?lesson=1", "?lesson=all", "?map=all", "?bridge=Gen.3.16-Gen.4.7", "?bridge=", "?visions=Ezek.1-Rev.4", "?visions=all", "?river=H2617", "how.html", "help.html"];

  test("V-01 words stand out from the page at least 7 to 1, in both lights", async (browser) => {
    const page = await open(browser, "");
    for (const light of ["dark", "paper"]) {
      const found = await page.evaluate((chosen) => {
        document.documentElement.dataset.light = chosen;
        const look = getComputedStyle(document.documentElement), one = (name) => { const n = parseInt(look.getPropertyValue(`--${name}`).trim().slice(1), 16), part = (k) => { const c = ((n >> k) & 255) / 255; return c <= 0.03928 ? c / 12.92 : ((c + 0.055) / 1.055) ** 2.4; }; return 0.2126 * part(16) + 0.7152 * part(8) + 0.0722 * part(0); };
        const against = (a, b) => (Math.max(a, b) + 0.05) / (Math.min(a, b) + 0.05);
        return ["paper", "quiet", "chosen", "greek-ink", "luck-ink"].flatMap((ink) => ["ground", "raised"].map((under) => [ink, under, against(one(ink), one(under))]));
      }, light);
      for (const [ink, under, times] of found) assert.ok(times >= 7, `${light}: ${ink} on ${under} is ${times.toFixed(1)} to 1`);
    }
  });

  test("V-02 every vowel of Ezekiel 1:4 is whole", async (browser) => {
    const page = await open(browser, "?verse=Ezek.1.4");
    await page.evaluate(() => document.fonts.ready);
    const cut = await page.$$eval("main .line .one bdi[lang=he]", (all) => all.map((el) => {
      const look = getComputedStyle(el), pen = document.createElement("canvas").getContext("2d"), size = parseFloat(look.fontSize);
      pen.font = `${look.fontWeight} ${size}px Ruhl`;
      const ink = pen.measureText(el.textContent), tall = parseFloat(look.lineHeight), base = (tall + ink.fontBoundingBoxAscent - ink.fontBoundingBoxDescent) / 2;
      return [el.textContent, base - ink.actualBoundingBoxAscent, tall - base - ink.actualBoundingBoxDescent, document.fonts.check(pen.font, el.textContent)];
    }));
    assert.ok(cut.length > 15);
    for (const [word, over, under, here] of cut) assert.ok(over >= 0 && under >= 0 && here, `${word}: ${over} over, ${under} under`);
  });

  test("V-08 the map moves and zooms, and its own work for a frame is short", async (browser) => {
    const page = await open(browser, "?map=all");
    await settled(page);
    await ask(page, (p) => { p.view.zoom(8, 60, 200); });
    await rested(page);
    await page.waitForTimeout(400);
    const spent = await ask(page, async (p) => {
      const out = [], real = requestAnimationFrame;
      globalThis.requestAnimationFrame = (run) => real((now) => { const start = performance.now(); run(now); out.push(performance.now() - start); });
      for (let k = 0; k < 60; k += 1) { p.view.slide(k % 2 ? 9 : -7, 5); await new Promise((next) => { real(next); }); }
      globalThis.requestAnimationFrame = real;
      return out.sort((a, b) => a - b);
    });
    assert.ok(spent.length >= 30 && spent[Math.floor(spent.length * 0.9)] < 12, `${spent[Math.floor(spent.length * 0.9)]} ms`); // of the 20 that fifty a second allow
    const box = await page.locator(".dots").boundingBox(), before = await ask(page, (p) => p.view.kept());
    await page.mouse.move(box.x + 150, box.y + 150);
    await page.mouse.down();
    await page.mouse.move(box.x + 100, box.y + 120, { steps: 4 });
    await page.mouse.up();
    const after = await ask(page, (p) => p.view.kept());
    assert.ok(Math.abs((after.x - before.x) * before.by - 50) < 1 && Math.abs((after.y - before.y) * before.by - 30) < 1);
    assert.deepEqual(page.faults, []);
  });

  test("V-09 only what is on the screen is asked for, under 2 MB for a minute of use", async (browser) => {
    const page = await open(browser, ""), asked = [];
    page.on("response", async (r) => { if (r.url().includes("/data/map/")) asked.push([new URL(r.url()).pathname, Number(r.headers()["content-length"]), r.status()]); });
    await page.goto(new URL("?map=all", page.url()).href);
    await settled(page);
    const first = asked.length;
    assert.ok(first <= 2, `${first} pieces for the whole map`);
    for (const [times, x, y] of [[6, 40, 200], [5, 180, 200], [0.2, 100, 100], [9, 250, 300], [0.02, 0, 0], [20, 20, 120], [20, 200, 200]]) { await ask(page, (p, t, a, b) => { p.view.zoom(t, a, b); }, times, x, y); await rested(page); await page.waitForTimeout(250); }
    assert.ok(asked.every(([, bytes, status]) => status === 200 && bytes > 0), "a piece was asked for that holds nothing");
    assert.equal(new Set(asked.map(([name]) => name)).size, asked.length, "a piece was asked for twice");
    assert.ok(asked.reduce((sum, [, bytes]) => sum + bytes, 0) < 2e6);
  });

  test("V-10 the chip and the hand draw the same picture", async (browser) => {
    const page = await open(browser, "?map=all", { deviceScaleFactor: 2.625 });
    await settled(page);
    const far = await page.evaluate(async () => {
      const { map } = await import(new URL("js/map/page.js", location.href).href), main = document.getElementById("page"), out = [];
      const grab = (p) => new Promise((done) => { p.set({}); requestAnimationFrame(() => { const from = p.host.querySelector(".dots"), to = document.createElement("canvas"); to.width = from.width; to.height = from.height; to.getContext("2d").drawImage(from, 0, 0); done(to.getContext("2d").getImageData(0, 0, to.width, to.height).data); }); });
      const both = [];
      for (const hand of [false, true]) { const el = await map({ hand }); main.append(el); both.push(el.querySelector(".stage").picture); }
      await Promise.all(both.map((p) => p.ready));
      for (const [times, x, y, mix] of [[1, 0, 0, [["original", 1]]], [30, 90, 170, [["original", 1]]], [12, 150, 220, [["original", 0.4], ["english", 0.6]]], [1, 0, 0, [["greek", 1]]]]) {
        for (const p of both) { p.view.zoom(1e-6); p.view.zoom(times, x, y); p.set({ mix }); } // from the whole map each time
        await new Promise((done) => { setTimeout(done, 900); });
        const [a, b] = [await grab(both[0]), await grab(both[1])];
        let off = 0, lit = 0;
        for (let i = 0; i < a.length; i += 4) { lit += a[i] > 20; off += Math.max(Math.abs(a[i] - b[i]), Math.abs(a[i + 1] - b[i + 1]), Math.abs(a[i + 2] - b[i + 2])) > 2; }
        out.push([both.map((p) => p.way), lit, off, a.length / 4]);
      }
      return out;
    });
    for (const [ways, lit, off, all] of far) {
      assert.deepEqual(ways, ["chip", "hand"]);
      assert.ok(lit > 100, `${lit} points are lit`);
      assert.ok(off < all * 0.0005, `${off} of ${all} points differ`);
    }
  });

  test("V-11 the empty half holds the words of the chosen pair", async (browser) => {
    const page = await open(browser, "?map=all");
    await settled(page);
    await ask(page, (p) => p.pick(150, 190));
    await page.waitForSelector(".beside b");
    const [note, square] = [await page.locator(".beside").boundingBox(), await page.locator(".dots").boundingBox()], corner = [note.x - square.x, note.y + note.height - square.y];
    assert.ok(corner[0] > corner[1], "the words reach over the line into the lights");
    assert.equal(await page.$$eval(".beside b", (all) => all.length), 2);
  });

  test("V-12 both sides always carry a name", async (browser) => {
    const page = await open(browser, "?map=all");
    await settled(page);
    const bare = await page.evaluate(async () => {
      const { places, marks } = await import(new URL("js/map/edges.js", location.href).href), { record } = await import(new URL("js/data.js", location.href).href);
      const at = places(await record("books"), (await record("maps")).gaps), out = [];
      for (let k = 0; k < 4000; k += 1) {
        const size = at.total * 0.0007 ** ((k % 97) / 96), from = ((k * 7919) % 1000) / 1000 * (at.total - size), found = marks(at, from, from + size, 326, (text) => text.length * 6.5);
        if (!found.length || found.some((m) => m.at - m.room / 2 < -60 || m.at > 386)) out.push([from, size]);
      }
      return [out, at.ref(0), at.ref(at.total - 1), at.ref(at.at("Acts.8.38")), at.ref(at.at("Ps.40.15"))];
    });
    assert.deepEqual(bare, [[], "Gen.1.1", "Rev.22.21", "Acts.8.38", "Ps.40.15"]);
  });

  test("V-13 a light opens both verses, their proof and their odds, and a verse is two taps away", async (browser) => {
    const page = await open(browser, "?map=all", { hasTouch: true, isMobile: true });
    await settled(page);
    for (const [x, y] of [[40, 60], [120, 200], [60, 280], [250, 290]]) {
      const box = await page.locator(".dots").boundingBox();
      await page.evaluate(() => document.querySelector(".about").replaceChildren());
      await page.touchscreen.tap(box.x + x, box.y + y);
      await page.waitForSelector(".pair");
      const text = await page.textContent(".pair");
      assert.match(text, /Strength \d+ bits\./);
      assert.match(text, /luck/i);
      assert.match(text, /public list/);
      assert.equal(await page.$$eval(".half-pair h3 a", (all) => all.length), 2);
      assert.ok(await page.$$eval(".half-pair .chosen, .pair .claims li", (all) => all.length) >= 1, text);
      await page.waitForTimeout(350);
    }
    const to = await page.getAttribute(".half-pair h3 a", "href");
    await page.tap(".half-pair h3 a");
    await still(page);
    assert.equal(new URL(page.url()).search, to);
    await page.goBack();
    await page.waitForSelector(".pair"); // the map is as it was left
    assert.deepEqual(page.faults, []);
  });

  test("V-14 what is not shown is always said", async (browser) => {
    const page = await open(browser, "?map=all");
    await settled(page);
    const all = await page.textContent(".hidden-share");
    assert.match(all, /^[\d,]+ lights here, from 36,032 links on the whole map\. Luck alone would make about 2,615 of them\. Not shown: 485,171,944 pairs/);
    await page.click("text=484");
    await page.waitForFunction(() => /weaker links/.test(document.querySelector(".hidden-share").textContent));
    const [, kept] = (await page.textContent(".hidden-share")).match(/from ([\d,]+) links/);
    assert.ok(Number(kept.replace(",", "")) <= 484);
    await ask(page, (p) => p.pick(80, 150));
    await page.waitForSelector(".pair");
    assert.ok(await page.isVisible(".hidden-share"));
  });

  test("V-15 the slider runs from language to language, and a lost link says so", async (browser) => {
    const page = await open(browser, "?map=Ps.35.4-Ps.40.15&in=english");
    await page.waitForSelector(".pair .lost");
    assert.match(await page.textContent(".lost"), /In English this link is gone/);
    assert.deepEqual(await ask(page, (p) => p.state.mix), [["english", 1]]);
    const seen = await ask(page, (p) => new Promise((done) => { // watched from inside, at every drawing, so that a busy machine misses nothing
      const held = new Set(), look = () => { held.add(p.state.mix.map(([name]) => name).join("+")); if (p.state.mix.length === 1 && p.state.mix[0][0] === "original") done([...held]); else requestAnimationFrame(look); };
      document.querySelector(".tongues button:first-child").click();
      look();
    }));
    assert.deepEqual(seen.filter((mix) => mix.includes("+")), ["latin+english", "greek+latin", "original+greek"]); // through the blends between them, one after the other
    await page.waitForFunction(() => document.querySelector(".slider input").value === "0");
    assert.ok(!page.url().includes("in="));
  });

  const onLand = { storageState: { cookies: [], origins: [] } };
  async function land(browser, address = "?map=all", settings = onLand) {
    const page = await open(browser, address, settings);
    await settled(page);
    await page.click("text=Land");
    await page.waitForSelector(".square.land");
    await page.waitForFunction(() => document.querySelector(".stage").picture.land);
    await page.waitForTimeout(600);
    return page;
  }

  test("V-16 the land is smooth hills an old chip can count, and a slow phone is offered the flat map", async (browser) => {
    const page = await land(browser);
    const found = await ask(page, (p) => {
      const m = p.mesh(), high = [];
      let peaks = 0, needles = 0;
      for (let k = 0; k < m.side * m.side; k += 1) high.push(m.one[4 * k] / 65535);
      for (let q = 1; q < m.side - 1; q += 1) for (let r = 1; r < m.side - 1; r += 1) { const k = q * m.side + r; if (high[k] > 0.5) { peaks += 1; needles += Math.max(high[k - 1], high[k + 1], high[k - m.side], high[k + m.side]) < high[k] * 0.5; } }
      return { points: m.side * m.side, most: Math.max(...high), peaks, needles, triangles: m.order.length / 3 };
    });
    assert.ok(found.points <= 65535 && found.most <= 1 && found.peaks > 200 && found.triangles < 65000, JSON.stringify(found));
    assert.equal(found.needles, 0);
    await page.evaluate(async () => { const { watch } = await import(new URL("js/land/choice.js", location.href).href); let said = 0; const slow = watch((n) => { said = n; }), fast = watch(() => { said = -1; }); for (let t = 0; t < 60; t += 1) { fast(1 + t * 16.7); slow(1 + t * 40); } globalThis.said = said; });
    assert.equal(await page.evaluate(() => globalThis.said), 25);
  });

  test("V-17 the land is paper under one lamp: no glare, and a dark floor", async (browser) => {
    const page = await land(browser, "?map=all", { ...onLand, deviceScaleFactor: 2 }), shot = (await page.locator(".square.land").screenshot()).toString("base64");
    const found = await page.evaluate(async (body) => {
      const img = new Image(); img.src = `data:image/png;base64,${body}`; await img.decode();
      const c = document.createElement("canvas"); c.width = img.width; c.height = img.height; const pen = c.getContext("2d"); pen.drawImage(img, 0, 0);
      const d = pen.getImageData(0, 0, c.width, c.height).data; let white = 0, lit = 0, floor = 0;
      for (let i = 0; i < d.length; i += 4) { const light = 0.21 * d[i] + 0.72 * d[i + 1] + 0.07 * d[i + 2]; white += light > 250; lit += light > 70; floor += light > 24 && light < 45; }
      return [white, lit, floor, d.length / 4];
    }, shot);
    assert.ok(found[0] === 0 && found[1] > found[3] * 0.01 && found[2] > found[3] * 0.08, found.join(" "));
  });

  test("V-18 the land turns within limits, and home is one act away", async (browser) => {
    const page = await land(browser), home = await ask(page, (p) => ({ ...p.eye.at }));
    const box = await page.locator(".square.land").boundingBox();
    for (const [dx, dy] of [[900, 0], [-2000, 300], [300, -900], [-90, 40]]) {
      await ask(page, (p, x, y) => p.eye.drag(x, y), dx, dy);
      const at = await ask(page, (p) => p.eye.at);
      assert.ok(Math.abs(at.turn) < Math.PI / 2 && at.tilt > 0.3 && at.tilt < Math.PI / 2, "never under the land, never upside down");
    }
    assert.ok(box.y >= 0 && box.y + box.height <= 844, "the land is in sight once it is chosen");
    await page.mouse.dblclick(box.x + 180, box.y + 60);
    await page.waitForTimeout(1200);
    const back = await ask(page, (p) => p.eye.at);
    assert.ok(Math.abs(back.turn - home.turn) < 1e-6 && Math.abs(back.tilt - home.tilt) < 1e-6);
  });

  test("V-19 flat first, and the choice is remembered", async (browser) => {
    const page = await open(browser, "?map=all");
    await settled(page);
    assert.ok(!(await page.$(".square.land")));
    await page.click("text=Land");
    await page.waitForSelector(".square.land");
    await page.goto(new URL("./", page.url()).href);
    await still(page);
    await page.evaluate(() => document.getElementById("land").scrollIntoView());
    await page.waitForSelector(".square.land");
    await page.click("text=Flat");
    await page.waitForSelector(".square:not(.land)");
    await page.reload();
    await page.evaluate(() => document.getElementById("land").scrollIntoView());
    await settled(page);
    assert.ok(!(await page.$(".square.land")));
    assert.deepEqual(page.faults, []);
  });

  for (const shape of ["Flat", "Land"]) {
    test(`V-20 a lost peak leaves a ring, and the ring opens its words: ${shape}`, async (browser) => {
      const page = shape === "Land" ? await land(browser) : await open(browser, "?map=all");
      await settled(page);
      const began = Date.now();
      await page.click(".tongues button:nth-child(2)");
      await page.waitForFunction(() => document.querySelector(".slider input").value === "1");
      assert.ok(Date.now() - began > 900, "too fast to see");
      await page.evaluate(() => document.querySelector(".stage").scrollIntoView({ block: "center" }));
      const ring = await ask(page, (p) => { const r = p.state.rings.find((x) => x.light > 0.9), [x, y] = p.spot(r.x, r.y), box = p.host.getBoundingClientRect(); return [p.state.rings.length, x + box.left, y + box.top]; });
      assert.ok(ring[0] >= 5 && ring[0] <= 14, `${ring[0]} rings`);
      await page.mouse.click(ring[1], ring[2]);
      await page.waitForSelector(".pair .lost");
      assert.match(await page.textContent(".lost"), /In Greek this link is gone/);
      await page.waitForFunction(() => document.querySelectorAll(".parted tbody tr td:first-child bdi").length >= 2);
      const rows = await page.$$eval(".parted tbody tr", (all) => all.map((tr) => [...tr.children].slice(1).map((td) => td.textContent)));
      assert.ok(rows.some(([a, b]) => a !== b), "no word came apart");
    });
  }

  test("V-21 chesed's river fits a phone, and no two names touch", async (browser) => {
    for (const address of ["?river=H2617", "?river=H2398+H5771+H6588", "?river=G40", "?river=H5315", "?river=H7307"]) {
      const page = await open(browser, address, { viewport: { width: 360, height: 780 } });
      assert.ok(await page.evaluate(() => document.documentElement.scrollWidth <= innerWidth), address);
      const names = await page.$$eval(".river .bar", (all) => all.map((g) => {
        const box = [...g.querySelectorAll("text")].filter((t) => t.textContent).map((t) => t.getBoundingClientRect());
        return { left: Math.min(...box.map((b) => b.left)), right: Math.max(...box.map((b) => b.right)), top: Math.min(...box.map((b) => b.top)) + 4, bottom: Math.max(...box.map((b) => b.bottom)) - 4, text: g.textContent };
      }));
      for (const a of names) {
        assert.ok(a.right <= 361 && a.left >= 0, `${a.text} leaves the page`);
        for (const b of names) assert.ok(a === b || a.right <= b.left || b.right <= a.left || a.bottom <= b.top || b.bottom <= a.top, `${address}: ${a.text} touches ${b.text}`);
      }
      await page.click(".river .b1");
      assert.ok(await page.$$eval(".stream.lit", (all) => all.length) >= 2);
      assert.deepEqual(page.faults, []);
      await page.context().close();
    }
  });

  test("V-22 threads run between the shared words, and a plain no is a whole page", async (browser) => {
    const page = await open(browser, "?bridge=Gen.3.16-Gen.4.7");
    await page.waitForSelector(".threads path");
    const ends = await page.evaluate(() => {
      const box = document.querySelector(".bridge").getBoundingClientRect(), lit = [...document.querySelectorAll(".bridge .chosen")].map((el) => el.getBoundingClientRect());
      const near = (at) => lit.findIndex((b) => at.x + box.left > b.left - 3 && at.x + box.left < b.right + 3 && Math.min(Math.abs(at.y + box.top - b.top), Math.abs(at.y + box.top - b.bottom)) < 5);
      return [...document.querySelectorAll(".threads path")].map((p) => [p.getPointAtLength(0), p.getPointAtLength(p.getTotalLength())].map(near));
    });
    assert.equal(ends.length, 2);
    assert.ok(ends.flat().every((k) => k >= 0), JSON.stringify(ends));
    assert.deepEqual((await page.$$eval(".bridge .chosen .sound", (all) => all.map((x) => x.textContent))).sort(), ["teshuqatekh", "teshuqato", "timshal", "yimshal"]);
    await page.goto(new URL("?bridge=Exod.20.5-Ezek.18.20", page.url()).href);
    await page.waitForSelector(".threads path");
    assert.equal(await page.$$eval(".bank", (all) => all.length), 3);
    await page.goto(new URL("?bridge=Esth.4.14-Lev.11.10", page.url()).href);
    await still(page);
    assert.match(await page.textContent("#page"), /Nothing holds these two together\..*Luck alone builds/s);
    assert.deepEqual([await page.$$eval(".bank", (all) => all.length), await page.$$eval(".threads path", (all) => all.length), await page.$$eval(".picker input", (all) => all.length)], [2, 0, 2]);
    assert.deepEqual(page.faults, []);
  });

  test("V-23 any two verses, by place or by their words", async (browser) => {
    const page = await open(browser, "?bridge="), began = Date.now();
    assert.deepEqual(await page.$$eval(".picker input", (all) => all.map((x) => x.getAttribute("aria-label"))), ["One verse", "The other verse"]);
    await page.fill(".picker .end:nth-child(1) input", "gen 3 16");
    await page.keyboard.press("Enter");
    await page.waitForFunction(() => document.querySelector(".picker input").value === "Genesis 3:16");
    await page.fill(".picker .end:nth-child(2) input", "sin lieth at the door");
    await page.keyboard.press("Tab");
    await page.click(".picker .found button:has-text('Genesis 4:7')");
    await page.click(".picker button[type=submit]");
    await page.waitForSelector(".bridge");
    assert.ok(page.url().endsWith("?bridge=Gen.3.16-Gen.4.7"));
    assert.ok(Date.now() - began < 20000);
  });

  test("V-24 Ezekiel beside John: two columns, threads for shared words, and no comment", async (browser) => {
    const page = await open(browser, "?visions=Ezek.1-Rev.4");
    const drawn = new Set();
    const joined = () => {
      const box = document.querySelector(".visions").getBoundingClientRect(), lit = [...document.querySelectorAll(".vision [data-word]")].map((el) => [el.dataset.word, el.getBoundingClientRect()]);
      const word = (at) => lit.find(([, b]) => Math.abs(at.x + box.left - (b.left + b.right) / 2) < b.width / 2 + 5 && Math.abs(at.y + box.top - (b.top + b.bottom) / 2) < 3)?.[0];
      return [...document.querySelectorAll(".threads path")].map((p) => [p.getPointAtLength(0), p.getPointAtLength(p.getTotalLength())].map(word).join());
    };
    for (let y = 0; y < 23000; y += 900) {
      await page.evaluate((to) => scrollTo(0, to), y);
      await page.waitForTimeout(90);
      for (const word of await page.evaluate(joined)) drawn.add(word);
    }
    assert.ok(drawn.size >= 5, [...drawn].join(" "));
    for (const ends of drawn) { const [one, other] = ends.split(","); assert.ok(one && one === other, `a thread joins ${ends}`); }
    const [a, b] = await page.$$eval(".vision", (all) => all.map((x) => x.getBoundingClientRect().toJSON()));
    assert.ok(a.right <= b.left && b.right <= 391);
    await page.evaluate(() => scrollTo(0, document.querySelector(".visions").getBoundingClientRect().bottom + scrollY - innerHeight));
    await page.waitForTimeout(300);
    const ends = await page.$$eval(".vision", (all) => all.map((x) => x.getBoundingClientRect().bottom));
    assert.ok(Math.abs(ends[0] - ends[1]) < 4, "both chapters end together");
    const loose = await page.evaluate(() => { const copy = document.getElementById("page").cloneNode(true); copy.querySelectorAll(".vision-verse, h1, h2, nav, button, table").forEach((x) => x.remove()); return copy.textContent.trim(); });
    assert.equal(loose, "");
    await page.click(".vision .chosen");
    assert.ok(await page.$$eval(".vision .dim", (all) => all.length) > 3);
    assert.deepEqual(page.faults, []);
  });

  test("V-25 how we know is one tap from every page", async (browser) => {
    const page = await open(browser, "");
    for (const address of EVERY) {
      await page.goto(new URL(`./${address}`, page.url()).href);
      assert.ok(await page.$eval("footer a[href='how.html']", (x) => x.offsetHeight > 0), address);
    }
    assert.ok(await page.evaluate(() => document.documentElement.scrollWidth <= innerWidth));
    assert.deepEqual(page.faults, []);
  });

  test("V-26 behind every picture a table with its numbers, and the choice holds", async (browser) => {
    const page = await open(browser, "?river=H2617");
    await page.click("text=Show it as a table");
    for (const [address, least, holds] of [["?river=H2617", 10, /eleos.*146/s], ["?bridge=Gen.3.16-Gen.4.7", 2, /teshuqah/], ["?visions=Ezek.1-Rev.4", 15, /aetos/], ["?map=all", 20, /1[5-7]\d/]]) {
      await page.goto(new URL(address, page.url()).href);
      await page.waitForFunction((n) => document.querySelectorAll(".behind tbody tr").length >= n, least);
      assert.match(await page.textContent(".behind table"), holds);
      assert.ok(await page.$$eval(".behind svg.river, .behind .stage, .behind .bridge, .behind .visions", (all) => all.every((x) => !x.offsetHeight)), address);
    }
    assert.match(await page.textContent(".hidden-share"), /Not shown: 485,171,944 pairs/);
    await page.click("text=Show the picture");
    await page.waitForFunction(() => document.querySelector(".stage").picture.long() > 300);
    assert.deepEqual(page.faults, []);
  });

  test("V-27 the map and the land by keys alone, with a way out", async (browser) => {
    for (const shape of ["flat", "land"]) {
      const page = shape === "land" ? await land(browser) : await open(browser, "?map=all");
      await settled(page);
      await page.focus(".square");
      const look = () => ask(page, (p) => JSON.stringify([p.view.kept(), p.eye?.at]));
      const start = await look();
      for (const key of ["+", "+", "ArrowRight", "ArrowDown", "ArrowLeft", "ArrowUp", "-"]) { const before = await look(); await page.keyboard.press(key); await rested(page); await page.waitForTimeout(320); assert.notEqual(await look(), before, `${shape}: ${key}`); }
      await page.keyboard.press("Enter");
      await page.waitForSelector(".pair");
      await page.keyboard.press("Escape");
      await page.waitForTimeout(1100);
      const [a, b] = [start, await look()].map((x) => JSON.parse(x));
      assert.ok(Math.abs(a[0].by - b[0].by) < 1e-6);
      await page.keyboard.press("Tab");
      assert.ok(await page.evaluate(() => !document.activeElement.closest(".square")));
      await page.context().close();
    }
  });

  test("V-27 every page by Tab: each thing that can be touched can be reached, and seen when it is", async (browser) => {
    const page = await open(browser, "");
    for (const address of ["?river=H2617", "?bridge=Gen.3.16-Gen.4.7", "how.html", "?visions=all"]) {
      await page.goto(new URL(`./${address}`, page.url()).href);
      const all = await page.$$eval("a[href], button, input, select, summary, [tabindex='0']", (found) => found.filter((x) => (x.offsetParent || x.getClientRects().length) && !x.disabled).length), seen = new Set();
      for (let k = 0; k < all + 4; k += 1) { await page.keyboard.press("Tab"); seen.add(await page.evaluate(() => { const x = document.activeElement; x.dataset.seen ??= String(Math.random()); return x === document.body ? "" : x.dataset.seen + (getComputedStyle(x).outlineStyle === "none" && !x.matches(".bar *") ? " no ring" : ""); })); }
      seen.delete("");
      assert.ok(seen.size >= all - 1, `${address}: ${seen.size} of ${all}`);
      assert.ok(![...seen].some((x) => x.endsWith("no ring")), address);
    }
  });

  test("V-28 nothing moves for someone who asked for stillness", async (browser) => {
    const page = await open(browser, "?map=all", { reducedMotion: "reduce" });
    await settled(page);
    const at = await ask(page, (p) => { p.closer(); const one = p.view.kept(); p.show({ a: 1000, b: 9000 }); return [one.by, p.view.kept().by]; });
    assert.ok(at[1] === 4, "the map arrives at once");
    await page.click(".tongues button:last-child");
    assert.equal(await page.inputValue(".slider input"), "3");
    await page.goto(new URL("?visions=Ezek.1-Rev.4", page.url()).href);
    await page.evaluate(() => scrollTo(0, 2000));
    await page.waitForTimeout(200);
    assert.ok(await page.$$eval(".vision", (all) => all.every((x) => !x.style.transform)));
    assert.ok(await page.evaluate(() => document.getAnimations().length === 0));
  });

  test("V-29 the box works before anything else has come", async (browser) => {
    const room = await browser.newContext({ viewport: { width: 390, height: 844 }, serviceWorkers: "block" }), page = await room.newPage();
    await page.route(/js\/(map|land)\//, () => null); // the land never comes
    await page.goto((await (await open(browser, "")).evaluate(() => location.href)));
    await still(page);
    assert.ok((await page.locator(".big input").boundingBox()).y < 400 && (await page.locator("#land").boundingBox()).y < 844);
    await page.fill(".big input", "eve ate an apple");
    await page.keyboard.press("Enter");
    await page.waitForFunction(() => /apple/i.test(document.querySelector("#page a[href^='?claim=']")?.textContent ?? ""));
    await page.goBack();
    await page.waitForSelector(".big input");
  });

  test("V-29 the land stands under the box and wakes when you come near", async (browser) => {
    const page = await open(browser, "");
    await page.evaluate(() => document.getElementById("land").scrollIntoView());
    await settled(page);
    await ask(page, (p) => p.pick(100, 200));
    await page.waitForSelector("#land .pair");
    assert.equal(new URL(page.url()).search, "");
    assert.deepEqual(page.faults, []);
  });

  test("V-30 each view is fetched when it is opened, and not before", async (browser) => {
    const page = await open(browser, "?word=H2617"), asked = [];
    page.on("request", (r) => asked.push(new URL(r.url()).pathname));
    await page.reload();
    await still(page);
    for (const late of ["map/", "land/", "river.js", "bridge.js", "visions.js", "lesson.js", "log.js"]) assert.ok(!asked.some((at) => at.includes(late)), late);
  });
};
