
import { chromium } from '/tmp/pw-runner/node_modules/playwright/index.mjs';
const browser = await chromium.launch({ executablePath: '/usr/bin/google-chrome', args: ['--use-gl=angle','--use-angle=swiftshader','--enable-unsafe-swiftshader'] });
const ctx = await browser.newContext({ viewport: { width: 390, height: 844 }, deviceScaleFactor: 2, isMobile: true, hasTouch: true });
const page = await ctx.newPage();
const cdp = await ctx.newCDPSession(page);
await cdp.send('Network.enable');
await cdp.send('Network.setCacheDisabled', { cacheDisabled: true });
const seen = [];
cdp.on('Network.responseReceived', e => seen.push(e.response.url.replace('https://danishosahan.netlify.app','') + ' ' + e.type));
await page.addInitScript(() => {
  window.__ls = [];
  new PerformanceObserver(l => { for (const e of l.getEntries()) window.__ls.push({ t: Math.round(e.startTime), v: +e.value.toFixed(3), input: e.hadRecentInput, src: (e.sources||[]).map(s => (s.node && (s.node.tagName + '#' + (s.node.id||'') + '.' + String(s.node.className||'').slice(0,50))) || '?') }); }).observe({ type: 'layout-shift', buffered: true });
});
await page.goto('https://danishosahan.netlify.app/', { waitUntil: 'load' });
await page.waitForTimeout(6000);
const h = await page.evaluate(() => document.documentElement.scrollHeight);
for (let y = 0; y < h; y += 400) { await page.evaluate(yy => window.scrollTo(0, yy), y); await page.waitForTimeout(700); }
await page.waitForTimeout(3000);
const ls = await page.evaluate(() => window.__ls);
console.log('network responses', seen.length, 'sequence', seen.filter(s => s.includes('/sequence/')).length, 'mp4', seen.filter(s=>s.includes('.mp4')).length);
console.log('shifts', JSON.stringify(ls, null, 0));
const canv = await page.evaluate(() => [...document.querySelectorAll('canvas')].map(c => c.width + 'x' + c.height + ' parent:' + (c.parentElement?.className||'').toString().slice(0,60)));
console.log('canvases', canv);
await browser.close();
