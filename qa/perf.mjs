import { chromium } from '/workspace/carrerOps/career-ops/node_modules/playwright/index.mjs';
const b = await chromium.launch({ executablePath: '/usr/bin/google-chrome', args: ['--use-gl=angle', '--use-angle=swiftshader', '--enable-unsafe-swiftshader'] });
for (const mobile of [true, false]) {
  const ctx = await b.newContext(mobile ? { viewport: { width: 390, height: 844 }, deviceScaleFactor: 2, hasTouch: true, isMobile: true } : { viewport: { width: 1440, height: 900 } });
  const p = await ctx.newPage();
  const cdp = await ctx.newCDPSession(p);
  if (mobile) {
    await cdp.send('Network.emulateNetworkConditions', { offline: false, latency: 150, downloadThroughput: 1.6*1024*1024/8, uploadThroughput: 750*1024/8 });
    await cdp.send('Emulation.setCPUThrottlingRate', { rate: 4 });
  }
  await p.addInitScript(() => { window.__lcp = 0; new PerformanceObserver((l) => { for (const e of l.getEntries()) window.__lcp = e.startTime; }).observe({ type: 'largest-contentful-paint', buffered: true }); });
  const sizes = [];
  p.on('response', async (r) => { try { const buf = await r.body(); sizes.push([r.url().replace(/^http:\/\/localhost:4173/, ''), buf.length, r.headers()['content-encoding'] || '']); } catch {} });
  await p.goto('http://localhost:4173/', { waitUntil: 'networkidle' });
  await p.waitForTimeout(1500);
  const lcp = await p.evaluate(() => window.__lcp);
  const first = sizes.slice();
  await p.click('.btn.play');
  await p.waitForSelector('.gl.show', { timeout: 60000 });
  await p.waitForTimeout(2000);
  const after = sizes.slice(first.length);
  const sum = (a) => a.reduce((s, x) => s + x[1], 0);
  console.log(mobile ? 'MOBILE throttled' : 'DESKTOP', 'LCP ms', Math.round(lcp), 'first-load bytes', sum(first), 'after-play bytes', sum(after));
  console.log(' first:', JSON.stringify(first));
  console.log(' play:', JSON.stringify(after));
  await ctx.close();
}
// webgl fallback + reduced motion
const ctx = await b.newContext({ viewport: { width: 390, height: 844 } });
const p = await ctx.newPage();
await p.addInitScript(() => { const g = HTMLCanvasElement.prototype.getContext; HTMLCanvasElement.prototype.getContext = function (t, ...a) { if (String(t).includes('webgl')) return null; return g.call(this, t, ...a); }; });
await p.goto('http://localhost:4173/', { waitUntil: 'networkidle' });
await p.click('.btn.play');
await p.waitForTimeout(1500);
console.log('no-webgl scrollY', await p.evaluate(() => scrollY), 'hint', await p.locator('text=3D isn’t available').count());
await ctx.close();
const ctx2 = await b.newContext({ viewport: { width: 390, height: 844 }, reducedMotion: 'reduce' });
const p2 = await ctx2.newPage();
const errs = [];
p2.on('pageerror', (e) => errs.push(String(e)));
await p2.goto('http://localhost:4173/work/wysely', { waitUntil: 'networkidle' });
console.log('deep link title', await p2.title(), 'reduced errors', JSON.stringify(errs));
await b.close();
