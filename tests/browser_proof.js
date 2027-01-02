// What a person sees and what the network sees: hard words drawn mark by mark, and every view with the world cut off.
const assert = require("node:assert/strict");
const fs = require("node:fs");
const path = require("node:path");

module.exports = ({ test, open, still }) => {
  const HARD = fs.readFileSync(path.join(__dirname, "hand", "show.txt"), "utf8").split("\n").filter((l) => l && l[0] !== "#").map((l) => l.split("\t")[2]);
  const PICTURE = path.join(__dirname, "hand", "show.png"), SIZE = 90, WIDE = 540, TALL = 200;

  /** Words drawn one under the other in the page's own Hebrew, as a picture. */
  async function drawn(page, words, across) {
    await page.evaluate(async ([all, size, wide, tall, n]) => {
      document.body.innerHTML = '<main id="page"></main>';
      document.getElementById("page").style.cssText = `display:grid;grid-template-columns:repeat(${n},${wide}px);max-width:none;margin:0;padding:0;gap:0;background:#000;width:${n * wide}px`; // the page's own rules let no style stand in the text
      for (const word of all) {
        const cell = document.createElement("div"), run = document.createElement("bdi");
        cell.style.cssText = `width:${wide}px;height:${tall}px;box-sizing:border-box;padding:10px 60px;text-align:right;overflow:hidden`;
        run.lang = "he"; run.dir = "rtl"; run.textContent = word; run.style.cssText = `font-size:${size}px;line-height:${tall - 20}px;color:#fff`;
        cell.append(run);
        document.getElementById("page").append(cell);
      }
      await document.fonts.load(`${size}px Ruhl`, all.join(""));
      await document.fonts.ready;
    }, [words, SIZE, WIDE, TALL, across]);
    return (await page.locator("#page").screenshot()).toString("base64");
  }

  test("Q-07 twenty hard words: no mark is lost, and none stands on another letter or on the wrong side of its own", async (browser) => {
    const page = await open(browser, "", { viewport: { width: WIDE * 8, height: 900 } }), cases = [];
    const parts = (word) => word.match(/[\u05D0-\u05EA][^\u05D0-\u05EA]*/g);
    for (const word of HARD) {
      let at = 0;
      for (const part of parts(word)) { for (let k = 1; k < part.length; k += 1) cases.push({ word, mark: part.charCodeAt(k), letter: at, without: word.slice(0, at + k) + word.slice(at + k + 1) }); at += part.length; }
    }
    assert.ok(cases.length > 100);
    const all = [...HARD, ...cases.map((c) => c.without)], shot = await drawn(page, all, 8);
    const found = await page.evaluate(async ([body, list, hard, wide, tall, n]) => {
      const img = new Image(); img.src = `data:image/png;base64,${body}`; await img.decode();
      const c = document.createElement("canvas"); c.width = img.width; c.height = img.height;
      const pen = c.getContext("2d", { willReadFrequently: true }); pen.drawImage(img, 0, 0);
      const cell = (i) => pen.getImageData((i % n) * wide, Math.floor(i / n) * tall, wide, tall).data, cells = document.querySelectorAll("#page > div");
      const box = (i, from, to) => { const r = document.createRange(), text = cells[i].querySelector("bdi").firstChild, home = cells[i].getBoundingClientRect(); r.setStart(text, from); r.setEnd(text, to); const b = r.getBoundingClientRect(); return [b.left - home.left, b.right - home.left]; };
      const ink = document.createElement("canvas").getContext("2d");
      ink.font = `${getComputedStyle(cells[0].querySelector("bdi")).fontSize} Ruhl`;
      const line = document.createElement("span"); line.style.cssText = "display:inline-block;width:0;height:0"; cells[0].querySelector("bdi").append(line);
      const base = line.getBoundingClientRect().bottom - cells[0].getBoundingClientRect().top, high = base - ink.measureText("ה").actualBoundingBoxAscent;
      line.remove();
      return list.map(({ word, letter }, k) => {
        const i = hard.indexOf(word), a = cell(i), b = cell(hard.length + k), end = word.slice(letter + 1).search(/[\u05D0-\u05EA]/), [left, right] = box(i, letter, end < 0 ? word.length : letter + 1 + end);
        const room = Math.round(box(hard.length + k, letter, letter + 1)[0] - left), near = Array.from({ length: 11 + Math.abs(room) }, (_, d) => d - 5 + Math.min(0, room)); // the face may make room for a mark, and then its letter and every letter after it stand farther on
        const alone = (x, y) => a[4 * (y * wide + x)] > 150 && near.every((dx) => b[4 * (y * wide + x + dx)] < 90); // ink that is there only with the mark
        let dots = 0, l = wide, r = 0, up = 0, low = 0;
        for (let y = 0; y < tall; y += 1) for (let x = 5; x < wide - 40; x += 1) if (alone(x, y)) { dots += 1; l = Math.min(l, x); r = Math.max(r, x); up += y < high + 3; low += y > base - 3; }
        return { base, high, dots, before: left - l, after: r - right, up: up / dots, low: low / dots };
      });
    }, [shot, cases, HARD, WIDE, TALL, 8]);
    const INSIDE = [0x5bc], TAIL = [0x5b0, 0x5b8], wrong = []; // a point inside its letter; and what stands beside the long leg of a final k
    const above = (m) => [0x5b9, 0x5ba, 0x5bf, 0x5c1, 0x5c2, 0x5c4].includes(m) || (m >= 0x592 && m <= 0x595) || (m >= 0x597 && m <= 0x599) || (m >= 0x59c && m <= 0x5a1) || [0x5a8, 0x5a9, 0x5ab, 0x5ac, 0x5ae].includes(m);
    found.forEach((f, k) => {
      const { word, mark, letter } = cases[k], name = `${word} without ${mark.toString(16)}: ${JSON.stringify(f)}`;
      if (f.dots < 12) wrong.push(`lost: ${name}`);
      else if (Math.max(f.before, f.after) > 0.3 * SIZE) wrong.push(`on another letter: ${name}`);
      else if (!INSIDE.includes(mark) && !(TAIL.includes(mark) && word[letter] === "ך") && (above(mark) ? f.up : f.low) < 0.5) wrong.push(`on the wrong side: ${name}`);
    });
    assert.deepEqual(wrong, []);
  });

  test("Q-07 the twenty words look as they did when a person last looked", async (browser) => {
    const page = await open(browser, "", { viewport: { width: WIDE * 4, height: 900 } }), now = await drawn(page, HARD, 4);
    if (process.env.DRAW_AGAIN) fs.writeFileSync(PICTURE, Buffer.from(now, "base64")); // after the font was changed on purpose; then look at the picture
    const off = await page.evaluate(async (two) => {
      const [a, b] = await Promise.all(two.map(async (body) => { const img = new Image(); img.src = `data:image/png;base64,${body}`; await img.decode(); const c = document.createElement("canvas"); c.width = img.width; c.height = img.height; const pen = c.getContext("2d"); pen.drawImage(img, 0, 0); return pen.getImageData(0, 0, c.width, c.height); }));
      if (a.width !== b.width || a.height !== b.height) return 1;
      let ink = 0, apart = 0;
      for (let i = 0; i < a.data.length; i += 4) { ink += a.data[i]; apart += Math.abs(a.data[i] - b.data[i]); }
      return apart / ink;
    }, [fs.readFileSync(PICTURE).toString("base64"), now]);
    assert.ok(off < 0.05, `${(100 * off).toFixed(1)} percent of the ink has moved`);
  });

  test("Q-08 every view opens with the world cut off, and not one asks for it", async (browser) => {
    const page = await open(browser, ""), home = new URL(page.url()).origin, asked = [];
    await page.route((url) => url.origin !== home && !/^(data|blob):$/.test(url.protocol), (route) => { asked.push(route.request().url()); return route.abort(); });
    for (const address of ["", "?word=H2617", "?word=G4102", "?verse=Gen.1", "?verse=Gen.1.1", "?chapter=Gen.1", "?uses=H6763", "?claim=16", "?claim=all", "?ask=", "?find=hesed", "?lesson=1", "?lesson=all", "?learn=today", "?train=pairs&lesson=6", "?read=Gen.1.1", "?notes=all", "?map=all", "?map=time",
      "?bridge=Gen.3.16-Gen.4.7", "?visions=Ezek.1-Rev.4", "?river=H2617", "?exhibit=all", "?exhibit=tsela", "?log=all", "?settings=all", "how.html"]) {
      await page.goto(`${home}/${address}`, { waitUntil: "load" });
      if (!address.endsWith(".html")) await still(page);
      assert.ok((await page.textContent("main")).trim().length > 40, address);
      assert.equal(await page.$$eval("main .problem", (all) => all.length), 0, address);
      const faces = await page.evaluate(async () => { await document.fonts.ready; return [...document.fonts].filter((f) => f.status === "error").map((f) => f.family); });
      assert.deepEqual(faces, [], address);
    }
    assert.deepEqual(asked, []);
    assert.deepEqual(page.faults, []);
  });
};
