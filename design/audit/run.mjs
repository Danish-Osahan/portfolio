
import { chromium } from '/tmp/pw-runner/node_modules/playwright/index.mjs';
import fs from 'fs';
const out = '/workspace/portfolio-src/audit';
const targets = { live: 'https://danishosahan.netlify.app/', local: 'http://localhost:4317/' };
const vps = {
  desktop: { viewport: { width: 1440, height: 900 }, deviceScaleFactor: 1 },
  mobile: { viewport: { width: 390, height: 844 }, deviceScaleFactor: 2, isMobile: true, hasTouch: true,
    userAgent: 'Mozilla/5.0 (Linux; Android 13; Pixel 7) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120 Mobile Safari/537.36' },
};
const browser = await chromium.launch({ executablePath: '/usr/bin/google-chrome', args: ['--use-gl=angle', '--use-angle=swiftshader', '--enable-unsafe-swiftshader', '--ignore-gpu-blocklist'] });
const results = {};
for (const [tn, url] of Object.entries(targets)) {
  for (const [vn, vp] of Object.entries(vps)) {
    const ctx = await browser.newContext(vp);
    const page = await ctx.newPage();
    const reqs = [];
    page.on('response', async (res) => {
      try { const h = res.headers(); reqs.push({ url: res.url(), status: res.status(), type: res.request().resourceType(), len: Number(h['content-length'] || 0), enc: h['content-encoding'] || '' }); } catch {}
    });
    const errors = [];
    page.on('console', m => { if (m.type() === 'error' || m.type() === 'warning') errors.push(m.type() + ': ' + m.text().slice(0, 200)); });
    page.on('pageerror', e => errors.push('pageerror: ' + String(e).slice(0, 200)));
    await page.addInitScript(() => {
      window.__m = { lcp: 0, lcpEl: '', cls: 0, longtasks: [], fcp: 0 };
      new PerformanceObserver(l => { for (const e of l.getEntries()) { window.__m.lcp = e.startTime; window.__m.lcpEl = (e.element && (e.element.tagName + '.' + (e.element.className||'').toString().slice(0,60))) || e.url || ''; } }).observe({ type: 'largest-contentful-paint', buffered: true });
      new PerformanceObserver(l => { for (const e of l.getEntries()) { if (!e.hadRecentInput) window.__m.cls += e.value; } }).observe({ type: 'layout-shift', buffered: true });
      new PerformanceObserver(l => { for (const e of l.getEntries()) window.__m.longtasks.push([Math.round(e.startTime), Math.round(e.duration)]); }).observe({ type: 'longtask', buffered: true });
      new PerformanceObserver(l => { for (const e of l.getEntries()) if (e.name === 'first-contentful-paint') window.__m.fcp = e.startTime; }).observe({ type: 'paint', buffered: true });
    });
    const t0 = Date.now();
    await page.goto(url, { waitUntil: 'load', timeout: 90000 });
    await page.waitForTimeout(8000);
    const loadMetrics = await page.evaluate(() => ({ ...window.__m, nav: performance.getEntriesByType('navigation')[0]?.toJSON(), res: performance.getEntriesByType('resource').map(r => ({ n: r.name.replace(location.origin, ''), t: r.initiatorType, size: r.encodedBodySize, transfer: r.transferSize, dur: Math.round(r.duration) })) }));
    const initialReqs = reqs.length;
    await page.screenshot({ path: `${out}/${tn}-${vn}-atf.png` });
    // scroll through the page slowly to trigger lazy sections
    const height = await page.evaluate(() => document.documentElement.scrollHeight);
    const vh = vp.viewport.height;
    for (let y = 0; y < height; y += Math.round(vh * 0.6)) {
      await page.evaluate((yy) => window.scrollTo(0, yy), y);
      await page.waitForTimeout(700);
    }
    await page.evaluate(() => window.scrollTo(0, document.documentElement.scrollHeight));
    await page.waitForTimeout(3000);
    const afterScroll = await page.evaluate(() => ({ ...window.__m, height: document.documentElement.scrollHeight, res: performance.getEntriesByType('resource').map(r => ({ n: r.name.replace(location.origin, ''), t: r.initiatorType, size: r.encodedBodySize, transfer: r.transferSize })) }));
    await page.evaluate(() => window.scrollTo(0, 0));
    await page.waitForTimeout(1500);
    await page.screenshot({ path: `${out}/${tn}-${vn}-full.png`, fullPage: true });
    // section shots
    for (const id of ['about', 'work', 'experience', 'contact']) {
      const ok = await page.evaluate((i) => { const el = document.getElementById(i); if (!el) return false; el.scrollIntoView(); return true; }, id);
      if (ok) { await page.waitForTimeout(2500); await page.screenshot({ path: `${out}/${tn}-${vn}-${id}.png` }); }
    }
    // hero mid-scroll (sequence)
    await page.evaluate(() => window.scrollTo(0, window.innerHeight * 1.6));
    await page.waitForTimeout(2000);
    await page.screenshot({ path: `${out}/${tn}-${vn}-hero-mid.png` });
    const tbt = loadMetrics.longtasks.filter(([s]) => s >= loadMetrics.fcp).reduce((a, [, d]) => a + Math.max(0, d - 50), 0);
    results[`${tn}-${vn}`] = { fcp: Math.round(loadMetrics.fcp), lcp: Math.round(loadMetrics.lcp), lcpEl: loadMetrics.lcpEl, clsLoad: +loadMetrics.cls.toFixed(3), clsAfterScroll: +afterScroll.cls.toFixed(3), tbtApprox: Math.round(tbt), longtasks: loadMetrics.longtasks, pageHeight: afterScroll.height, initialReqs, totalReqs: reqs.length, errors: [...new Set(errors)].slice(0, 20), resourcesAfterScroll: afterScroll.res };
    await ctx.close();
  }
}
await browser.close();
fs.writeFileSync(out + '/metrics-raw.json', JSON.stringify(results, null, 1));
for (const [k, v] of Object.entries(results)) console.log(k, JSON.stringify({ fcp: v.fcp, lcp: v.lcp, lcpEl: v.lcpEl, clsLoad: v.clsLoad, clsAfter: v.clsAfterScroll, tbt: v.tbtApprox, h: v.pageHeight, reqs: v.totalReqs, errors: v.errors }));
