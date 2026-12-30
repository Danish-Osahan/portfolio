
import { chromium } from '/tmp/pw-runner/node_modules/playwright/index.mjs';
import fs from 'fs';
const out = '/workspace/portfolio-src/audit';
const targets = { live: 'https://danishosahan.netlify.app/', local: 'http://localhost:4317/' };
const only = process.argv[2];
const browser = await chromium.launch({ executablePath: '/usr/bin/google-chrome', args: ['--use-gl=angle', '--use-angle=swiftshader', '--enable-unsafe-swiftshader', '--ignore-gpu-blocklist'] });
const results = fs.existsSync(out + '/metrics-raw.json') ? JSON.parse(fs.readFileSync(out + '/metrics-raw.json')) : {};
for (const [tn, url] of Object.entries(targets)) {
  for (const vn of ['desktop', 'mobile']) {
    const key = tn + '-' + vn;
    if (only && key !== only) continue;
    const vp = vn === 'desktop' ? { viewport: { width: 1440, height: 900 } } : { viewport: { width: 390, height: 844 }, deviceScaleFactor: 2, isMobile: true, hasTouch: true };
    const ctx = await browser.newContext(vp);
    const page = await ctx.newPage();
    const cdp = await ctx.newCDPSession(page);
    await cdp.send('Network.enable');
    if (vn === 'mobile') {
      await cdp.send('Network.emulateNetworkConditions', { offline: false, latency: 150, downloadThroughput: 1.6 * 1024 * 1024 / 8, uploadThroughput: 750 * 1024 / 8 });
      await cdp.send('Emulation.setCPUThrottlingRate', { rate: 4 });
    }
    const errors = [];
    page.on('console', m => { if (m.type() === 'error') errors.push(m.text().slice(0, 200)); });
    page.on('pageerror', e => errors.push('pageerror: ' + String(e).slice(0, 200)));
    page.on('requestfailed', r => errors.push('failed: ' + r.url().slice(0, 120) + ' ' + (r.failure()?.errorText || '')));
    await page.addInitScript(() => {
      window.__m = { lcp: 0, lcpEl: '', cls: 0, longtasks: [], fcp: 0 };
      new PerformanceObserver(l => { for (const e of l.getEntries()) { window.__m.lcp = e.startTime; window.__m.lcpEl = (e.element && (e.element.tagName + ' ' + (e.element.textContent||'').slice(0,40))) || e.url || ''; } }).observe({ type: 'largest-contentful-paint', buffered: true });
      new PerformanceObserver(l => { for (const e of l.getEntries()) { if (!e.hadRecentInput) window.__m.cls += e.value; } }).observe({ type: 'layout-shift', buffered: true });
      new PerformanceObserver(l => { for (const e of l.getEntries()) window.__m.longtasks.push([Math.round(e.startTime), Math.round(e.duration)]); }).observe({ type: 'longtask', buffered: true });
      new PerformanceObserver(l => { for (const e of l.getEntries()) if (e.name === 'first-contentful-paint') window.__m.fcp = e.startTime; }).observe({ type: 'paint', buffered: true });
    });
    await page.goto(url, { waitUntil: 'load', timeout: 120000 });
    await page.waitForTimeout(vn === 'mobile' ? 12000 : 8000);
    const load = await page.evaluate(() => ({ ...window.__m }));
    const initial = await page.evaluate(() => performance.getEntriesByType('resource').map(r => ({ n: r.name.replace(location.origin, ''), t: r.initiatorType, size: r.encodedBodySize, transfer: r.transferSize })));
    const height = await page.evaluate(() => document.documentElement.scrollHeight);
    for (let y = 0; y < height; y += Math.round(vp.viewport.height * 0.5)) {
      await page.evaluate((yy) => window.scrollTo(0, yy), y);
      await page.waitForTimeout(600);
    }
    await page.waitForTimeout(4000);
    const after = await page.evaluate(() => ({ cls: window.__m.cls, longtasks: window.__m.longtasks, res: performance.getEntriesByType('resource').map(r => ({ n: r.name.replace(location.origin, ''), t: r.initiatorType, size: r.encodedBodySize, transfer: r.transferSize })), canvases: document.querySelectorAll('canvas').length, videos: [...document.querySelectorAll('video')].map(v => v.currentSrc) }));
    const tbt = load.longtasks.filter(([s]) => s >= load.fcp).reduce((a, [, d]) => a + Math.max(0, d - 50), 0);
    results[key] = { throttle: vn === 'mobile' ? 'mobile: 4x CPU, ~1.6Mbps/150ms' : 'none (desktop, unthrottled)', fcp: Math.round(load.fcp), lcp: Math.round(load.lcp), lcpEl: load.lcpEl, clsLoad: +load.cls.toFixed(3), clsAfterScroll: +after.cls.toFixed(3), tbtApprox: Math.round(tbt), longtasksLoad: load.longtasks, longtasksAfter: after.longtasks.length, pageHeight: height, initial, after: after.res, canvases: after.canvases, errors: [...new Set(errors)].slice(0, 25) };
    fs.writeFileSync(out + '/metrics-raw.json', JSON.stringify(results, null, 1));
    console.log(key, 'done');
    await ctx.close();
  }
}
await browser.close();
