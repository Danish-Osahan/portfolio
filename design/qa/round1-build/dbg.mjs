import { chromium } from '/workspace/carrerOps/career-ops/node_modules/playwright/index.mjs';
const b = await chromium.launch({ executablePath: '/usr/bin/google-chrome', args: ['--use-gl=angle', '--use-angle=swiftshader', '--enable-unsafe-swiftshader'] });
const p = await b.newPage({ viewport: { width: 1440, height: 900 } });
await p.goto('http://localhost:4173/', { waitUntil: 'networkidle' });
await p.click('.btn.play');
await p.waitForSelector('.gl.show', { timeout: 30000 });
await p.waitForTimeout(1500);
console.log(await p.evaluate(() => { const c = document.querySelector('canvas.gl'); const r = c.getBoundingClientRect(); const s = document.querySelector('.stage').getBoundingClientRect(); return JSON.stringify({ canvas: [r.x, r.y, r.width, r.height], attr: [c.width, c.height], stage: [s.width, s.height], dpr: devicePixelRatio }); }));
await b.close();
