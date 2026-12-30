import { chromium } from '/workspace/carrerOps/career-ops/node_modules/playwright/index.mjs';
const [,, w, h, mobile, prefix] = process.argv;
const b = await chromium.launch({ executablePath: '/usr/bin/google-chrome', args: ['--use-gl=angle', '--use-angle=swiftshader', '--enable-unsafe-swiftshader'] });
const ctx = await b.newContext({ viewport: { width: +w, height: +h }, deviceScaleFactor: 1, hasTouch: !!mobile, isMobile: !!mobile });
const p = await ctx.newPage();
const errs = [];
p.on('console', (m) => { if (m.type() === 'error' || m.type()==='warning') errs.push(m.type()+': '+m.text()); });
p.on('pageerror', (e) => errs.push(String(e)));
await p.goto('https://6b34d54f2810b62f50556326--danishosahan.netlify.app/', { waitUntil: 'networkidle' });
await p.click('.btn.skip');
await p.waitForTimeout(1500);
console.log('skip scrollY', await p.evaluate(() => scrollY), 'work top', await p.evaluate(() => document.getElementById('work').getBoundingClientRect().top));
for (const id of ['work','p-profinwealth','p-medsaver','p-snackjam','p-promptinjection','p-threads','p-ycdir','experience','skills','about','contact']) {
  await p.evaluate((id) => { const e = document.getElementById(id); scrollTo({top: e.getBoundingClientRect().top + scrollY - 20, behavior:'instant'}); }, id);
  await p.waitForTimeout(1200);
  await p.screenshot({ path: prefix + '-sec-' + id + '.png' });
}
await p.goto('https://6b34d54f2810b62f50556326--danishosahan.netlify.app/work/medsaver', { waitUntil: 'networkidle' });
await p.waitForTimeout(1200);
await p.screenshot({ path: prefix + '-case-medsaver.png' });
await p.evaluate(() => scrollTo({top: document.body.scrollHeight, behavior:'instant'}));
await p.waitForTimeout(1200);
await p.screenshot({ path: prefix + '-case-medsaver-bottom.png' });
console.log('errors', JSON.stringify(errs));
await b.close();
