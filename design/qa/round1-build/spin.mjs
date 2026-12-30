import { chromium } from '/workspace/carrerOps/career-ops/node_modules/playwright/index.mjs';
const url = process.argv[2] || 'http://localhost:4173/';
const b = await chromium.launch({ executablePath: '/usr/bin/google-chrome', args: ['--use-gl=angle', '--use-angle=swiftshader', '--enable-unsafe-swiftshader'] });
async function run(mobile) {
  const ctx = await b.newContext(mobile ? { viewport: { width: 390, height: 844 }, hasTouch: true, isMobile: true } : { viewport: { width: 1440, height: 900 } });
  const p = await ctx.newPage();
  const errs = [];
  p.on('pageerror', e => errs.push(String(e)));
  p.on('console', m => { if (m.type()==='error') errs.push(m.text()); });
  await p.goto(url, { waitUntil: 'networkidle' });
  await p.click('.btn.play');
  await p.waitForSelector('.gl.show', { timeout: 60000 });
  await p.waitForTimeout(1500);
  const tag = mobile ? 'mobile' : 'desktop';
  const btn = await p.textContent('.btn.play');
  console.log(tag, 'button label:', btn);
  // what is on top at planet center
  const cx = mobile ? 195 : 1000, cy = mobile ? 480 : 450;
  console.log(tag, 'element at planet', await p.evaluate(([x,y]) => { const e = document.elementFromPoint(x,y); return e && (e.tagName + '.' + e.className); }, [cx, cy]));
  const shot = async (n) => p.screenshot({ path: 'spin-' + tag + '-' + n + '.png', clip: mobile ? {x:0,y:300,width:390,height:330} : {x:560,y:80,width:880,height:760} });
  await shot('0');
  if (mobile) {
    const cdp = await ctx.newCDPSession(p);
    await cdp.send('Input.dispatchTouchEvent', { type: 'touchStart', touchPoints: [{ x: cx + 70, y: cy }] });
    for (let i = 1; i <= 10; i++) { await cdp.send('Input.dispatchTouchEvent', { type: 'touchMove', touchPoints: [{ x: cx + 70 - i * 14, y: cy }] }); await p.waitForTimeout(16); }
    await cdp.send('Input.dispatchTouchEvent', { type: 'touchEnd', touchPoints: [] });
  } else {
    await p.mouse.move(cx + 120, cy); await p.mouse.down(); await p.mouse.move(cx - 120, cy, { steps: 20 }); await p.mouse.up();
  }
  await p.waitForTimeout(300);
  await shot('1-drag');
  await p.waitForTimeout(1500);
  await shot('2-after');
  // click the spin button
  await p.click('.btn.play');
  await p.waitForTimeout(300);
  await shot('3-btn');
  await p.waitForTimeout(1200);
  await shot('4-btn-after');
  console.log(tag, 'errors', JSON.stringify(errs));
  await ctx.close();
}
await run(false); await run(true);
await b.close();
