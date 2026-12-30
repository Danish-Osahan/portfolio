import { chromium } from '/workspace/carrerOps/career-ops/node_modules/playwright/index.mjs';
const b = await chromium.launch({ executablePath: '/usr/bin/google-chrome', args: ['--use-gl=angle', '--use-angle=swiftshader', '--enable-unsafe-swiftshader'] });
const ctx = await b.newContext({ viewport: { width: 1440, height: 900 }, recordVideo: { dir: '/workspace/portfolio-planet/qa/video', size: { width: 1440, height: 900 } } });
const p = await ctx.newPage();
await p.goto('http://localhost:4173/', { waitUntil: 'networkidle' });
await p.waitForTimeout(1500);
await p.click('.btn.play');
await p.waitForSelector('.gl.show', { timeout: 30000 });
await p.waitForTimeout(2000);
// drag spin
await p.mouse.move(1000, 500); await p.mouse.down(); await p.mouse.move(760, 520, { steps: 30 }); await p.mouse.up();
await p.waitForTimeout(1800);
const names = ['ProfinWealth','Wysely','MedSaver','Snack Jam','Prompt Injection','Threads Clone','YC Directory'];
for (const n of names) {
  for (let k = 0; k < 12; k++) {
    const lab = p.locator('.lbl', { hasText: n });
    if (await lab.count() && await lab.first().isVisible()) { try { await lab.first().dispatchEvent('click'); break; } catch {} }
    await p.mouse.move(1050, 520); await p.mouse.down(); await p.mouse.move(880, 520, { steps: 10 }); await p.mouse.up();
    await p.waitForTimeout(900);
  }
  await p.waitForTimeout(n === 'MedSaver' ? 2200 : 900);
  await p.keyboard.press('Escape');
  await p.waitForTimeout(500);
}
await p.waitForTimeout(2500);
await p.keyboard.press('Escape');
await p.waitForTimeout(1200);
for (let y = 0; y < 14; y++) { await p.mouse.wheel(0, 700); await p.waitForTimeout(450); }
await p.waitForTimeout(800);
await p.goto('http://localhost:4173/work/medsaver', { waitUntil: 'networkidle' });
await p.waitForTimeout(1500);
await p.mouse.wheel(0, 900); await p.waitForTimeout(1200);
await ctx.close();
await b.close();
