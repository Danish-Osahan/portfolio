import { chromium } from '/workspace/carrerOps/career-ops/node_modules/playwright/index.mjs';
const b = await chromium.launch({ executablePath: '/usr/bin/google-chrome', args: ['--use-gl=angle', '--use-angle=swiftshader', '--enable-unsafe-swiftshader'] });
const ctx = await b.newContext({ viewport: { width: 390, height: 844 }, hasTouch: true, isMobile: true, reducedMotion: 'reduce' });
const p = await ctx.newPage();
await p.goto('http://localhost:4173/', { waitUntil: 'networkidle' });
console.log('before play, label:', await p.textContent('.btn.play'));
await p.tap('.btn.play');
await p.waitForSelector('.gl.show', { timeout: 60000 });
await p.waitForTimeout(1500);
await p.screenshot({ path: 'btn-a.png' });
await p.tap('.btn.play');
await p.waitForTimeout(1500);
await p.screenshot({ path: 'btn-b.png' });
console.log('after play, label:', await p.textContent('.btn.play'), 'disabled:', await p.isDisabled('.btn.play'));
const cdp = await ctx.newCDPSession(p);
// vertical swipe on planet
await cdp.send('Input.dispatchTouchEvent', { type: 'touchStart', touchPoints: [{ x: 195, y: 420 }] });
for (let i = 1; i <= 10; i++) { await cdp.send('Input.dispatchTouchEvent', { type: 'touchMove', touchPoints: [{ x: 195, y: 420 + i * 12 }] }); await p.waitForTimeout(16); }
await cdp.send('Input.dispatchTouchEvent', { type: 'touchEnd', touchPoints: [] });
await p.waitForTimeout(500);
await p.screenshot({ path: 'btn-c.png' });
console.log('scrollY after vertical swipe', await p.evaluate(() => scrollY));
await b.close();
