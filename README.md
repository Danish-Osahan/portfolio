# Pocket Planet · Danishpreet Singh's portfolio

A portfolio built as one small planet. Seven projects are seven landmarks; visiting a landmark collects its coin, and the sky turns from warm dusk to deep night as the coins add up. Below the planet, the same site continues as a scrolling portfolio.

Live site: https://danishosahan.netlify.app

## Structure

1. **Planet hero.** A plain HTML/CSS first screen (poster render of the planet) with Play and "Skip to the portfolio". Play lazy-loads Three.js and the planet. Drag or swipe to spin it, tap a landmark to open its project panel, which links to the full case study. At 7/7 coins the beacons light up and a "Say hello." panel appears.
2. **Selected Work.** One rich section per project with real screens in phone frames, the problem, what I did, the stack, results and links, plus a small Blender-rendered landmark as its emblem. ProfinWealth and Wysely sit under "Built at Laurasia and Gondwana Consultancy".
3. **Experience** timeline, **Skills**, **About**, **Contact** with CV download.
4. **Case studies** at `/work/<project>`: `profinwealth`, `wysely`, `medsaver`, `snackjam`, `promptinjection`, `threads`, `ycdir`.

"Skip to the portfolio" scrolls to Selected Work. The sky also moves from dusk to night as you scroll down the page. Sections reveal subtly on scroll. `prefers-reduced-motion` disables motion, and browsers without WebGL fall back to the scrolling portfolio.

## Stack

- Vite + React + TypeScript
- Three.js (vanilla, dynamically imported on Play)
- Blender 4.2 for the planet, landmarks and emblems; ambient occlusion baked to vertex colours
- Draco-compressed GLB

## Develop

```bash
cd app
npm install
npm run dev
npm run build   # outputs app/dist
```

`assets-src/` holds the Blender scripts that optimise the scene and render the emblems.

## Screenshots

| Dusk | Night, 7/7 coins |
|---|---|
| ![Planet hero at dusk](docs/desktop-planet.png) | ![Night with the contact panel](docs/desktop-night-7of7.png) |

![Selected work](docs/desktop-selected-work.png)
