import { chromium } from '/workspace/carrerOps/career-ops/node_modules/playwright/index.mjs';
const [,, file, out, w, h, dsf] = process.argv;
const b = await chromium.launch({ executablePath: '/usr/bin/google-chrome' });
const p = await b.newPage({ viewport: { width: +w, height: +h }, deviceScaleFactor: +(dsf || 1) });
await p.goto('file://' + file);
await p.evaluate(() => document.fonts.ready);
await p.waitForTimeout(800);
await p.screenshot({ path: out });
await b.close();
