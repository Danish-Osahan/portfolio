# Portfolio redesign: three design concepts

Design concepts only. Nothing has been built into the site, deployed or pushed. The old template models (VR headset, hacker room, globe) are dropped from all three.

## A. Home Screen
The portfolio is a phone home screen. Each project is an app icon whose artwork is a real screenshot of that project, and tapping an icon opens the project as an app window that zooms out of the icon. A live MedSaver widget sits on the home screen: type a medicine brand and it shows the Jan Aushadhi price. The dock holds GitHub, LinkedIn, Email and CV, and there is a second page for experience and about. It is not a template because the interface is the thing he builds for a living, a mobile app UI, and the visitor uses it the way they use their own phone. The palette is a warm coral/vermilion wallpaper with cream type, deliberately unlike the usual dark developer portfolio.
- Desktop: a-home-screen-desktop-1440.png
- Mobile: a-home-screen-mobile-390.png
- Motion and scroll: icons settle in on load (staggered, under 600 ms). Tapping an icon scales the app window from the icon's position; closing reverses it. Swiping or scrolling moves to page 2 (experience, about). The MedSaver widget is interactive. With reduced motion, windows fade in instead of zooming.
- Performance: plain HTML/CSS with no 3D and no WebGL. Icons are small AVIF/WebP crops of about 10–20 KB each, the wallpaper is a CSS gradient, and the font is one subset variable family. Estimated first load is about 250–400 KB, so LCP is the name text and should be well under 2 s on mobile.

## B. Under the Screen
"Most portfolios show you the screen." Scrolling takes the phone apart into the layers he actually builds: the screen, the components, and the state and navigation behind them. Each project can be swapped onto the phone. It is not a template because the 3D object is an exploded view of his own engineering work, drawn with his real screens and real stack labels, rather than a decorative model. The palette is MedSaver's obsidian, green and gold.
- Desktop: b-under-the-screen-desktop-1440.png
- Mobile: b-under-the-screen-mobile-390.png
- Motion and scroll: the hero loads with the layers closed, as a normal phone. As the visitor scrolls, the layers separate and the callouts appear one by one. Further down, each project section swaps the screen and the layer labels. Reduced motion shows the exploded state as a still image.
- Performance: the concept mockup uses CSS 3D transforms, which need no library. For the build, either keep CSS 3D (0 KB of JS) or use a small Three.js scene loaded after first paint. The phone body can be a Blender-baked image or simple geometry. The first screen is HTML text plus one screen image of about 60–120 KB. Estimated first load is about 300 KB with CSS 3D, or about 500–650 KB if Three.js is added later. LCP is the headline text.

## C. Level Select
The portfolio is a retro game's level-select map. Each project is a level on a path, a small pixel player walks between them with the arrow keys or by scrolling, and the selected level shows its details in a panel with a START button. It is not a template because it comes from his own game work (Snack Jam, Prompt Injection) and turns browsing projects into playing a map. The risk is that pixel-art nostalgia is itself a recognisable style, so it needs his own sprites and screens to stay personal.
- Desktop: c-level-select-desktop-1440.png
- Mobile: c-level-select-mobile-390.png
- Motion and scroll: the player hops along the path as the visitor scrolls or presses the arrows, and the panel updates at each level. Opening a level transitions into that project's page. Reduced motion moves the player without hopping.
- Performance: CSS, inline SVG for the path and the player, and small circular screenshot crops. The pixel font is subset to the characters used (about 15–30 KB). Estimated first load is about 250–400 KB, and LCP is the title text.

All three estimates are budgets for the build, not measurements. They assume no video on first load and project videos loaded only when opened.

## Proposed project order
1. ProfinWealth: the strongest proof, a shipped fintech app with 5,000+ downloads on Google Play, built at Laurasia and Gondwana Consultancy.
2. Wysely: a second shipped company app with 1,000+ downloads on Google Play, built at Laurasia and Gondwana Consultancy, which shows range across products.
3. MedSaver: his own live product (medsaver.netlify.app) with 246,064 brands and a median 72% lower price, showing ownership from idea to launch.
4. Snack Jam: a finished game that shows game design and direction. It is not on the Play Store, so it is not described as published. Designed and directed; built with AI-assisted development.
5. Prompt Injection: a distinctive game in development, with screenshots available. Designed and directed; built with AI-assisted development.
6. Threads Clone: shows iOS/SwiftUI and Firebase range beyond React Native.
7. YC Directory: a Next.js/TypeScript web project that covers the web side.

## Recommendation
A, Home Screen. It is the most personal to a mobile developer, it works naturally on mobile, it is the lightest to load, and the interactive MedSaver widget gives visitors something to do. B is the strongest alternative if he wants a more dramatic 3D scroll story.
