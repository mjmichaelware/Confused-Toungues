// Print each HTML file named in a list to a PDF beside it, four at a time.
const { chromium } = require('playwright');
const fs = require('fs');
(async () => {
  const files = fs.readFileSync(process.argv[2], 'utf8').trim().split('\n');
  const browser = await chromium.launch();
  const work = async () => {
    for (let f; (f = files.shift());) {
      const page = await browser.newPage();
      await page.goto('file://' + f);
      await page.evaluate(() => document.fonts.ready);
      await page.pdf({ path: f.replace('.html', '.pdf'), preferCSSPageSize: true, printBackground: true, outline: true, tagged: true });
      await page.close();
    }
  };
  await Promise.all([1, 2, 3, 4].map(work));
  await browser.close();
})();
