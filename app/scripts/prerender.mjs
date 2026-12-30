// Writes static HTML per route so the first paint and link previews don't need JS.
import { chromium } from '/workspace/carrerOps/career-ops/node_modules/playwright/index.mjs';
import { preview } from 'vite';
import { mkdirSync, writeFileSync, readFileSync } from 'node:fs';
const ids = ['profinwealth', 'wysely', 'medsaver', 'snackjam', 'promptinjection', 'threads', 'ycdir'];
const ROOT = '<div id="root"></div>';
const esc = (s) => s.replace(/&/g, '&amp;').replace(/"/g, '&quot;').replace(/</g, '&lt;');
const server = await preview({ preview: { port: 4199, strictPort: true } });
const b = await chromium.launch({ executablePath: '/usr/bin/google-chrome' });
const p = await b.newPage({ viewport: { width: 390, height: 844 } });
const base = readFileSync('dist/index.html', 'utf8');
for (const id of ids) {
  await p.goto('http://localhost:4199/work/' + id, { waitUntil: 'networkidle' });
  await p.waitForTimeout(400);
  const meta = await p.evaluate(() => ({ title: document.title, desc: document.querySelector('meta[name=description]')?.content || '', body: document.getElementById('root').innerHTML }));
  const url = 'https://danishosahan.netlify.app/work/' + id;
  const html = base.replace(/<title>[^<]*<\/title>/, '<title>' + esc(meta.title) + '</title>')
    .replace(/(<meta name="description" content=")[^"]*/, '$1' + esc(meta.desc))
    .replace(/(<meta property="og:title" content=")[^"]*/, '$1' + esc(meta.title))
    .replace(/(<meta property="og:description" content=")[^"]*/, '$1' + esc(meta.desc))
    .replace(/(<meta property="og:url" content=")[^"]*/, '$1' + url)
    .replace(/(<link rel="canonical" href=")[^"]*/, '$1' + url)
    .replace(ROOT, '<div id="root">' + meta.body + '</div>');
  mkdirSync('dist/work/' + id, { recursive: true });
  writeFileSync('dist/work/' + id + '/index.html', html);
  console.log(id, '|', meta.title);
}
await p.goto('http://localhost:4199/', { waitUntil: 'networkidle' });
const home = await p.evaluate(() => document.getElementById('root').innerHTML);
writeFileSync('dist/index.html', base.replace(ROOT, '<div id="root">' + home + '</div>'));
console.log('home prerendered', home.length, 'chars');
await b.close();
server.httpServer.close();
