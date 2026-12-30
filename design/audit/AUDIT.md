# Portfolio audit: danishosahan.netlify.app

Audited 30 Dec 2026, 12:30–13:10 IST. Nothing was changed. The source copy at `/workspace/portfolio-src/Portfolio` was left as it was. The build ran in a separate copy, `/workspace/portfolio-src/build-copy`.

## 1. What is there

**Stack.** Vite 5, React 18 (plain JSX, no TypeScript), Tailwind 3. Animation uses `motion` (Framer Motion), GSAP, and Lenis for smooth scroll. 3D uses three 0.170 with React Three Fiber and drei. The About globe uses `react-globe.gl`. The contact form uses EmailJS. `leva` and `maath` are listed as dependencies but nothing imports them.

**Page order** (`src/App.jsx`):
1. **Navbar:** "Danish Osahan" next to a pulsing green dot, then Home / About / Work / Contact.
2. **Hero:** a pinned section 320vh tall. On the left is the copy. On the right is a scroll-scrubbed sequence of 240 JPEG frames (`public/sequence/ezgif-frame-001…240.jpg`, 2560×1440, 13.7 MB) showing a VR headset that comes apart as you scroll. The hint reads "↓ Scroll to disassemble". If the first frame fails to load, `HeroFallback` shows instead: a glass "developer.ts" code window with floating tech chips.
3. **About:** a bento grid of glass cards. It holds a "DO" monogram card with three stat tiles, a Tech Stack card, a spinning night-earth globe ("Remote, across timezones"), a "My passion for coding" card, and an email copy button.
4. **Work:** a carousel of 10 projects ("01 / 10") with a horizontal tab rail. Each project shows a retro 3D computer (`computer.glb`) whose monitor plays the project video, next to a text card with a "Check Live Site" button and a "Watch demo" modal.
5. **Experience:** a Ready Player Me avatar (`avatar.glb` plus idle, salute, clapping and victory FBX animations) that reacts when you hover a role, next to a timeline of 3 roles.
6. **Contact:** an EmailJS form asking for name, email and message.
7. **Footer:** "Built with React & Three.js", plus GitHub and LinkedIn links.

**Site-wide decoration:** a fixed background of drifting green, violet and cyan aurora blobs over a panning cyan grid; a custom dot-and-ring cursor; a scroll progress bar; gradient text that runs green → cyan → violet; animated conic "gradient borders"; glass cards.

**Origin: the JS Mastery 3D portfolio tutorial.** The evidence:
- `clientReviews` still holds the tutorial's fake testimonials, which praise "Adrian" (the tutorial author). They aren't rendered, but they ship in the entry bundle.
- The template assets are all still there: `hacker-room.glb` (2.6 MB), `desk.glb` (1.5 MB), `cube.glb`, `react.glb`, `models/animations/developer.glb`, the desk textures (including `screen.png` at 2.0 MB), `rings.png`, `cube.png`, `terminal.png` (990 KB), `spotlight1–5.png` (about 1.8 MB) and `review1–4.png`.
- `calculateSizes()` (hero model positions), the `.client-*`, `.work-*` and `.hero_tag` CSS, and the tutorial README are all still present.
- The retro computer, the avatar timeline and the globe are the tutorial's signature pieces.

**Dead code:**
- Unused components: `Parallax.jsx` and `CanvasLoader.jsx`.
- Unused constants: `clientReviews` and `calculateSizes`.
- Unused dependencies: `leva` and `maath`.
- Unused public files: the template models and textures above, `assets/avatar.glb` (a duplicate), `assets/Happy Idle.fbx` (1.3 MB), and the figma, notion, framer, instagram, twitter and star icons.
- 254 macOS `._*` AppleDouble files. They add about 56 KB to `dist`, and they make `eslint .` fail with 22 parse errors.
- The only real lint error is a missing prop-type on `NavItems` in `Navbar.jsx`.

**Build.** It succeeds. Chunks (gzip):

| Chunk | Raw | Gzip |
|---|---|---|
| entry | 191 KB | 62 KB |
| three | 688 KB | 178 KB |
| react-three | 816 KB | 256 KB |
| About (includes react-globe.gl) | 1,109 KB | 326 KB |
| animations (gsap) | 71 KB | 28 KB |
| CSS | 45 KB | 8 KB |

`manualChunks` puts `@react-three/fiber` and drei in "react-three", and React and ReactDOM end up in that chunk too. The entry imports React from it, so **three.js and all of R3F/drei (about 416 KB brotli) are module-preloaded on first paint**, even though the hero is a 2D canvas. The live `index.html` confirms this with `modulepreload` for `three-*.js` and `react-three-*.js`.

**Contact form.** EmailJS reads `VITE_APP_EMAILJS_*`, which were not copied, so the form was not tested. One bug: the success reset uses `setTimeout(..., [3000])`, an array that becomes 3000, so it happens to work.

**Head and SEO.** `<title>` is "Danish Osahan". The favicon is the default Vite logo (`vite.svg`, 185 KB, which is oddly large). There is no meta description, no Open Graph or Twitter card, no `robots.txt` and no `sitemap.xml` (both return 404). The font General Sans loads from cdnfonts.com through a CSS `@import`, which blocks rendering.

**Repo.** There is no `.git` in the copy. The remote on the Mac is `DanishOsahan30/Portfolio` (the old work account). He wants it on `Danish-Osahan`.

## 2. Why it reads as "AI slop" / generic

Judged against `/workspace/skills-src/antialgorithm` (SKILL.md and visuals.md):

| Antialgorithm rule | What the current site does |
|---|---|
| "Could this be the answer to a different project?" A good choice could only belong here. | Almost everything could be swapped onto any developer's site: the VR headset, the globe, the avatar, the retro computer, the bento cards. Nothing on the page comes from his own work except the project videos. |
| Visuals: don't use "the look a tool or model would produce with no instructions". The AI finish is "smooth gradients, soft glow, … clean edges, even spacing, one default font, the same polish on all parts". | The site has the full set: three drifting blurred aurora blobs, a faint grid, glassmorphism cards, gradient-clipped headings, gradient borders, glow shadows (`glow-green/cyan/violet`), and pulsing dots. |
| Interfaces: the "default shell … gives it away faster than its colors". | It follows the default developer-portfolio shell: fixed top nav, hero with greeting, gradient keyword and two CTAs, a row of three stat counters, a bento About, a project carousel, a timeline, a contact form. |
| Interfaces: "a row of stat cards … chips … one accent color". | The hero shows "2+ Years · 10+ Apps shipped · 3 Platforms", and About repeats the same three tiles. The fallback hero adds floating chips for React, React Native, SwiftUI and TypeScript. |
| Interfaces: "Layout from the subject. Find the one question the user opens the screen to answer." | A recruiter opens a portfolio to see what he built and how well. The hero instead spends 3.2 screens of scroll on a headset coming apart, which has nothing to do with mobile apps. |
| Interfaces: "Type and color with poster scale … colors … mean something". | The headline is 48 px at most on desktop. The palette is near-black plus neon green #00FFA3, cyan and violet, the stock "cyber" trio. No colour carries meaning. |
| Text: "Hi, I am …", emoji, set phrases that fit any person, big claims with nothing behind them. | "Hi, I am Danish 👋". "Building Mobile & Web experiences that ship". "crafting production apps with clean, high-performance interfaces". "Coding is a journey of discovery for me … leave a meaningful impact." "Whether you're looking to build a new app … I'm here to help." |
| Text: mirrored pairs, threes by habit. | Three stats, shown twice. Three-part subtitles such as "Who I am, the stack I build with, and how I work." |
| "Leave out what has no job." Decoration that only fills space. | The custom cursor, the aurora, the grid, the spinning borders, the "</>" watermark glyph, the avatar that salutes on hover, and the globe. |
| "Strange is not the goal … each choice should have a reason." | The scroll-to-disassemble headset is a borrowed Apple product-page effect applied to an object unrelated to him. It is novelty without a reason. |

Other specific problems:
- **The project preview works against him.** A mobile developer's phone apps play on the monitor of a 1990s desktop computer, small and letterboxed. The Wysely and ProFin Wealth videos are 1920×1080 landscape recordings with the phone in the middle, so the app itself is tiny. The videos run 100–240 s.
- **The avatar is seen from behind** in the idle pose (see `live-desktop-experience.png`), and "Hover a role to see the developer react" is aimed at desktop users only.
- **On mobile, Work buries the demo.** The text card comes first and the 3D computer sits below it, so the first screen of Work shows no app at all.
- **The name is inconsistent.** The site says "Danish Osahan", while LinkedIn and the CV now say "Danishpreet Singh".

## 3. Performance

Lab measurements were taken with headless Chrome 157 through Playwright. These are Lighthouse-style metrics, not Lighthouse scores. Desktop ran unthrottled at 1440×900. Mobile ran at 390×844 with 4× CPU slowdown and about 1.6 Mbps / 150 ms network.

| | Live desktop | Live mobile | Local desktop | Local mobile |
|---|---|---|---|---|
| FCP | 1.50 s | 3.08 s | 0.34 s | 3.07 s |
| LCP | 2.17 s (h1) | 3.28 s (sub-paragraph) | 0.78 s | 3.25 s |
| CLS | 0 | ~0 (one run reported 1.0; a repeat measured 0.018, input-related) | 0 | 0.069 |
| TBT (approx.) | ~0 ms | ~17 ms | ~0 ms | ~371 ms |

**Weight:**
- **Desktop first load: about 15.2 MB over about 250 requests.** About 12.2 MB of that is the headset sequence: 214 of the 240 frames loaded up front, because `ScrollSequence` preloads every frame at mount.
- **Mobile:** all 240 sequence frames are requested too (checked through CDP), about 13.7 MB, for a headset shown about 350 px wide.
- **Three.js on first paint:** about 416 KB brotli of three, R3F and drei loads before anything needs it (see the chunking bug above). The About chunk adds about 308 KB brotli for the globe.
- **Project videos: about 175 MiB in total.** ProFin Wealth is 33.6 MB, MyNotes 30.6 MB, Quick News 30.4 MB, the UIKit app 30.2 MB, YC Directory 17.0 MB, Hashspot 12.3 MB, Wysely 10.6 MB and Cinema 10.6 MB. They are 720p–1080p at 30–60 fps and 100–240 s long. The first project's video loads as soon as Work mounts, because `useVideoTexture` defaults to autoplay.
- **Other heavy files:** `avatar.glb` is 1.1 MB and the FBX animations about 2.4 MB. The spotlight PNGs add about 0.3–0.4 MB each.
- **Caching:** every asset is served with `cache-control: public, max-age=0, must-revalidate`, including the hashed JS and the frames. Repeat visits revalidate everything.
- **Runtime cost:** the sequence keeps a `requestAnimationFrame` loop running all the time and redraws the canvas every frame. It decodes 2560×1440 JPEGs, and 240 decoded frames is roughly 3 GB of RGBA if the browser keeps them all. On top of that, up to 4 WebGL canvases are alive (hero canvas, globe, computer, avatar), and the aurora blobs animate `filter: blur(80px)` layers.

**Positives:** CLS is essentially 0. There were no console errors on the live site. Lazy section loading is in place, though it doesn't stop the three.js preload.

## 4. Content and fact problems

- **Name:** "Danish Osahan" appears in the navbar, About, footer, `<title>` and the EmailJS `to_name`. It should be **Danishpreet Singh**.
- **Stats:** "2+ Years" understates about 2.5 years full-time since 2024, or about 3 years counting internships. "10+ Apps shipped" and "10+ Production apps" can't be backed up: the list includes student projects (Travel Advisor, Quick News, Hashspot, MyNotes, CinemaManagement in Python/Tkinter).
- **Experience text describes the companies, not his work:**
  - ScriptBox (Jul–Nov 2023) is a company blurb about TiffinHub. He worked on their Tiffin Service website in React.
  - Ikior (Dec 2023–Jan 2024) is a company blurb. He worked on the sleep-tracking algorithm using phone sensors.
  - L&G reads "2024 – Present" with a company blurb. It should say Software Engineer, trainee from 15 Jan 2024 to Jul 2024, promoted Aug 2024, plus the Lasting Impression Award (Dec 2026). It should mention ProfinWealth (5,000+) and Wysely (1,000+), built for L&G.
  - The timeline runs oldest first, so his current role is last.
- **Projects:**
  - Missing: **MedSaver** (https://medsaver.netlify.app), **Prompt Injection** (in development) and **Snack Jam** (finished, not on the Play Store).
  - Wysely and ProFin Wealth are listed under "My Work / Production apps I've designed and shipped". ProFin's text does say "Built at L&G Consultancy", but Wysely's doesn't. Both should be credited as built for L&G.
  - Old student projects push the strong work down. The list has 10 entries.
  - Leftover comments in the data: "// or keep store URL you actually use" and "// Replace with your actual deployed URL".
  - Hashspot links to a YouTube video. Travel Advisor's tags say React.js and TailwindCSS for a React Native app.
  - Several links go to LinkedIn posts with tracking parameters.
- **Hero chip:** "Available for freelance & full-time". That's fine, but it's generic.
- **About:** "Software Engineer · India 🇮🇳" and a "DO" monogram. The copy is generic.

## 5. What's worth keeping

- **The project screen recordings** for Wysely, ProFin Wealth, Threads, YC Directory and the UIKit app. Re-crop them to the phone, trim them to 6–12 s loops, and export WebM/MP4 at about 1–2 MB each, with poster frames.
- **The scroll-sequence technique** in `ScrollSequence.jsx`: canvas drawing, eased frame index, fallback on error. It's a decent base, but it should use fewer, smaller frames (for example AVIF/WebP at 1280 px), load progressively, and stop its loop when idle. Better still, replace it with real-time Three.js.
- **Logos** for the apps and companies, and the social icons.
- **The EmailJS contact form logic** and the copy-email button.
- **Lenis smooth scroll**, if it is tuned and respects reduced motion.
- **Drop:** the headset frames (stock-looking, watermarked "Voo…" at the bottom right, cropped with `cropBottom: 0.07`), all the JS Mastery models and textures, the Ready Player Me avatar, the globe, and the fake reviews.

## 6. Proposed direction (driven by antialgorithm)

**Process, following the skill:**
1. **Start from the real context, not taste.** He is a React Native / React / TypeScript engineer with about 2.5 years of experience. He shipped production apps for L&G (ProfinWealth, Wysely) and builds his own products: MedSaver, Prompt Injection, Snack Jam, the SwiftUI Threads clone. He also builds games. The audience is recruiters and hiring managers, who skim for 30–60 s. He likes dark, bold, premium design, and his LinkedIn banner and MedSaver already use obsidian #070B09, green #6BFF8E, gold #D99A2B, Bricolage Grotesque and IBM Plex Mono.
2. **Name the default and reject it.** "The default here is a dark neon hero with a greeting, a gradient headline, three stats, a floating 3D object, bento cards, a project carousel and a contact form." That is the current site. Also reject the skill's own traps: a cream or paper "anti-AI" look, and reusing MedSaver's moves. The moves log lists MedSaver as "optical night-vision spectroscopy … thermal-amber vs phosphor-green" and "3D pill-stack band". The portfolio should share MedSaver's palette and type so his brand holds together, but not its visual method.
3. **Layout from the subject.** The one question a recruiter asks is "What has he built, and is it good?" So the page should be built out of his apps' actual screens, at real phone scale, not out of decoration.

**Concept: "The devices he shipped."** Recommended.
- The hero is a real-time 3D phone, modelled in Blender, standing in dark space under one hard studio light with a thin gold rim. Its screen plays a live capture of his work. As you scroll, the phone turns and the screen changes from ProfinWealth to Wysely to MedSaver, and each app's name, his role and one hard fact appear beside it in poster-scale type.
- The phone is the subject because he is a mobile developer. Every pixel on its screen is his real work, so the 3D has a job.
- Headline, in plain words, for example: **"Danishpreet Singh. React Native engineer. I built ProfinWealth and Wysely, two apps on the Play Store."** Use his real numbers: 5,000+ and 1,000+ downloads, credited to L&G.
- An alternative, different in kind: an editorial "release notes" portfolio. Each project is a version entry with a date, a changelog of what he built, and a screen beside it, with no 3D hero. It's safer and cheaper, but less striking.
- Recommendation: the devices concept, because it shows the work itself in the first viewport and gives the 3D a reason to exist.

**Art direction:**
- Ground #070B09, surfaces #0D1511, text off-white, green #6BFF8E used only for live or interactive things, gold #D99A2B only for the device rim and small marks. Amber stays out unless it marks company work.
- Type: Bricolage Grotesque at poster scale for the name and project titles, IBM Plex Mono for facts (role, dates, stack, downloads). Self-host both.
- Materials: the render should look like a real product shot, with glass reflections, a metal frame and screen bloom. Keep it clean, since glossy renders are clean by nature, and skip grain overlays.
- No aurora, no grid, no glass cards, no gradient text, no glow shadows, no custom cursor.

**Sections:**
1. **Hero / devices:** name, one factual line, the 3D phone cycling through his shipped screens, and links to work, GitHub, LinkedIn and the CV PDF.
2. **Work: L&G apps.** ProfinWealth and Wysely as full-width case rows, each labelled "Built for L&G Consultancy", with real screens, what he built, the stack and downloads.
3. **Work: own products.** MedSaver as the lead case (live link, GitHub, the 72% median figure), then Prompt Injection ("in development") and Snack Jam ("built for iOS and Android, not yet published"), then the Threads clone and YC Directory. Label the games "Designed and directed; built with AI-assisted development", as agreed for LinkedIn.
4. **Experience:** newest first. L&G Software Engineer (Aug 2024–present; trainee Jan–Jul 2024; Lasting Impression Award), Ikior intern (sleep-tracking algorithm from phone sensors), Scriptbox intern (Tiffin Service website in React). Say what he did, not what the company does.
5. **About, short:** two or three plain sentences with real details (Amritsar, B.Tech CSE, games, native iOS self-taught), plus the stack as a compact mono list, not icon tiles.
6. **Contact:** email, LinkedIn, GitHub, CV download. Keep the form only if EmailJS is still wanted.
7. **Footer:** "Danishpreet Singh", with the stack he actually used.

**3D / Blender / Three.js:**
- Model one phone in Blender (and optionally a second device for the games). Bake lighting into textures where possible, and export GLB with Draco or Meshopt compression, targeting under 400 KB.
- Put screen captures on the screen mesh as video textures, loaded only when visible.
- Scroll drives the rotation and the screen changes, using the same damped-progress approach as the MedSaver scroll story.
- Fallbacks: a pre-rendered poster on low-end devices and for reduced motion, and no 3D at all when WebGL is unavailable.

**Motion:** a few purposeful moves only. The phone turns with scroll, screens crossfade, and titles reveal once. No infinite background animation, no cursor follower. Respect `prefers-reduced-motion` everywhere.

**Tech stack:**
- **Vite + React + TypeScript.** It's a single-page site, the current setup is Vite, and Netlify already serves it. Next.js adds little here unless he wants per-project case pages with their own OG images. If so, use Next.js static export.
- **React Three Fiber + drei**, lazy-loaded after first paint, with the three chunk split correctly (keep React out of the three chunk). Vanilla three is fine too and slightly lighter, but R3F matches his React skills.
- Move to TypeScript, and add ESLint ignore for `._*` or delete those files.

**Content plan:**
- Change the name to Danishpreet Singh everywhere.
- Rewrite every line so it could only be about him, using real facts and no filler claims.
- Remove the unsupported stats, or replace them with sourced numbers.
- Credit company apps to L&G. Label in-progress and unpublished work honestly.
- Add a proper title, meta description, OG image (in the banner style), favicon, robots.txt and sitemap.

**Performance budget:**
- First load at most 1 MB on mobile, including the 3D poster. The 3D bundle and model load after LCP, at most about 600 KB compressed in total.
- LCP under 2.0 s on throttled mobile. TBT under 150 ms. CLS under 0.02.
- Each project video at most 2 MB, loaded on demand.
- Lighthouse Performance at least 90 on mobile.
- Hashed assets cached as immutable for a long time (a Netlify `_headers` file).

## 7. Screenshots (`/workspace/portfolio-src/audit/`)

- Desktop 1440: `live-desktop-atf.png`, `live-desktop-full.png` (the pinned hero leaves blank bands in full-page capture), `live-desktop-hero-mid.png`, `live-desktop-about.png`, `live-desktop-work.png`, `live-desktop-experience.png`, `live-desktop-contact.png`
- Mobile 390 (2× DPR): `live-mobile-atf.png`, `live-mobile-full.png` (stitching is unreliable with the sticky hero), `live-mobile-hero-mid.png`, `live-mobile-about.png`, `live-mobile-work.png`, `live-mobile-experience.png`, `live-mobile-contact.png`
- Local build without the videos: `local-desktop-*.png`. The 3D computer is missing there because the mp4 files weren't copied.
- Extras: `sequence-strip.png` (headset frames 1, 60, 120, 180, 240), `project-videos-strip.png` (Wysely, ProFin Wealth, Threads, YC, Cinema), `metrics-raw.json`
