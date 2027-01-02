// The reading page in a real browser. Settings are kept in each test's own browser, as on the public site, so that no test changes another.
const assert = require("node:assert/strict");

module.exports = ({ test, open, still }) => {
  const OFF = { letters: false, glosses: false, vowels: true };
  /** A page with its own settings and no person's part behind it. */
  async function apart(browser, address, held = {}, settings = {}) {
    const wrapped = { newContext: async (given) => {
      const room = await browser.newContext(given);
      await room.route("**/mine/**", (route) => route.fulfill({ status: 404, contentType: "application/json", body: "{}" }));
      await room.addInitScript((kept) => { if (!localStorage.getItem("page")) localStorage.setItem("page", JSON.stringify(kept)); }, { name: "sound", ...held });
      return room;
    } };
    const page = await open(wrapped, address, settings);
    Object.defineProperty(page.faults, "push", { value: (line) => (/404/.test(line) ? 0 : Array.prototype.push.call(page.faults, line)) }); // the missing part is asked for once, and that is expected
    page.faults.length = 0;
    return page;
  }
  const letters = (text) => text.replace(/[^\u05D0-\u05EA ־]/g, "").replace(/\s+/g, " ").trim();
  const wide = (page) => page.evaluate(() => document.documentElement.scrollWidth - innerWidth);

  test("B-20 reads like a book with all help off", async (browser) => {
    const page = await apart(browser, "?verse=Gen.22", { help: OFF });
    const seen = await page.evaluate(() => {
      const text = document.querySelector(".text"), inside = [...text.querySelectorAll("*")].filter((x) => !x.closest(".no"));
      return { kinds: [...new Set(inside.map((x) => x.tagName.toLowerCase()))].sort(), latin: inside.some((x) => [...x.childNodes].some((n) => n.nodeType === 3 && /[A-Za-z]/.test(n.data))), flow: new Set([...text.querySelectorAll(".w")].map((w) => getComputedStyle(w).display)).size,
        size: parseFloat(getComputedStyle(text.querySelector(".w bdi")).fontSize), body: parseFloat(getComputedStyle(document.querySelector("main p, main h1 + a")).fontSize), number: getComputedStyle(text.querySelector(".no")).color, verses: text.children.length };
    });
    assert.deepEqual(seen.kinds, ["a", "bdi", "div", "p", "section"]);
    assert.equal(seen.latin, false);
    assert.equal(seen.flow, 1);
    assert.equal(seen.verses, 24);
    assert.ok(seen.size >= 1.4 * seen.body, `${seen.size} beside ${seen.body}`);
    assert.deepEqual(page.faults, []);
  });

  test("B-02 Genesis 1:1 ends its first line after God on a narrow screen", async (browser) => {
    const first = (page) => page.$$eval("#Gen\\.1\\.1 .rest", (all) => all.map((p) => p.textContent));
    for (const help of [OFF, { letters: true, glosses: true, vowels: true }]) {
      const page = await apart(browser, "?verse=Gen.1", { help }, { viewport: { width: 390, height: 844 } });
      assert.equal(letters((await first(page))[0]), "בראשית ברא אלהים");
      assert.equal(await page.$$eval(".rest", (all) => all.filter((p) => p.scrollWidth > p.clientWidth + 1).length), 0);
      await page.setViewportSize({ width: 1100, height: 844 });
      await page.waitForFunction(() => document.querySelectorAll("#Gen\\.1\\.1 .rest").length === 1);
    }
  });

  test("B-03 Psalm 23:1 in two lines, the second stepped in", async (browser) => {
    const page = await apart(browser, "?verse=Ps.23", { help: OFF }, { viewport: { width: 1100, height: 800 } });
    const rows = await page.$$eval("#Ps\\.23\\.1 .rest", (all) => all.map((p) => [p.classList.contains("in"), p.querySelector(".w").getBoundingClientRect().right]));
    assert.deepEqual(rows.map(([step]) => step), [false, true]);
    assert.ok(rows[1][1] < rows[0][1] - 20);
  });

  test("B-07 B-08 B-09 B-10 the scribes' marks are on the page", async (browser) => {
    const ruth = await apart(browser, "?verse=Ruth.3");
    const verse = await ruth.$eval("#Ruth\\.3\\.5", (v) => [...v.querySelectorAll(".w")].map((w) => [w.querySelector(".sound").textContent, w.classList.contains("noted")]));
    assert.deepEqual(verse.filter(([, noted]) => noted), [["elay", true]]);
    await ruth.click("#Ruth\\.3\\.5 .w.noted");
    assert.match(await ruth.textContent(".tap"), /elay, is read aloud here, but is not written in the text/);
    await ruth.click("#Ruth\\.3\\.3 .w.noted");
    assert.match(await ruth.textContent(".tap"), /is written here\. What is read aloud is/);
    const jeremiah = await apart(browser, "?verse=Jer.10");
    assert.deepEqual(await jeremiah.$$eval(".aramaic", (all) => all.map((v) => v.id)), ["Jer.10.11"]);
    assert.match(await jeremiah.textContent("main"), /marks Aramaic, a sister language/);
    const genesis = await apart(browser, "?verse=Gen.1");
    assert.deepEqual(await genesis.$$eval("[class*=gap-]", (all) => all.map((v) => v.id.split(".")[2])), ["5", "8", "13", "19", "23", "31"]);
    const psalm = await apart(browser, "?verse=Ps.51");
    assert.deepEqual(await psalm.$$eval(".no", (all) => all.slice(0, 3).map((n) => n.getAttribute("aria-label"))), ["Verse 1, the title", "Verse 2, the title", "Verse 3, 51:1 in English"]);
  });

  test("B-11 the Name is asked about once, and obeyed on every page", async (browser) => {
    const page = await apart(browser, "?verse=Gen.4", { name: "" });
    assert.ok((await page.$$eval(".w .sound", (all) => all.map((x) => x.textContent))).includes("YHWH"));
    const ways = await page.$$eval(".ask label", (all) => all.map((l) => [l.querySelector("span").firstChild.data, l.querySelector("input").checked]));
    assert.deepEqual(ways, [["Adonai", false], ["HaShem", false], ["Yahweh", false]]);
    await page.click(".ask label >> nth=1");
    await page.waitForFunction(() => !document.querySelector(".ask") && ![...document.querySelectorAll(".w .sound")].some((x) => x.textContent.includes("YHWH")));
    for (const address of ["?verse=Ps.23", "?verse=Ps.23.1", "?word=H3068", "?uses=H3068", "?claim=1", "?find=lord", "?verse=Deut.6"]) {
      await page.goto(new URL(address, page.url()).href);
      await still(page);
      const loose = await page.$$eval(".sound, i", (all) => all.filter((x) => x.textContent.includes("YHWH")).length);
      assert.equal(loose, 0, address);
      assert.equal(await page.$(".ask"), null, address);
    }
    assert.ok((await page.$$eval(".sound", (all) => all.map((x) => x.textContent))).includes("HaShem"));
  });

  test("B-12 B-13 a name card with its meaning, and a map that does not pretend", async (browser) => {
    const page = await apart(browser, "?verse=Gen.25");
    await page.click("#Gen\\.25\\.27 .w:has-text('Jacob')");
    await page.waitForSelector(".tap .more a");
    assert.match(await page.textContent(".tap"), /heel/);
    assert.match(await page.textContent(".tap"), /Genesis 25:26/);
    const eden = await apart(browser, "?verse=Gen.2");
    await eden.click("#Gen\\.2\\.8 .w:has-text('Eden')");
    await eden.waitForSelector(".tap .where");
    assert.match(await eden.textContent(".tap"), /Unknown\. Nobody has found it\./);
    assert.equal(await eden.$(".tap .map"), null);
    const sodom = await apart(browser, "?verse=Gen.19");
    await sodom.click("#Gen\\.19\\.1 .w:has-text('Sodom')");
    await sodom.waitForSelector(".tap .map");
    assert.equal(await sodom.$$eval(".map .sure", (all) => all.length), 0);
    assert.ok(await sodom.$$eval(".map .guess", (all) => all.length) > 1);
    assert.deepEqual(sodom.faults, []);
  });

  test("B-21 the line you are reading stays in sight", async (browser) => {
    const page = await apart(browser, "?verse=Gen.22");
    const count = await page.$$eval(".w", (all) => all.length);
    for (const at of [0, 40, 150, 290, count - 1]) {
      const word = page.locator(".w").nth(at);
      await word.evaluate((el) => el.scrollIntoView({ block: "end" })); // the worst case: the line lies where the card will be
      await word.evaluate((el) => el.click());
      await page.waitForSelector(".tap .more a");
      await page.waitForTimeout(80);
      const [line, card, head] = await page.evaluate((n) => { const el = document.querySelectorAll(".w")[n]; return [el.closest(".rest").getBoundingClientRect().bottom, document.querySelector(".tap").getBoundingClientRect().top, el.getBoundingClientRect().top]; }, at);
      assert.ok(line <= card && head >= 0, `word ${at}: line ends at ${line}, card starts at ${card}`);
    }
    await page.keyboard.press("Escape");
    assert.equal(await page.$(".tap"), null);
    await page.focus(".w[tabindex='0']");
    const from = await page.evaluate(() => [...document.querySelectorAll(".w")].indexOf(document.activeElement));
    await page.keyboard.press("ArrowRight"); // back, since the page runs right to left
    assert.equal(await page.evaluate(() => [...document.querySelectorAll(".w")].indexOf(document.activeElement)), from - 1);
    await page.keyboard.press("Enter");
    assert.equal(await page.evaluate(() => document.activeElement.className), "tap");
    assert.equal(await page.$$eval(".w[tabindex='0']", (all) => all.length), 1);
    assert.deepEqual(page.faults, []);
  });

  test("B-21 a card says what the form does in plain words", async (browser) => {
    const page = await apart(browser, "?verse=Gen.1");
    await page.click("#Gen\\.1\\.3 .w >> nth=0");
    await page.waitForSelector(".tap .more a");
    const text = await page.textContent(".tap");
    for (const part of [/vayyomer/, /He or it\. The next step of a story\./, /sequential imperfect/, /is used 5,308 times/]) assert.match(text, part);
  });

  test("B-22 back returns to the same row", async (browser) => {
    const page = await apart(browser, "?uses=H1696&by=form");
    await page.click("text=Show 100 more");
    await page.waitForFunction(() => document.querySelectorAll(".uses li").length === 200);
    const link = page.locator(".uses li a").nth(170), address = await link.getAttribute("href");
    await link.scrollIntoViewIfNeeded();
    const before = await link.evaluate((el) => el.getBoundingClientRect().top);
    await link.click();
    await page.waitForFunction((want) => location.search === want, address);
    await still(page);
    assert.ok(await page.$(".one.chosen"));
    await page.goBack();
    await page.waitForFunction(() => document.querySelectorAll(".uses li").length === 200);
    await still(page);
    const after = await page.locator(".uses li a").nth(170).evaluate((el) => el.getBoundingClientRect().top);
    assert.ok(Math.abs(after - before) < 3, `${before} before, ${after} after`);
    assert.equal(await page.$$eval(".uses li", (all) => all.filter((li) => li.querySelectorAll(".lit").length !== 1).length), 0);
  });

  test("B-23 five versions at 360 dots, with the verse held still", async (browser) => {
    const page = await apart(browser, "?verse=Gen.2.22", {}, { viewport: { width: 360, height: 740 }, hasTouch: true });
    assert.ok(await wide(page) <= 0);
    const names = await page.$$eval(".slides .label", (all) => all.map((x) => x.textContent));
    assert.deepEqual(names, ["King James", "American Standard Version, 1901", "Bible in Basic English", "World English Bible", "Berean Standard Bible"]);
    const still22 = () => page.$eval(".still", (x) => x.getBoundingClientRect().top), before = await still22();
    for (const name of ["Basic English", "Berean", "King James"]) {
      await page.click(`.names button:text-is("${name}")`);
      await page.waitForFunction((want) => document.querySelector(".names [aria-current]").textContent === want, name);
      await page.waitForTimeout(500);
      const shown = await page.evaluate(() => [...document.querySelectorAll(".slides blockquote")].filter((b) => { const r = b.getBoundingClientRect(); return r.left >= 0 && r.right <= innerWidth + 1; }).length);
      assert.equal(shown, 1, name);
    }
    assert.equal(await still22(), before);
    assert.ok(await page.$eval(".slides p", (p) => parseFloat(getComputedStyle(p).fontSize)) >= 16);
    assert.ok((await page.$$eval("#v-bbe mark", (all) => all.map((m) => m.textContent))).includes("bone"));
  });

  test("B-17 B-18 Greek with both senses, and ties with their proof", async (browser) => {
    const john = await apart(browser, "?verse=John.3.3");
    assert.match(await john.textContent("main"), /anothen: From above, or again\./);
    const isaiah = await apart(browser, "?verse=Isa.53.1");
    const first = await isaiah.textContent(".ties li");
    assert.match(first, /^John 12:38/);
    assert.match(first, /brachion.*akoe.*apokalypto.*About one in \d+ of these is luck\./);
    const many = await apart(browser, "?verse=Lev.14.10");
    assert.ok(await many.$$eval(".ties li", (all) => all.length) <= 3);
  });

  test("B-24 the page before a chapter opens from any reference", async (browser) => {
    for (const [address, name] of [["?chapter=Gen.22", "Genesis 22"], ["?chapter=Gen.22.4", "Genesis 22"], ["?chapter=Dan.2", "Daniel 2"], ["?chapter=Obad.1", "Obadiah 1"], ["?chapter=John.3", "John 3"]]) {
      const page = await apart(browser, address);
      assert.equal(await page.textContent("h1"), name);
      if (name !== "John 3") assert.ok(await page.$$eval(".five >> nth=0", ([list]) => list.children.length) <= 5);
      await page.click("text=Start reading");
      await page.waitForSelector(".text .w");
      assert.deepEqual(page.faults, [], address);
    }
  });

  test("B-25 one box for a word, a verse or half a memory", async (browser) => {
    const page = await apart(browser, "");
    for (const [typed, want] of [["hesed", "?word=H2617"], ["Ps 23", "?verse=Ps.23.1"], ["still small voice", "?verse=1Kgs.19.12"]]) {
      await page.fill("header input", typed);
      await page.press("header input", "Enter");
      await page.waitForFunction((text) => document.querySelector("h1")?.textContent.includes(text), typed);
      assert.ok(await page.$(`main a[href="${want}"]`), typed);
    }
  });

  test("B-26 a verse lands the right way round", async (browser) => {
    const page = await apart(browser, "?verse=Gen.1.1");
    await page.context().grantPermissions(["clipboard-read", "clipboard-write"]);
    await page.click("text=Copy the verse");
    await page.waitForSelector("text=Copied.");
    const lines = (await page.evaluate(() => navigator.clipboard.readText())).split("\n");
    assert.deepEqual(lines, ["בְּרֵאשִׁית בָּרָא אֱלֹהִים אֵת הַשָּׁמַיִם וְאֵת הָאָרֶץ", "bereshit bara elohim et hashamayim veet haarets", "In the beginning God created the heaven and the earth.", "Genesis 1:1, King James"]);
    assert.ok(!/[\u200E\u200F\u202A-\u202E\u2066-\u2069]/.test(lines.join(""))); // no hidden marks that a chat could show as boxes
    await page.check("input[type=checkbox]");
    await page.click("text=Copy the verse");
    await page.waitForFunction(async () => /^בראשית ברא אלהים את השמים ואת הארץ\n/.test(await navigator.clipboard.readText()));
  });

  test("B-27 four sizes in dark and paper, and every word stands out from the ground", async (browser) => {
    const sizes = [];
    for (const light of ["dark", "paper"]) {
      for (const size of ["1", "2", "3", "4"]) {
        const page = await apart(browser, "?verse=Ruth.1", { size, light }, { viewport: { width: 360, height: 740 } });
        await page.click(".w >> nth=10");
        await page.waitForSelector(".tap .more a");
        const [px, least, over] = await page.evaluate(() => {
          const shade = (c) => { const [r, g, b] = c.match(/\d+/g).slice(0, 3).map((v) => { const x = v / 255; return x <= .03928 ? x / 12.92 : ((x + .055) / 1.055) ** 2.4; }); return .2126 * r + .7152 * g + .0722 * b; };
          const out = [...document.querySelectorAll("main *")].filter((x) => [...x.childNodes].some((n) => n.nodeType === 3 && n.data.trim()) && !x.closest("svg")).map((x) => {
            const ground = shade(getComputedStyle(x.closest(".tap") ?? document.body).backgroundColor), ink = shade(getComputedStyle(x).color);
            return (Math.max(ground, ink) + .05) / (Math.min(ground, ink) + .05);
          });
          return [parseFloat(getComputedStyle(document.querySelector(".w bdi")).fontSize), Math.min(...out), document.documentElement.scrollWidth - innerWidth];
        });
        sizes.push(px);
        assert.ok(least >= 7, `${light} ${size}: least contrast ${least.toFixed(1)}`);
        assert.ok(over <= 0, `${light} ${size}: ${over} dots too wide`);
        await page.context().close();
      }
    }
    assert.ok(sizes[0] >= 26 && sizes[0] < sizes[1] && sizes[1] < sizes[2] && sizes[2] < sizes[3], String(sizes));
  });

  test("B-28 a chapter prints on few pages, black on white, with lines to write on", async (browser) => {
    const page = await apart(browser, "?verse=Gen.22");
    const sheets = async () => (await page.pdf({ format: "A4", preferCSSPageSize: false })).toString("latin1").match(/\/Type\s*\/Page[^s]/g).length;
    const full = await sheets();
    assert.ok(full <= 7, `${full} pages with help`);
    await page.emulateMedia({ media: "print" });
    const seen = await page.evaluate(() => [getComputedStyle(document.body).backgroundColor, getComputedStyle(document.querySelector(".w bdi")).color, getComputedStyle(document.querySelector(".panel")).display, parseFloat(getComputedStyle(document.querySelector(".lines")).borderBottomWidth) > 0]);
    assert.deepEqual(seen, ["rgb(255, 255, 255)", "rgb(0, 0, 0)", "none", true]);
    const bare = await apart(browser, "?verse=Gen.22", { help: OFF });
    const few = (await bare.pdf({ format: "A4" })).toString("latin1").match(/\/Type\s*\/Page[^s]/g).length;
    assert.ok(few <= 4, `${few} pages without help`);
  });

  test("B-19 B-29 the first page opens where you left, and has one verse you can nearly read", async (browser) => {
    const page = await open(browser, "?verse=Gen.37&from=12"); // this one is kept by the book itself
    const place = () => page.evaluate(async () => (await (await fetch("mine/kept")).json()).place);
    for (let tries = 0; tries < 40 && !(await place()).startsWith("Gen.37."); tries++) await page.waitForTimeout(200);
    const other = await open(browser, ""); // a new browser that has kept nothing
    await other.waitForSelector("text=Where you left off");
    const at = await other.getAttribute("a.start", "href");
    assert.match(at, /^\?verse=Gen\.37&from=1[012]$/);
    await other.waitForSelector("text=A verse you can nearly read");
    await other.click("a.start");
    await other.waitForSelector(".text .w");
    const top = await other.evaluate((id) => document.getElementById(id).getBoundingClientRect().top, `Gen.37.${at.split("=").at(-1)}`);
    assert.ok(Math.abs(top) < 60, `the verse stands at ${top}`);
  });
};
