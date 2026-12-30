import { useCallback, useEffect, useMemo, useRef, useState } from 'react';
import { projects, byId, type Project } from './data';
import type { PlanetHandle } from './planet/scene';

const EMAIL = 'danishcse091@gmail.com';
const LINKEDIN = 'https://www.linkedin.com/in/danishosahan/';
const GITHUB = 'https://github.com/Danish-Osahan';
const CV = '/Danishpreet-Singh-CV.pdf';

const ORDER = ['profinwealth', 'wysely', 'medsaver', 'snackjam', 'promptinjection', 'threads', 'ycdir'];

function useRoute() {
  const [path, setPath] = useState(() => location.pathname);
  useEffect(() => {
    const f = () => setPath(location.pathname);
    addEventListener('popstate', f);
    return () => removeEventListener('popstate', f);
  }, []);
  const go = useCallback((to: string) => {
    history.pushState({}, '', to);
    setPath(location.pathname);
  }, []);
  return { path, go };
}

function navigateFactory(go: (to: string) => void) {
  return (e: React.MouseEvent<HTMLAnchorElement>, to: string) => {
    if (e.metaKey || e.ctrlKey || e.shiftKey || e.button !== 0) return;
    e.preventDefault();
    go(to);
  };
}

export default function App() {
  const { path, go } = useRoute();
  const nav = navigateFactory(go);
  const m = path.match(/^\/work\/([a-z]+)\/?$/);
  const project = m ? byId(m[1]) : undefined;
  useEffect(() => {
    if (project) {
      window.scrollTo(0, 0);
      document.title = project.name + ' · Danishpreet Singh';
    } else {
      document.title = 'Danishpreet Singh · React Native & React developer';
      const hash = location.hash;
      if (hash) setTimeout(() => document.querySelector(hash)?.scrollIntoView(), 30);
    }
  }, [project, path]);
  return (
    <>
      <Sky />
      {project ? <CaseStudy p={project} nav={nav} /> : <Home nav={nav} />}
      <Footer nav={nav} />
    </>
  );
}

/* ---------- sky: dusk -> night driven by coins and scroll ---------- */
const skyState = { coins: 0, scroll: 0 };
function Sky() {
  useEffect(() => {
    const onScroll = () => {
      const max = Math.max(1, document.documentElement.scrollHeight - innerHeight);
      skyState.scroll = Math.min(1, scrollY / max);
      applySky();
    };
    addEventListener('scroll', onScroll, { passive: true });
    onScroll();
    return () => removeEventListener('scroll', onScroll);
  }, []);
  return <div className="sky" aria-hidden="true"><div className="stars" /></div>;
}
let skyListeners: ((t: number) => void)[] = [];
function applySky() {
  const t = Math.max(skyState.coins / 7, skyState.scroll);
  const st = document.documentElement.style;
  const ss = (a: number, b: number, x: number) => { const u = Math.min(1, Math.max(0, (x - a) / (b - a))); return u * u * (3 - 2 * u); };
  st.setProperty('--t', t.toFixed(3));
  st.setProperty('--a', ss(0, 0.45, t).toFixed(3));
  st.setProperty('--b', ss(0.45, 0.62, t).toFixed(3));
  st.setProperty('--c', ss(0.62, 1, t).toFixed(3));
  st.setProperty('--ti', ss(0.47, 0.55, t).toFixed(3));
  document.documentElement.dataset.night = t > 0.51 ? '1' : '0';
  skyListeners.forEach((f) => f(t));
}

/* ---------- home ---------- */
function Home({ nav }: { nav: ReturnType<typeof navigateFactory> }) {
  const [collected, setCollected] = useState<string[]>([]);
  const [open, setOpen] = useState<string | null>(null);
  const [playing, setPlaying] = useState(false);
  const [loaded, setLoaded] = useState(false);
  const [noGL, setNoGL] = useState(false);
  const canvasRef = useRef<HTMLCanvasElement>(null);
  const handle = useRef<PlanetHandle | null>(null);
  const [labels, setLabels] = useState<Record<string, { x: number; y: number; visible: boolean }>>({});
  const [contact, setContact] = useState(false);
  const reduced = useMemo(() => matchMedia('(prefers-reduced-motion: reduce)').matches, []);

  useEffect(() => {
    skyState.coins = collected.length;
    applySky();
    handle.current?.setCollected(collected);
  }, [collected]);

  useEffect(() => {
    const f = (t: number) => handle.current?.setProgress(t);
    skyListeners.push(f);
    return () => { skyListeners = skyListeners.filter((x) => x !== f); };
  }, []);

  const start = useCallback(async () => {
    if (playing) return;
    setPlaying(true);
    try {
      const test = document.createElement('canvas');
      if (!(test.getContext('webgl2') || test.getContext('webgl'))) throw new Error('no webgl');
      const mod = await import('./planet/scene');
      if (!canvasRef.current) return;
      handle.current = mod.createPlanet({
        canvas: canvasRef.current,
        reduced,
        mobile: innerWidth < 760,
        onPick: (id) => openProject(id),
        onReady: () => setLoaded(true),
        onLabels: (l) => setLabels(l),
      });
      handle.current.setCollected(collected);
    } catch {
      setNoGL(true);
      document.getElementById('work')?.scrollIntoView({ behavior: reduced ? 'auto' : 'smooth' });
    }
  }, [playing, reduced, collected]);

  const openProject = useCallback((id: string) => {
    setOpen(id);
    setCollected((c) => (c.includes(id) ? c : [...c, id]));
    handle.current?.focus(id);
  }, []);

  useEffect(() => {
    if (collected.length === 7 && !open) setContact(true);
  }, [collected, open]);

  useEffect(() => {
    const onKey = (e: KeyboardEvent) => { if (e.key === 'Escape') { setOpen(null); setContact(false); } };
    addEventListener('keydown', onKey);
    return () => removeEventListener('keydown', onKey);
  }, []);

  const skip = (e: React.MouseEvent) => {
    e.preventDefault();
    document.getElementById('work')?.scrollIntoView({ behavior: reduced ? 'auto' : 'smooth' });
  };

  const p = byId(open ?? '');

  return (
    <main>
      <section className={'hero' + (playing ? ' is-playing' : '')} id="top">
        <header className="topbar">
          <a className="brand" href="#top" onClick={(e) => { e.preventDefault(); scrollTo({ top: 0, behavior: reduced ? 'auto' : 'smooth' }); }}><s />Pocket Planet</a>
          <nav className="topnav" aria-label="Sections">
            <a href="#work" onClick={skip}>Work</a>
            <a href="#experience">Experience</a>
            <a href="#about">About</a>
            <a href="#contact">Contact</a>
          </nav>
          <div className="coins" aria-live="polite"><i />{collected.length} / 7 coins</div>
        </header>

        <div className="hero-copy">
          <h1>Danishpreet<br /><em>Singh</em></h1>
          <p className="role">React Native &amp; React developer</p>
          <p className="sub">Seven projects on one small planet. Spin it, visit each landmark and collect its coin.</p>
          <div className="cta">
            <button className="btn play" onClick={start} disabled={playing && !loaded}>{playing ? (loaded ? 'Spin the planet' : 'Loading the planet…') : 'Play'}</button>
            <a className="btn skip" href="#work" onClick={skip}>Skip to the portfolio <span aria-hidden="true">↗</span></a>
          </div>
        </div>

        <div className="stage" aria-hidden={!playing}>
          <picture className={'poster' + (loaded ? ' hide' : '')}>
            <source media="(max-width: 759px)" srcSet="/img/poster-mobile.webp" />
            <img src="/img/poster-desktop.webp" alt="" width={1440} height={900} fetchPriority="high" />
          </picture>
          <canvas ref={canvasRef} className={'gl' + (loaded ? ' show' : '')} />
          {playing && loaded && ORDER.map((id) => {
            const l = labels[id];
            const pr = byId(id)!;
            if (!l || !l.visible) return null;
            return (
              <button key={id} className={'lbl' + (collected.includes(id) ? ' got' : '')} style={{ left: l.x, top: l.y }} onClick={() => openProject(id)}>
                <b>{pr.num}</b>{pr.name}
              </button>
            );
          })}
        </div>
        <p className="hint">{playing ? 'Drag or swipe to spin · tap a landmark to open it' : 'Press Play to explore the planet in 3D'}</p>
        {noGL && <p className="hint">3D isn’t available in this browser, so here is the portfolio below.</p>}
      </section>

      {p && <ProjectPanel p={p} onClose={() => setOpen(null)} nav={nav} collected={collected.length} />}
      {contact && !p && <ContactPanel onClose={() => setContact(false)} />}

      <Work nav={nav} />
      <Experience />
      <Skills />
      <About />
      <Contact />
    </main>
  );
}

function Shots({ p, big }: { p: Project; big?: boolean }) {
  return (
    <div className={'shots' + (big ? ' big' : '')}>
      {p.shots.map((s) => (
        <figure key={s.src} className={s.kind === 'phone' ? 'phone' : 'wide'}>
          <img src={s.src} alt={s.alt} loading="lazy" decoding="async" />
        </figure>
      ))}
    </div>
  );
}

function ProjectPanel({ p, onClose, nav, collected }: { p: Project; onClose: () => void; nav: ReturnType<typeof navigateFactory>; collected: number }) {
  const ref = useRef<HTMLDivElement>(null);
  useEffect(() => { ref.current?.focus(); }, [p.id]);
  return (
    <div className="panel-wrap" role="dialog" aria-modal="true" aria-labelledby="panel-title">
      <button className="scrim" aria-label="Close project" onClick={onClose} />
      <div className="panel" ref={ref} tabIndex={-1}>
        <div className="panel-head">
          <span className="kicker">{p.num} · {p.kind}</span>
          <button className="x" onClick={onClose} aria-label="Close">×</button>
        </div>
        <h2 id="panel-title">{p.name}</h2>
        <p className="tagline">{p.tagline}</p>
        <dl className="facts">
          {p.facts.map((f) => <div key={f.label}><dt>{f.label}</dt><dd>{f.value}</dd></div>)}
          {p.status && <div><dt>Status</dt><dd>{p.status}</dd></div>}
          {p.credit && <div><dt>Credit</dt><dd>{p.credit}</dd></div>}
        </dl>
        <Shots p={p} />
        <div className="panel-actions">
          <a className="btn play" href={'/work/' + p.id} onClick={(e) => nav(e, '/work/' + p.id)}>Read the case study <span aria-hidden="true">↗</span></a>
          {p.links.map((l) => <a key={l.href} className="btn skip" href={l.href} target="_blank" rel="noreferrer">{l.label}</a>)}
        </div>
        <p className="coin-note">{collected < 7 ? 'Coin collected. ' + (7 - collected) + ' to go until the beacons light up.' : 'All seven coins collected. The beacons are lit.'}</p>
      </div>
    </div>
  );
}

function ContactPanel({ onClose }: { onClose: () => void }) {
  return (
    <div className="panel-wrap contact-pop" role="dialog" aria-modal="true" aria-labelledby="hello-title">
      <button className="scrim" aria-label="Close" onClick={onClose} />
      <div className="panel">
        <div className="panel-head"><span className="kicker">All 7 beacons lit · night</span><button className="x" onClick={onClose} aria-label="Close">×</button></div>
        <h2 id="hello-title">Say hello.</h2>
        <p className="tagline">You found every project on the planet. Here is where to reach me.</p>
        <div className="panel-actions">
          <a className="btn play" href={CV} download>Download CV</a>
          <a className="btn skip" href={'mailto:' + EMAIL}>Email</a>
          <a className="btn skip" href={LINKEDIN} target="_blank" rel="noreferrer">LinkedIn</a>
          <a className="btn skip" href={GITHUB} target="_blank" rel="noreferrer">GitHub</a>
        </div>
      </div>
    </div>
  );
}

/* reveal on scroll */
function useReveal() {
  useEffect(() => {
    const els = document.querySelectorAll<HTMLElement>('[data-reveal]');
    if (matchMedia('(prefers-reduced-motion: reduce)').matches) { els.forEach((e) => e.classList.add('in')); return; }
    const io = new IntersectionObserver((es) => es.forEach((e) => { if (e.isIntersecting) { e.target.classList.add('in'); io.unobserve(e.target); } }), { rootMargin: '0px 0px -8% 0px' });
    els.forEach((e) => io.observe(e));
    return () => io.disconnect();
  }, []);
}

function Work({ nav }: { nav: ReturnType<typeof navigateFactory> }) {
  useReveal();
  return (
    <section className="work" id="work">
      <div className="sec-head" data-reveal>
        <span className="kicker">Selected work</span>
        <h2>Seven landmarks,<br /><em>seven projects.</em></h2>
        <p>Each landmark on the planet is one project. Here they are up close, in the order I’d show them.</p>
      </div>
      {projects.map((p, i) => (
        <div key={p.id}>
          {p.group === 'lg' && i === 0 && (
            <div className="lg-head" data-reveal><span>Built at Laurasia and Gondwana Consultancy</span></div>
          )}
          <article className={'proj' + (i % 2 ? ' flip' : '') + (p.group === 'lg' ? ' lg' : '')} id={'p-' + p.id} data-reveal>
            <div className="proj-media"><Shots p={p} big /></div>
            <div className="proj-text">
              <img className="emblem" src={'/emblems/emblem-' + p.id + '.webp'} alt={p.landmark + ', the ' + p.name + ' landmark'} loading="lazy" />
              <span className="kicker">{p.num} · {p.kind}</span>
              <h3>{p.name}</h3>
              <p className="tagline">{p.tagline}</p>
              <p>{p.problem}</p>
              <ul className="did">{p.did.slice(0, 3).map((d) => <li key={d}>{d}</li>)}</ul>
              <ul className="stack">{p.stack.map((s) => <li key={s}>{s}</li>)}</ul>
              <dl className="facts">
                {p.facts.map((f) => <div key={f.label}><dt>{f.label}</dt><dd>{f.value}</dd></div>)}
                {p.status && <div><dt>Status</dt><dd>{p.status}</dd></div>}
                {p.credit && p.group !== 'lg' && <div><dt>Credit</dt><dd>{p.credit}</dd></div>}
              </dl>
              <div className="links">
                <a className="btn play" href={'/work/' + p.id} onClick={(e) => nav(e, '/work/' + p.id)}>Read the case study <span aria-hidden="true">↗</span></a>
                {p.links.map((l) => <a key={l.href} className="textlink" href={l.href} target="_blank" rel="noreferrer">{l.label} ↗</a>)}
              </div>
            </div>
          </article>
        </div>
      ))}
    </section>
  );
}

const timeline = [
  { when: 'Dec 2026', title: 'Lasting Impression Award', where: 'Laurasia and Gondwana Consultancy LLP', text: 'Received the company’s Lasting Impression Award.' },
  { when: 'Aug 2024 – present', title: 'Software Engineer', where: 'Laurasia and Gondwana Consultancy LLP · Amritsar', text: 'Promoted from Software Trainee. Sole developer of ProfinWealth and Wysely, two React Native apps on Google Play.' },
  { when: 'Jan 2024 – Jul 2024', title: 'Software Trainee', where: 'Laurasia and Gondwana Consultancy LLP · Amritsar', text: 'Started building production React Native apps and turning Figma designs into reusable components.' },
  { when: 'Dec 2023 – Jan 2024', title: 'React Native Developer Intern', where: 'Ikior · Remote', text: 'Built and refined React Native screens from Figma for a fitness and self-care app.' },
  { when: 'Jul 2023 – Nov 2023', title: 'Web Developer Intern', where: 'Scriptbox · Remote', text: 'Worked on the Tiffin Service website in React.' },
];

function Experience() {
  return (
    <section className="experience" id="experience">
      <div className="sec-head" data-reveal>
        <span className="kicker">Experience</span>
        <h2>From trainee<br /><em>to engineer.</em></h2>
      </div>
      <ol className="timeline">
        {timeline.map((t) => (
          <li key={t.when + t.title} data-reveal>
            <span className="when">{t.when}</span>
            <div><h3>{t.title}</h3><p className="where">{t.where}</p><p>{t.text}</p></div>
          </li>
        ))}
      </ol>
      <p className="freelance" data-reveal><b>2025 · Freelance.</b> Built PropConsult, a real-estate website for a client, in React, Vite and Tailwind.</p>
    </section>
  );
}

const skills: [string, string[]][] = [
  ['Mobile', ['React Native', 'Expo', 'SwiftUI', 'Android & iOS releases']],
  ['Web', ['React', 'Next.js', 'TypeScript', 'JavaScript', 'Tailwind CSS']],
  ['State & data', ['Redux', 'Redux-saga', 'Reselect', 'Redux-persist', 'React Query', 'REST APIs', 'Firebase']],
  ['Craft', ['Figma to UI', 'Reusable components', 'Jest & React Testing Library', 'Git']],
  ['Games', ['Unity & C#', 'Phaser', 'Blender']],
];

function Skills() {
  return (
    <section className="skills" id="skills">
      <div className="sec-head" data-reveal>
        <span className="kicker">Skills</span>
        <h2>What I build with.</h2>
      </div>
      <dl className="skill-list">
        {skills.map(([k, v]) => (
          <div key={k} data-reveal><dt>{k}</dt><dd>{v.join(' · ')}</dd></div>
        ))}
      </dl>
    </section>
  );
}

function About() {
  return (
    <section className="about" id="about">
      <div className="sec-head" data-reveal><span className="kicker">About</span></div>
      <div className="about-text" data-reveal>
        <p className="lead">I’m Danishpreet, a React Native and React developer from Amritsar.</p>
        <p>For the last few years I’ve been the sole developer on production mobile apps, taking them from Figma files to the Play Store and App Store. Outside work I build things of my own: MedSaver, which helps people find cheaper generic medicines, and mobile games like Snack Jam and Prompt Injection, because I love making games.</p>
        <p>This planet is one of those side projects too.</p>
      </div>
    </section>
  );
}

function Contact() {
  return (
    <section className="contact" id="contact">
      <div data-reveal>
        <span className="kicker">Contact</span>
        <h2>Say hello.</h2>
        <p>I’m open to React Native, React and mobile roles, remote or in India.</p>
        <div className="panel-actions">
          <a className="btn play" href={CV} download>Download CV</a>
          <a className="btn skip" href={'mailto:' + EMAIL}>{EMAIL}</a>
          <a className="btn skip" href={LINKEDIN} target="_blank" rel="noreferrer">LinkedIn</a>
          <a className="btn skip" href={GITHUB} target="_blank" rel="noreferrer">GitHub</a>
        </div>
      </div>
    </section>
  );
}

function CaseStudy({ p, nav }: { p: Project; nav: ReturnType<typeof navigateFactory> }) {
  useReveal();
  const idx = projects.findIndex((x) => x.id === p.id);
  const next = projects[(idx + 1) % projects.length];
  return (
    <main className="case">
      <header className="topbar">
        <a className="brand" href="/" onClick={(e) => nav(e, '/')}><s />Pocket Planet</a>
        <a className="textlink" href={'/#p-' + p.id} onClick={(e) => nav(e, '/#p-' + p.id)}>← Back to Selected Work</a>
      </header>
      <div className="case-hero" data-reveal>
        <img className="emblem" src={'/emblems/emblem-' + p.id + '.webp'} alt="" />
        <span className="kicker">{p.num} · {p.kind} · {p.landmark}</span>
        <h1>{p.name}</h1>
        <p className="tagline">{p.tagline}</p>
        {p.credit && <p className="credit">{p.credit}</p>}
      </div>
      <div className="case-shots" data-reveal><Shots p={p} big /></div>
      <div className="case-grid">
        <div data-reveal><h2>The problem</h2><p>{p.problem}</p></div>
        <div data-reveal><h2>What I did</h2><ul className="did">{p.did.map((d) => <li key={d}>{d}</li>)}</ul></div>
        <div data-reveal>
          <h2>Stack</h2><ul className="stack">{p.stack.map((s) => <li key={s}>{s}</li>)}</ul>
          <dl className="facts">
            {p.facts.map((f) => <div key={f.label}><dt>{f.label}</dt><dd>{f.value}</dd></div>)}
            {p.status && <div><dt>Status</dt><dd>{p.status}</dd></div>}
          </dl>
          <div className="links">{p.links.map((l) => <a key={l.href} className="btn skip" href={l.href} target="_blank" rel="noreferrer">{l.label} ↗</a>)}</div>
        </div>
      </div>
      <a className="next" href={'/work/' + next.id} onClick={(e) => nav(e, '/work/' + next.id)} data-reveal>
        <span className="kicker">Next landmark · {next.num}</span>
        <strong>{next.name}</strong>
        <img className="emblem" src={'/emblems/emblem-' + next.id + '.webp'} alt="" loading="lazy" />
      </a>
    </main>
  );
}

function Footer({ nav }: { nav: ReturnType<typeof navigateFactory> }) {
  return (
    <footer className="footer">
      <a href="/" onClick={(e) => nav(e, '/')}>Danishpreet Singh</a>
      <span>Amritsar, India</span>
      <a href={'mailto:' + EMAIL}>{EMAIL}</a>
    </footer>
  );
}
