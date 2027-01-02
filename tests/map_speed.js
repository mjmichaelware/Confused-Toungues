// Atom Q-13: fifty drawings a second, or the flat map. A phone is the only real proof: open ?map=time there, from the settings, and let it move for a minute.
const assert = require("node:assert/strict");

module.exports = ({ test, open }) => {
  const SECONDS = 4;

  /** Runs the page that a person runs on a phone, for a shorter time, and counts the drawings by another road. */
  async function timed(page) {
    await page.waitForFunction(() => document.querySelector(".stage")?.picture?.long() > 200);
    const counted = page.evaluate((seconds) => new Promise((done) => {
      const button = [...document.querySelectorAll("#page button")].find((b) => /^Move/.test(b.textContent));
      let n = 0, first = 0;
      button.click();
      requestAnimationFrame(function next(now) { if (button.disabled && /to go/.test(button.textContent)) { first ||= now; n += 1; } if (!first || now - first < 1000 * seconds - 200) requestAnimationFrame(next); else done((1000 * n) / (now - first)); });
    }), SECONDS);
    const mine = await counted;
    await page.waitForFunction(() => /times a second/.test(document.querySelector("#page [role=status]").textContent), null, { timeout: 40000 });
    const said = await page.textContent("#page [role=status]"), [, name, times, worst] = said.match(/The (land|flat map) was drawn (\d+) times a second\. In its slowest second, (\d+)\./);
    assert.ok(Math.abs(Number(times) - mine) <= Math.max(6, mine * 0.3), `it says ${times}, and ${mine.toFixed(1)} were counted`);
    assert.ok(Number(worst) <= Number(times) + 3, said);
    assert.equal(/That is smooth/.test(said), Number(times) >= 50, said);
    return { name, times: Number(times) };
  }

  test("Q-13 the map is timed by moving it, and a phone that cannot keep up gets the flat map", async (browser) => {
    const page = await open(browser, `?map=time&for=${SECONDS}`);
    assert.equal((await timed(page)).name, "flat map");
    await page.click('.pick >> text="Land"');
    await page.waitForFunction(() => document.querySelector(".stage").picture.land);
    const slow = await page.context().newCDPSession(page);
    await slow.send("Emulation.setCPUThrottlingRate", { rate: 8 }); // as a warm phone
    const warm = await timed(page);
    await slow.send("Emulation.setCPUThrottlingRate", { rate: 1 });
    assert.equal(warm.name, "land");
    assert.ok(warm.times < 42, `${warm.times} a second is too quick to prove anything`);
    await page.click("text=Use the flat map");
    await page.waitForFunction(() => !document.querySelector(".stage").picture.land);
    assert.equal(await page.evaluate(() => localStorage.getItem("land")), "flat"); // and it is remembered
    assert.deepEqual(page.faults, []);
  });
};
