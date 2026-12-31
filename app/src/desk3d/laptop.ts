// The about page, painted as an editor window onto the laptop screen.
import { timeline, skills } from '../data';

type Line = { t: string; c: string; f?: 'h1' | 'h2' | 'body' | 'mono' };

export async function paintAbout(cv: HTMLCanvasElement, mobile: boolean) {
  await Promise.all([document.fonts.load('600 40px Geist'), document.fonts.load('400 20px GeistMono')]).catch(() => {});
  const W = (cv.width = 1600), H = (cv.height = 1028);
  const g = cv.getContext('2d')!;
  const S = mobile ? 1.35 : 1; // the laptop is small on a phone screen: bigger type, fewer lines
  const now = timeline.find((r) => r.id === 'engineer')!;

  // window chrome
  g.fillStyle = '#101214'; g.fillRect(0, 0, W, H);
  g.fillStyle = '#1a1d21'; g.fillRect(0, 0, W, 64);
  ['#ff5f57', '#febc2e', '#28c840'].forEach((c, i) => { g.fillStyle = c; g.beginPath(); g.arc(40 + i * 34, 32, 10, 0, 7); g.fill(); });
  g.fillStyle = '#101214'; g.fillRect(170, 14, 230, 50);
  g.font = '400 22px GeistMono'; g.fillStyle = '#d8d4c8'; g.fillText('about.md', 196, 46);
  g.fillStyle = '#6f746d'; g.fillText('work.tsx', 440, 46);

  const lines: Line[] = [
    { t: '# Danishpreet Singh', c: '#f2ede2', f: 'h1' },
    { t: 'React Native & React developer · Amritsar, Punjab', c: '#ffb067', f: 'mono' },
    { t: '', c: '' },
    { t: 'I build React Native apps. I wrote ProfinWealth and Wysely on my own, and both are live on Google Play.', c: '#d8d4c8', f: 'body' },
    { t: '', c: '' },
    { t: '## Now', c: '#ffb067', f: 'h2' },
    { t: `${now.title}, ${now.where}. ${now.when}.`, c: '#d8d4c8', f: 'body' },
    { t: '', c: '' },
    { t: '## Tools', c: '#ffb067', f: 'h2' },
    ...skills.slice(0, mobile ? 2 : 3).map(([k, v]) => ({ t: `${k}: ${v.join(', ')}`, c: '#b9bcb3', f: 'body' as const })),
    { t: '', c: '' },
    { t: '> Open the top drawer to see the phones I test on.', c: '#7fd18b', f: 'mono' },
  ];

  const x0 = 120, maxW = W - x0 - 90;
  let y = 130, n = 1;
  const font = (f?: Line['f']) =>
    f === 'h1' ? `600 ${76 * S}px Geist` : f === 'h2' ? `600 ${34 * S}px Geist` : f === 'mono' ? `400 ${26 * S}px GeistMono` : `400 ${30 * S}px Geist`;
  for (const l of lines) {
    g.font = font(l.f);
    const lh = (l.f === 'h1' ? 92 : l.f === 'h2' ? 52 : 44) * S;
    const rows = wrap(g, l.t, maxW);
    for (const r of rows.length ? rows : ['']) {
      if (y > H - 40) return;
      g.font = `400 ${20 * S}px GeistMono`; g.fillStyle = '#3d423e'; g.textAlign = 'right'; g.fillText(String(n++), x0 - 34, y);
      g.textAlign = 'left'; g.font = font(l.f); g.fillStyle = l.c; g.fillText(r, x0, y);
      y += r ? lh : lh * 0.55;
    }
  }
  // cursor at the end of the last line
  g.fillStyle = '#ffb067'; g.fillRect(x0, y - 32 * S, 14 * S, 34 * S);
}

function wrap(g: CanvasRenderingContext2D, text: string, max: number) {
  const out: string[] = []; let cur = '';
  for (const w of text.split(' ')) {
    const t = cur ? cur + ' ' + w : w;
    if (g.measureText(t).width > max && cur) { out.push(cur); cur = w; } else cur = t;
  }
  if (cur) out.push(cur);
  return out;
}
