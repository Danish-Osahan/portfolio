
import { chromium } from '/workspace/carrerOps/career-ops/node_modules/playwright/index.mjs';
import fs from 'fs';
const browser = await chromium.launch({ args: ['--use-gl=swiftshader', '--enable-unsafe-swiftshader', '--ignore-gpu-blocklist'] });
async function run(name, opts) {
  const ctx = await browser.newContext(opts);
  const page = await ctx.newPage();
  await page.goto('http://localhost:5199/', { waitUntil: 'networkidle' });
  await page.locator('button.play').click();
  await page.waitForSelector('canvas.gl.show', { timeout: 30000 });
  const labels = async () => JSON.stringify(await page.$$eval('.lbl', els => els.map(e => e.textContent + '@' + Math.round(parseFloat(e.style.left)) + ',' + Math.round(parseFloat(e.style.top)))));
  await page.waitForTimeout(1200);
  const a = await labels();
  await page.waitForTimeout(1500);
  const b = await labels();
  console.log(name, 'idle before button same?', a === b);
  await page.locator('button.play').click();
  await page.waitForTimeout(500);
  const c = await labels();
  console.log(name, 'button moved labels?', b !== c);
  await page.waitForTimeout(4000);
  // drag
  const vp = page.viewportSize();
  const cx = name === 'desktop' ? vp.width * 0.68 : vp.width * 0.5;
  const cy = name === 'desktop' ? vp.height * 0.5 : vp.height * 0.52;
  const d = await labels();
  if (name === 'desktop') {
    await page.mouse.move(cx, cy); await page.mouse.down();
    for (let i = 1; i <= 10; i++) await page.mouse.move(cx + i * 12, cy, { steps: 2 });
    await page.mouse.up();
  } else {
    const cdp = await ctx.newCDPSession(page);
    await cdp.send('Input.dispatchTouchEvent', { type: 'touchStart', touchPoints: [{ x: cx, y: cy }] });
    for (let i = 1; i <= 10; i++) { await cdp.send('Input.dispatchTouchEvent', { type: 'touchMove', touchPoints: [{ x: cx + i * 10, y: cy }] }); await page.waitForTimeout(16); }
    await cdp.send('Input.dispatchTouchEvent', { type: 'touchEnd', touchPoints: [] });
  }
  await page.waitForTimeout(100);
  const e = await labels();
  console.log(name, 'horizontal drag moved?', d !== e);
  await page.waitForTimeout(3000);
  // vertical drag
  const f = await labels();
  if (name === 'desktop') {
    await page.mouse.move(cx, cy); await page.mouse.down();
    for (let i = 1; i <= 10; i++) await page.mouse.move(cx, cy + i * 8, { steps: 2 });
    await page.mouse.up();
  } else {
    const cdp = await ctx.newCDPSession(page);
    await cdp.send('Input.dispatchTouchEvent', { type: 'touchStart', touchPoints: [{ x: cx, y: cy }] });
    for (let i = 1; i <= 8; i++) { await cdp.send('Input.dispatchTouchEvent', { type: 'touchMove', touchPoints: [{ x: cx, y: cy - i * 10 }] }); await page.waitForTimeout(16); }
    await cdp.send('Input.dispatchTouchEvent', { type: 'touchEnd', touchPoints: [] });
  }
  await page.waitForTimeout(100);
  const g = await labels();
  console.log(name, 'vertical drag moved?', f !== g, 'scrollY', await page.evaluate(() => scrollY));
  await ctx.close();
}
await run('desktop', { viewport: { width: 1440, height: 900 } });
await run('mobile', { viewport: { width: 390, height: 844 }, hasTouch: true, isMobile: true, deviceScaleFactor: 2 });
await browser.close();
