import { chromium } from '/workspace/carrerOps/career-ops/node_modules/playwright/index.mjs';
const [,, w, h, mobile, prefix] = process.argv;
const b = await chromium.launch({ executablePath: '/usr/bin/google-chrome', args: ['--use-gl=angle', '--use-angle=swiftshader', '--enable-unsafe-swiftshader'] });
const ctx = await b.newContext({ viewport: { width: +w, height: +h }, deviceScaleFactor: 1, hasTouch: !!mobile, isMobile: !!mobile });
const p = await ctx.newPage();
const errs = [];
p.on('console', (m) => { if (m.type() === 'error' || m.type()==='warning') errs.push(m.type()+': '+m.text()); });
p.on('pageerror', (e) => errs.push(String(e)));
await p.goto('http://localhost:4173/', { waitUntil: 'networkidle' });
await p.click('.btn.play');
await p.waitForSelector('.gl.show', { timeout: 30000 });
await p.waitForTimeout(2000);
const names = ['ProfinWealth','Wysely','MedSaver','Snack Jam','Prompt Injection','Threads Clone','YC Directory'];
for (const n of names) {
  // spin until label visible
  for (let k = 0; k < 12; k++) {
    const lab = p.locator('.lbl', { hasText: n });
    if (await lab.count() && await lab.first().isVisible()) { try { await lab.first().click({ timeout: 2000 }); break; } catch {} }
    const cx = +w/2, cy = +h * 0.6;
    await p.mouse.move(cx + 80, cy); await p.mouse.down(); await p.mouse.move(cx - 80, cy, { steps: 8 }); await p.mouse.up();
    await p.waitForTimeout(900);
  }
  await p.waitForTimeout(700);
  if (n === 'MedSaver') await p.screenshot({ path: prefix + '-panel.png' });
  if (n === 'Snack Jam') await p.screenshot({ path: prefix + '-panel-mid.png' });
  console.log(n, await p.textContent('.coins'), 'panel', await p.locator('.panel').count());
  await p.keyboard.press('Escape');
  await p.waitForTimeout(500);
}
await p.waitForTimeout(1500);
await p.screenshot({ path: prefix + '-night-contact.png' });
console.log('contact panel', await p.locator('.contact-pop').count());
await p.keyboard.press('Escape');
await p.waitForTimeout(500);
await p.screenshot({ path: prefix + '-night.png' });
console.log('errors', JSON.stringify(errs));
await b.close();
