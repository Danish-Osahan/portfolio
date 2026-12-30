
import { chromium } from '/workspace/carrerOps/career-ops/node_modules/playwright/index.mjs';
const browser = await chromium.launch({ args: ['--use-gl=swiftshader', '--enable-unsafe-swiftshader', '--ignore-gpu-blocklist'] });
async function run(name, opts) {
  const ctx = await browser.newContext(opts);
  const page = await ctx.newPage();
  const errs = [];
  page.on('pageerror', e => errs.push(String(e)));
  page.on('console', m => { if (m.type() === 'error') errs.push(m.text()); });
  await page.goto('http://localhost:5199/', { waitUntil: 'networkidle' });
  const btn = page.locator('button.play');
  console.log(name, 'button before:', await btn.textContent());
  await btn.click();
  await page.waitForSelector('canvas.gl.show', { timeout: 30000 });
  await page.waitForTimeout(1500);
  console.log(name, 'button after:', await btn.textContent(), 'disabled', await btn.isDisabled());
  const shot = async (f) => { await page.screenshot({ path: '/workspace/portfolio-planet/qa/' + f }); };
  await shot(name + '-0.png');
  await btn.click();
  await page.waitForTimeout(400);
  await shot(name + '-1-afterbtn.png');
  await page.waitForTimeout(1200);
  await shot(name + '-2-afterbtn.png');
  // drag on planet
  const vp = page.viewportSize();
  const cx = name === 'desktop' ? vp.width * 0.68 : vp.width * 0.5;
  const cy = name === 'desktop' ? vp.height * 0.5 : vp.height * 0.52;
  const top = await page.evaluate(([x, y]) => { const e = document.elementFromPoint(x, y); return e ? e.tagName + '.' + e.className : null; }, [cx, cy]);
  console.log(name, 'element at drag point', cx, cy, top);
  if (name === 'desktop') {
    await page.mouse.move(cx, cy); await page.mouse.down();
    for (let i = 1; i <= 10; i++) await page.mouse.move(cx + i * 12, cy, { steps: 2 });
    await page.mouse.up();
  } else {
    const cdp = await ctx.newCDPSession(page);
    await cdp.send('Input.dispatchTouchEvent', { type: 'touchStart', touchPoints: [{ x: cx, y: cy }] });
    for (let i = 1; i <= 10; i++) await cdp.send('Input.dispatchTouchEvent', { type: 'touchMove', touchPoints: [{ x: cx + i * 10, y: cy }] });
    await cdp.send('Input.dispatchTouchEvent', { type: 'touchEnd', touchPoints: [] });
  }
  await page.waitForTimeout(300);
  await shot(name + '-3-afterdrag.png');
  console.log(name, 'errors', errs);
  await ctx.close();
}
await run('desktop', { viewport: { width: 1440, height: 900 } });
await run('mobile', { viewport: { width: 390, height: 844 }, hasTouch: true, isMobile: true, deviceScaleFactor: 2 });
await browser.close();
