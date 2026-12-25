// Optional offline interaction test for the two supplied local-document fixtures.
// First run the whole-document examples in docs/passage-retrieval.md.
// node validation/document_browser.cjs xml-view html-view "$BROWSER"
const {chromium} = require('playwright');
const {pathToFileURL} = require('node:url');
const path = require('node:path');
const fs = require('node:fs');
const assert = require('node:assert/strict');
const [xml, html, executablePath] = process.argv.slice(2);
const pageAt = dir => pathToFileURL(path.resolve(dir, 'locate.html')).href;
(async () => {
  const browser = await chromium.launch({headless: true, executablePath});
  const errors = [];
  try {
    for (const width of [1240, 390]) {
      const ctx = await browser.newContext({offline:true, acceptDownloads:true, viewport:{width, height:900}});
      const page = await ctx.newPage();
      page.setDefaultTimeout(5500);
      page.on('request', r => {if (/^https?:/.test(r.url())) errors.push(r.url())});
      page.on('pageerror', e => errors.push(e.message));
      page.on('dialog', dialog => dialog.accept());
      const get = async selector => {
        const [down] = await Promise.all([page.waitForEvent('download'), page.click(selector)]);
        return fs.readFileSync(await down.path());
      };
      const inside = async () => assert(await page.evaluate(() => document.documentElement.scrollWidth <= innerWidth+1));
      await page.goto(pageAt(xml));
      assert.equal(await page.locator('#list button').count(),1);
      assert.equal(await page.locator('#choices .choice').count(),2);
      assert.equal(await page.locator('#notices button.jump').textContent(),'P0001');
      assert(await page.isDisabled('#export'));
      await page.locator('.jump').press('Enter');
      assert.equal(await page.evaluate(()=>document.activeElement.dataset.pid),'P0001');
      assert(!(await page.innerText('#choices')).includes('[1]'));
      assert(await page.isDisabled('#export'));
      await inside();
      for (const [filter,n] of [['disagree',0],['unlinked',0],['linked',1]]) {
        await page.selectOption('#filter',filter);
        assert.equal(await page.locator('#list button').count(), n);
      }
      await page.click('#lang');await page.click('#ov');
      assert((await page.innerText('#notices')).includes('显式引用'));
      const choice = page.locator('[data-pid="P0001"] button').first();
      await choice.click();
      const state = await get('#save');
      assert.deepEqual(JSON.parse(state.toString()).selected,['0|P0001']);
      const csv = (await get('#export')).toString();
      assert(csv.includes('Report01 / P0001') && !csv.includes('On weekends'));
      await choice.click();assert(await page.isDisabled('#export'));
      await page.setInputFiles('#file',{name:'saved.json',mimeType:'application/json',buffer:state});
      await page.waitForFunction(()=>!document.querySelector('#export').disabled);
      await inside();
      await page.goto(pageAt(html));
      assert.equal(await page.locator('#notices .jump').count(),0);
      assert.equal(await page.locator('#choices .choice').count(),2);
      assert((await page.innerText('#choices')).includes('On weekends'));
      assert(!(await page.innerText('#choices')).includes('teaching example'));
      assert(await page.isDisabled('#export'));await inside();await ctx.close();
    }
    assert.deepEqual(errors,[]);
    console.log('Local JATS and HTML checks passed at 1240 and 390 px, including jump, filters, export and restore.');
  } finally {
    await browser.close();
  }
})().catch(e=>{console.error(e); process.exitCode=1});

