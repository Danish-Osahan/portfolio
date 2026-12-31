export type Shot = { src: string; alt: string; kind: 'phone' | 'wide' };

export type Link = { label: string; href: string; kind: 'live' | 'store' | 'github' };

export type Project = {
  id: string;
  num: string;
  name: string;
  kind: string;
  landmark: string;
  tagline: string;
  problem: string;
  did: string[];
  stack: string[];
  facts: { label: string; value: string }[];
  credit?: string;
  status?: string;
  links: Link[];
  tags: string[];
  shots: Shot[];
  group?: 'lg';
};

const img = (f: string) => '/img/' + f + '.webp';

export const projects: Project[] = [
  {
    id: 'profinwealth', num: '01', name: 'ProfinWealth', kind: 'Forex fintech app · Android & iOS', landmark: 'Bank tower',
    tagline: 'A multi-account forex app, shipped to Google Play and the App Store.',
    problem: 'Traders juggle several forex accounts, bank accounts and transactions. The app had to make account setup, switching between accounts and moving money simple on a phone, including low-RAM Android devices.',
    did: [
      'Sole developer of the app, from the first screen to the store release.',
      'Built the UI from Figma as reusable React Native components.',
      'Managed app state with Redux, Redux-saga for API flows, Reselect selectors and Redux-persist for sessions.',
      'Handled production builds, Play Store and App Store submissions, and fixes after launch, including clearer bank account selection and performance on low-RAM devices.',
    ],
    stack: ['React Native', 'TypeScript', 'Redux', 'Redux-saga', 'Redux-persist', 'REST APIs'],
    facts: [{ label: 'Downloads', value: '5,000+' }, { label: 'Role', value: 'Sole developer' }],
    credit: 'Built at Laurasia and Gondwana Consultancy',
    links: [{ label: 'Play Store', href: 'https://play.google.com/store/apps/details?id=com.profinwealth', kind: 'store' }],
    tags: ['React Native', 'TypeScript', 'Redux-saga', '5,000+ downloads'],
    shots: [
      { src: img('profin-30-phone'), alt: 'ProfinWealth screen', kind: 'phone' },
      { src: img('profin-60-phone'), alt: 'ProfinWealth screen', kind: 'phone' },
      { src: img('profin-120-phone'), alt: 'ProfinWealth screen', kind: 'phone' },
    ],
    group: 'lg',
  },
  {
    id: 'wysely', num: '02', name: 'Wysely', kind: 'Deals & rewards app · South Africa', landmark: 'Deals bazaar',
    tagline: 'Partner discounts and cashback, with tiered memberships and referrals.',
    problem: 'Wysely gives users exclusive discounts and cashback from partner brands, redeemed in store by QR code or promo code. It also needed memberships, bank verification and a referral programme that users could trust.',
    did: [
      'Sole developer of the app, from the first screen to the store release.',
      'Built the core flows: tiered memberships, bank verification, and in-store and online deal redemption across 8+ lifestyle categories.',
      'Built the Inner Circle referral verification flow, the referral rewards wallet and bottom-sheet modals.',
      'Added journey-based routing that sends users to the right step based on their onboarding state.',
    ],
    stack: ['React Native', 'Expo', 'Expo Router', 'React Query', 'PostHog'],
    facts: [{ label: 'Downloads', value: '1,000+' }, { label: 'Role', value: 'Sole developer' }],
    credit: 'Built at Laurasia and Gondwana Consultancy',
    links: [{ label: 'Play Store', href: 'https://play.google.com/store/apps/details?id=com.lngsupport.wysely', kind: 'store' }],
    tags: ['React Native', 'Expo', 'React Query', '1,000+ downloads'],
    shots: [
      { src: img('wysely-30-phone'), alt: 'Wysely deals screen', kind: 'phone' },
      { src: img('wysely-42-phone'), alt: 'Wysely screen', kind: 'phone' },
      { src: img('wysely-50-phone'), alt: 'Wysely screen', kind: 'phone' },
    ],
    group: 'lg',
  },
  {
    id: 'medsaver', num: '03', name: 'MedSaver', kind: 'Medicine price comparison · Web', landmark: 'Pharmacy',
    tagline: 'Compare Indian medicine brands by salt and see the Jan Aushadhi price for the same molecule.',
    problem: 'The same medicine is sold under many brand names at very different prices, and cheaper Jan Aushadhi generics with the same molecule are hard to find. People searching for a brand often mistype it.',
    did: [
      'Designed and built MedSaver as my own product, from idea to launch.',
      'Made search typo-tolerant so a misspelled brand still finds its matches.',
      'Added a monthly savings calculator that shows what switching to the generic would save.',
    ],
    stack: ['React', 'TypeScript', 'Netlify'],
    facts: [{ label: 'Brands', value: '246,064' }, { label: 'Prices', value: 'median 72% lower' }],
    credit: 'Own product',
    links: [{ label: 'Open live app', href: 'https://medsaver.netlify.app', kind: 'live' }, { label: 'GitHub', href: 'https://github.com/Danish-Osahan/medsaver', kind: 'github' }],
    tags: ['React', 'TypeScript', '246,064 brands', 'median 72% lower'],
    shots: [
      { src: img('medsaver-home-1440'), alt: 'MedSaver home page', kind: 'wide' },
      { src: img('medsaver-telma-390'), alt: 'MedSaver comparison on a phone', kind: 'phone' },
    ],
  },
  {
    id: 'snackjam', num: '04', name: 'Snack Jam', kind: 'Mobile puzzle game', landmark: 'Food truck',
    tagline: 'A cosy snack-sorting puzzle game with generated levels, worlds and daily puzzles.',
    problem: 'A puzzle game lives or dies on its levels. Snack Jam needed a large supply of levels that stay solvable and get harder at the right pace, plus a toy-like 3D look.',
    did: [
      'Designed the game, its levels and its toy-style art direction.',
      'Built 2,000 generated levels, multiple worlds, daily puzzles and streaks.',
      'Prototyped the rules first in Phaser and TypeScript before moving to Unity.',
    ],
    stack: ['Unity', 'C#', 'Phaser', 'TypeScript', 'Blender'],
    facts: [{ label: 'Levels', value: '2,000 generated' }],
    credit: 'Designed and directed; built with AI-assisted development',
    status: 'Finished, not yet published',
    links: [{ label: 'GitHub', href: 'https://github.com/Danish-Osahan/snack-jam', kind: 'github' }],
    tags: ['Unity', 'C#', 'Blender', '2,000 generated levels'],
    shots: [
      { src: img('snack-home'), alt: 'Snack Jam home screen', kind: 'phone' },
      { src: img('snack-play'), alt: 'Snack Jam gameplay', kind: 'phone' },
      { src: img('snack-garage'), alt: 'Snack Jam garage screen', kind: 'phone' },
    ],
  },
  {
    id: 'promptinjection', num: '05', name: 'Prompt Injection', kind: 'Narrative game · Browser', landmark: 'Tower under scaffolding',
    tagline: 'A narrative game about talking your way past machines.',
    problem: 'A story game needs writing, art and code to move together, and every change to the story can break a scene.',
    did: [
      'Designed the story, the scenes and the art direction.',
      'Built a Blender and Python pipeline for the art.',
      'Set up Playwright playtests so story changes get checked automatically.',
    ],
    stack: ['Phaser 4', 'TypeScript', 'Vite', 'Playwright', 'Blender'],
    facts: [],
    credit: 'Designed and directed; built with AI-assisted development',
    status: 'In development',
    links: [{ label: 'GitHub', href: 'https://github.com/Danish-Osahan/prompt-injection', kind: 'github' }],
    tags: ['Phaser 4', 'TypeScript', 'Blender', 'Playwright'],
    shots: [
      { src: img('01-title-screen'), alt: 'Prompt Injection title screen', kind: 'wide' },
      { src: img('04-hub-mirror'), alt: 'Prompt Injection hub scene', kind: 'wide' },
      { src: img('06-boss-draft'), alt: 'Prompt Injection boss scene', kind: 'wide' },
    ],
  },
  {
    id: 'threads', num: '06', name: 'Threads Clone', kind: 'Social app · iOS', landmark: 'Post office',
    tagline: 'A Threads-style social app with feeds, replies, follows and profiles.',
    problem: 'A social app needs sign-in, a live feed, replies, likes, follows, search and profile editing to work together without the code turning into a tangle.',
    did: [
      'Built the app in SwiftUI with an MVVM structure split into core, models, services and utilities.',
      'Used Firebase Authentication, Firestore and Storage for accounts, posts and profile photos.',
      'Added Rive animations driven by state machines for icons, buttons and transitions.',
    ],
    stack: ['SwiftUI', 'MVVM', 'Firebase', 'Rive'],
    facts: [],
    links: [{ label: 'GitHub', href: 'https://github.com/Danish-Osahan/ios-threads-clone-swiftui', kind: 'github' }],
    tags: ['SwiftUI', 'MVVM', 'Firebase', 'Rive'],
    shots: [
      { src: img('threads-12-phone'), alt: 'Threads Clone screen', kind: 'phone' },
      { src: img('threads-40-phone'), alt: 'Threads Clone screen', kind: 'phone' },
      { src: img('threads-70-phone'), alt: 'Threads Clone screen', kind: 'phone' },
    ],
  },
  {
    id: 'ycdir', num: '07', name: 'YC Directory', kind: 'Startup directory · Web', landmark: 'Startup garage',
    tagline: 'Explore, search and share Y Combinator startups.',
    problem: 'Founders need a place to pitch a startup and get discovered, and visitors need to search and filter startups by title, founder or category.',
    did: [
      'Built the directory with Next.js server components, server actions and Markdown pitches.',
      'Used Sanity as the content backend and NextAuth with GitHub sign-in.',
      'Added pitch submission, view counts and founder profiles.',
    ],
    stack: ['Next.js', 'React', 'TypeScript', 'Sanity', 'NextAuth', 'Tailwind CSS'],
    facts: [],
    links: [{ label: 'Open live app', href: 'https://y-combinator-three.vercel.app/', kind: 'live' }, { label: 'GitHub', href: 'https://github.com/Danish-Osahan/y-combinator-platform', kind: 'github' }],
    tags: ['Next.js', 'Sanity', 'NextAuth', 'Tailwind CSS'],
    shots: [{ src: img('yc-3'), alt: 'YC Directory startup list', kind: 'wide' }],
  },
];

export const byId = (id: string) => projects.find((p) => p.id === id);

export const EMAIL = 'danishcse091@gmail.com';
export const LINKEDIN = 'https://www.linkedin.com/in/danishosahan/';
export const GITHUB = 'https://github.com/Danish-Osahan';
export const CV = '/Danishpreet-Singh-CV.pdf';

export type Role = { id: string; when: string; title: string; where: string; text: string };

export const timeline: Role[] = [
  { id: 'scriptbox', when: 'Jul–Nov 2023', title: 'Web Developer Intern', where: 'Scriptbox', text: 'Frontend for Scriptbox’s tiffin service website, in React.' },
  { id: 'ikior', when: 'Dec 2023–Jan 2024', title: 'React Native Developer Intern', where: 'Ikior', text: 'Sleep tracking from the phone’s motion sensors, and React Native screens from Figma.' },
  { id: 'trainee', when: 'Jan–Jul 2024', title: 'Software Trainee', where: 'Laurasia and Gondwana Consultancy, Amritsar', text: 'First production React Native apps. Figma designs turned into reusable components.' },
  { id: 'engineer', when: 'Aug 2024–now', title: 'Software Engineer', where: 'Laurasia and Gondwana Consultancy, Amritsar', text: 'Promoted from trainee. Only developer on ProfinWealth and Wysely, both on Google Play.' },
  { id: 'award', when: 'Dec 2026', title: 'Lasting Impression Award', where: 'Laurasia and Gondwana Consultancy', text: 'The company’s Lasting Impression Award.' },
];

export const skills: [string, string[]][] = [
  ['Mobile', ['React Native', 'Expo', 'SwiftUI', 'Android & iOS releases']],
  ['Web', ['React', 'Next.js', 'TypeScript', 'JavaScript', 'Tailwind CSS']],
  ['State & data', ['Redux', 'Redux-saga', 'Reselect', 'Redux-persist', 'React Query', 'REST APIs', 'Firebase']],
  ['Craft', ['Figma to UI', 'Reusable components', 'Jest & React Testing Library', 'Git']],
  ['Games', ['Unity & C#', 'Phaser', 'Blender']],
];
