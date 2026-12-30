import { useCallback, useEffect, useMemo, useRef, useState } from 'react';
import { projects, byId, type Project } from './data';
import type { WorldHandle, Label, ViewState } from './planet/scene';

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
type Nav = ReturnType<typeof navigateFactory>;

const HOME_TITLE = 'Danishpreet Singh · React Native & React developer';

export default function App() {
  const { path, go } = useRoute();
  const nav = navigateFactory(go);
  const m = path.match(/^\/work\/([a-z]+)\/?$/);
  const project = m ? byId(m[1]) : undefined;
  useEffect(() => {
    if (project) {
      window.scrollTo(0, 0);
      document.title = project.name + ' case study · Danishpreet Singh';
      document.querySelector('meta[name=description]')?.setAttribute('content', project.name + ': ' + project.tagline);
      document.querySelector('meta[property="og:description"]')?.setAttribute('content', project.name + ': ' + project.tagline);
    } else {
      document.title = HOME_TITLE;
      const hash = location.hash;
      if (hash) setTimeout(() => document.querySelector(hash)?.scrollIntoView(), 30);
    }
  }, [project, path]);
  return (
    <>
      {project ? <CaseStudy p={project} nav={nav} /> : <Home nav={nav} />}
      <Footer nav={nav} />
    </>
  );
}

/* ---------- shared 3D stage (home) ---------- */
type Section = { key: string; el: HTMLElement };

function Home({ nav }: { nav: Nav }) {
  const [collected, setCollected] = useState<string[]>([]);
  const [active, setActive] = useState<string | null>(null);
  const [panelOpen, setPanelOpen] = useState(false);
  const [started, setStarted] = useState(false);
  const [loaded, setLoaded] = useState(false);
  const [noGL, setNoGL] = useState(false);
  const canvasRef = useRef<HTMLCanvasElement>(null);
  const handle = useRef<WorldHandle | null>(null);
  const [labels, setLabels] = useState<Record<string, Label>>({});
  const [, setAnchors] = useState<Record<string, Label>>({});
  const [expLocal, setExpLocal] = useState(0);
  const [hover, setHover] = useState<string | null>(null);
  const reduced = useMemo(() => matchMedia('(prefers-reduced-motion: reduce)').matches, []);
  const sections = useRef<Section[]>([]);
  const activeRef = useRef<string | null>(null);
  const manualUntil = useRef(0);
  const collectedRef = useRef<string[]>([]);
  collectedRef.current = collected;

  const start = useCallback(async () => {
    if (handle.current) return;
    setStarted(true);
    try {
      const test = document.createElement('canvas');
      if (!(test.getContext('webgl2') || test.getContext('webgl'))) throw new Error('no webgl');
      const mod = await import('./planet/scene');
      if (!canvasRef.current || handle.current) return;
      handle.current = mod.createWorld({
        canvas: canvasRef.current,
        reduced,
        mobile: innerWidth < 760,
        onPick: (id) => openProject(id, true),
        onHover: (id) => setHover(id),
        onReady: () => setLoaded(true),
        onLabels: (l) => setLabels(l),
        onAnchors: (a) => setAnchors(a),
      });
      handle.current.setCollected(collectedRef.current);
    } catch {
      setNoGL(true);
    }
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [reduced]);

  const openProject = useCallback((id: string, scroll = false) => {
    activeRef.current = id;
    setActive(id);
    setPanelOpen(true);
    setCollected((c) => (c.includes(id) ? c : [...c, id]));
    handle.current?.setActive(id);
    if (scroll) {
      const el = document.getElementById('p-' + id);
      if (el) {
        manualUntil.current = performance.now() + 1600;
        const r = el.getBoundingClientRect();
        scrollTo({ top: scrollY + r.top + r.height / 2 - innerHeight / 2, behavior: reduced ? 'auto' : 'smooth' });
      }
    }
  }, [reduced]);

  // load 3D after first interaction or idle
  useEffect(() => {
    let done = false;
    const go = () => { if (done) return; done = true; start(); cleanup(); };
    const cleanup = () => {
      removeEventListener('pointerdown', go);
      removeEventListener('wheel', go);
      removeEventListener('touchstart', go);
      removeEventListener('keydown', go);
      removeEventListener('scroll', go);
    };
    addEventListener('pointerdown', go, { passive: true });
    addEventListener('wheel', go, { passive: true });
    addEventListener('touchstart', go, { passive: true });
    addEventListener('keydown', go);
    addEventListener('scroll', go, { passive: true });
    const w = window as unknown as { requestIdleCallback?: (cb: () => void, o?: { timeout: number }) => number };
    let idle = 0;
    const t = setTimeout(() => {
      if (w.requestIdleCallback) idle = w.requestIdleCallback(go, { timeout: 2500 });
      else go();
    }, 1400);
    return () => { cleanup(); clearTimeout(t); void idle; };
  }, [start]);

  useEffect(() => { handle.current?.setCollected(collected); }, [collected]);

  // scroll -> view state
  useEffect(() => {
    const keys = ['hero', ...ORDER, 'experience', 'skills', 'about', 'contact'];
    sections.current = keys.map((k) => ({ key: k, el: document.querySelector<HTMLElement>('[data-scene="' + k + '"]')! })).filter((s) => s.el);
    let raf = 0;
    const update = () => {
      raf = 0;
      const mid = scrollY + innerHeight / 2;
      const ss = sections.current.map((s) => {
        const r = s.el.getBoundingClientRect();
        const top = r.top + scrollY;
        return { key: s.key, top, bottom: top + r.height, centre: top + r.height / 2 };
      });
      if (!ss.length) return;
      let i = 0;
      for (let j = 0; j < ss.length; j++) if (mid >= ss[j].top) i = j;
      const cur = ss[i];
      const local = Math.min(1, Math.max(0, (mid - cur.top) / Math.max(1, cur.bottom - cur.top)));
      // blend toward next section near the boundary (after 70% of the section)
      let next = cur.key, blend = 0;
      if (i < ss.length - 1 && local > 0.72) { next = ss[i + 1].key; blend = (local - 0.72) / 0.28 * 0.5; }
      if (i > 0 && local < 0.28) { /* coming from previous: handled by previous section's blend */ }
      // symmetric: if near start, blend from previous
      let key = cur.key;
      if (i > 0 && local < 0.28) { key = ss[i - 1].key; next = cur.key; blend = 0.5 + (local / 0.28) * 0.5; }
      const v: ViewState = { key, local, next, blend };
      handle.current?.setView(v);
      document.documentElement.dataset.scene = cur.key;
      if (cur.key === 'experience') setExpLocal((prev) => (Math.abs(prev - local) > 0.01 ? local : prev));
      // active project from scroll
      if (performance.now() > manualUntil.current) {
        const pid = ORDER.includes(cur.key) ? cur.key : null;
        if (pid !== activeRef.current) {
          activeRef.current = pid;
          setActive(pid);
          setPanelOpen(!!pid);
          handle.current?.setActive(pid);
          if (pid) setCollected((c) => (c.includes(pid) ? c : [...c, pid]));
        }
      }
      const bar = document.getElementById('progress');
      if (bar) bar.style.transform = 'scaleX(' + Math.min(1, scrollY / Math.max(1, document.documentElement.scrollHeight - innerHeight)) + ')';
    };
    const onScroll = () => { if (!raf) raf = requestAnimationFrame(update); };
    addEventListener('scroll', onScroll, { passive: true });
    addEventListener('resize', onScroll);
    update();
    return () => { removeEventListener('scroll', onScroll); removeEventListener('resize', onScroll); if (raf) cancelAnimationFrame(raf); };
  }, [loaded]);

  useEffect(() => {
    const onKey = (e: KeyboardEvent) => { if (e.key === 'Escape') setPanelOpen(false); };
    addEventListener('keydown', onKey);
    return () => removeEventListener('keydown', onKey);
  }, []);

  const spin = () => {
    if (!handle.current) { start(); return; }
    handle.current.spin();
  };
  const to = (sel: string) => (e: React.MouseEvent) => {
    e.preventDefault();
    document.querySelector(sel)?.scrollIntoView({ behavior: reduced ? 'auto' : 'smooth' });
  };

  const p = active ? byId(active) : undefined;
  const scene = typeof document !== 'undefined' ? '' : '';
  void scene;

  return (
    <>
      <div className="space-bg" aria-hidden="true" />
      <div className={'stage' + (loaded ? ' loaded' : '')} aria-hidden="true">
        <picture className="poster">
          <source media="(max-width: 759px)" srcSet="/img/poster-mobile.webp" />
          <img src="/img/poster-desktop.webp" alt="" width={1440} height={900} fetchPriority="high" />
        </picture>
        <canvas ref={canvasRef} className={'gl' + (loaded ? ' show' : '')} />
      </div>
      <div className="progress" aria-hidden="true"><i id="progress" /></div>

      <header className="topbar">
        <a className="brand" href="#top" onClick={to('#top')}><s />Pocket Planet <span>· Portfolio</span></a>
        <nav className="topnav" aria-label="Sections">
          <a href="#work" onClick={to('#work')}>Work</a>
          <a href="#experience" onClick={to('#experience')}>Experience</a>
          <a href="#skills" onClick={to('#skills')}>Skills</a>
          <a href="#about" onClick={to('#about')}>About</a>
          <a href="#contact" onClick={to('#contact')}>Contact</a>
        </nav>
        <div className="coins" aria-live="polite"><i />{collected.length} / 7 coins</div>
      </header>

      {/* landmark labels over the hero */}
      <div className="labels" aria-hidden={false}>
        {loaded && ORDER.map((id) => {
          const l = labels[id];
          const pr = byId(id)!;
          if (!l || !l.visible) return null;
          return (
            <button key={id} className={'lbl' + (collected.includes(id) ? ' got' : '') + (hover === id ? ' hot' : '')} style={{ left: l.x, top: l.y }} onClick={() => openProject(id, true)}>
              <b>{pr.num}</b>{pr.name}
            </button>
          );
        })}
      </div>

      <main>
        <section className="hero" id="top" data-scene="hero">
          <div className="hero-copy">
            <p className="eyebrow"><i />Open to React Native &amp; React roles</p>
            <h1>Danishpreet<br /><em>Singh</em></h1>
            <p className="role">React Native &amp; React developer</p>
            <p className="sub">Seven projects on one small planet, lit by the coins you collect. Spin it, visit a landmark and see what I built.</p>
            <div className="cta">
              <button className="btn play" onClick={spin}>{started && !loaded ? 'Loading the planet…' : 'Spin the planet'} <span aria-hidden="true">↻</span></button>
              <a className="btn ghost" href="#work" onClick={to('#work')}>Skip to the work <span aria-hidden="true">↗</span></a>
            </div>
          </div>
          <p className="hint">Drag or swipe to spin · hover a landmark to lift it · tap to open it</p>
          {noGL && <p className="hint">3D isn’t available in this browser, so here is the portfolio below.</p>}
        </section>

        {projects.map((pr, i) => (
          <section key={pr.id} className={'story' + (i % 2 ? ' alt' : '')} id={'p-' + pr.id} data-scene={pr.id}>
            {i === 0 && <span id="work" className="work-anchor" />}
            <div className="story-inner">
              <div className="story-card">
                <span className="eyebrow">{pr.num} · {pr.landmark} · {pr.kind}</span>
                <h2>{pr.name}</h2>
                <p className="tagline">{pr.tagline}</p>
                {pr.credit && <p className="credit">{pr.credit}</p>}
                <button className="btn ghost small" onClick={() => openProject(pr.id)}>Open project panel</button>
              </div>
            </div>
          </section>
        ))}

        <Experience local={expLocal} />
        <Skills />
        <About />
        <Contact />
      </main>

      {p && panelOpen && (
        <ProjectPanel p={p} nav={nav} collected={collected.length} onClose={() => setPanelOpen(false)} />
      )}
    </>
  );
}

function ProjectPanel({ p, nav, collected, onClose }: { p: Project; nav: Nav; collected: number; onClose: () => void }) {
  return (
    <aside className="panel" aria-labelledby={'panel-' + p.id}>
      <div className="panel-head">
        <span className="eyebrow">{p.num} · {p.landmark}</span>
        <button className="x" onClick={onClose} aria-label="Close panel">×</button>
      </div>
      <h3 id={'panel-' + p.id}>{p.name}</h3>
      <p className="pitch">{p.tagline}</p>
      <ul className="tags">{p.tags.map((t) => <li key={t}>{t}</li>)}</ul>
      {(p.credit || p.status) && <p className="credit">{[p.credit, p.status].filter(Boolean).join(' · ')}</p>}
      <div className="panel-actions">
        {p.links.map((l) => (
          <a key={l.href} className={'btn small ' + (l.kind === 'github' ? 'ghost' : 'play')} href={l.href} target="_blank" rel="noreferrer">{l.label} <span aria-hidden="true">↗</span></a>
        ))}
        <a className="btn small ghost" href={'/work/' + p.id} onClick={(e) => nav(e, '/work/' + p.id)}>Case study <span aria-hidden="true">→</span></a>
      </div>
      <p className="coin-note"><i />{collected < 7 ? 'Coin collected · ' + collected + ' / 7 · each coin lights more of the city' : 'All seven coins collected · the city is fully lit'}</p>
    </aside>
  );
}

const timeline = [
  { id: 'scriptbox', when: 'Jul 2023 – Nov 2023', title: 'Web Developer Intern', where: 'Scriptbox', text: 'Worked on the frontend of Scriptbox’s tiffin service website in React.' },
  { id: 'ikior', when: 'Dec 2023 – Jan 2024', title: 'React Native Developer Intern', where: 'Ikior', text: 'Worked on sleep-tracking logic using the phone’s motion sensors, and built React Native screens from Figma.' },
  { id: 'trainee', when: 'Jan 2024 – Jul 2024', title: 'Software Trainee', where: 'Laurasia and Gondwana Consultancy LLP · Amritsar', text: 'Started building production React Native apps and turning Figma designs into reusable components.' },
  { id: 'engineer', when: 'Aug 2024 – present', title: 'Software Engineer', where: 'Laurasia and Gondwana Consultancy LLP · Amritsar', text: 'Promoted from Software Trainee. Sole developer of ProfinWealth and Wysely, two React Native apps on Google Play.' },
  { id: 'award', when: 'Dec 2026', title: 'Lasting Impression Award', where: 'Laurasia and Gondwana Consultancy LLP', text: 'Received the company’s Lasting Impression Award.' },
];

function Experience({ local }: { local: number }) {
  return (
    <section className="experience" id="experience" data-scene="experience">
      <div className="exp-sticky">
        <div className="sec-head">
          <span className="eyebrow">Experience · one moon per role</span>
          <h2>Since 2023,<br /><em>five orbits.</em></h2>
          <p>From a React website internship to sole developer of two apps on Google Play. The rocket flies the route as you scroll.</p>
        </div>
        {timeline.map((t, i) => {
          const cur = Math.round(Math.min(1, Math.max(0, (local - 0.04) / 0.92)) * (timeline.length - 1));
          const style: React.CSSProperties = {};
          return (
            <article key={t.id} className={'moon-card m-' + t.id + (cur === i ? ' current' : '')} style={style}>
              <span className="when">{t.when}</span>
              <h3>{t.title}</h3>
              <p className="where">{t.where}</p>
              <p>{t.text}</p>
            </article>
          );
        })}
      </div>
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
    <section className="skills" id="skills" data-scene="skills">
      <div className="skills-inner">
        <div className="sec-head">
          <span className="eyebrow">Skills</span>
          <h2>What I<br /><em>build with.</em></h2>
          <p className="nudge-hint">Drag the floating shapes to nudge them.</p>
        </div>
        <dl className="skill-list">
          {skills.map(([k, v]) => (
            <div key={k}><dt>{k}</dt><dd>{v.map((s) => <span key={s}>{s}</span>)}</dd></div>
          ))}
        </dl>
      </div>
    </section>
  );
}

function About() {
  return (
    <section className="about" id="about" data-scene="about">
      <div className="about-text">
        <span className="eyebrow">About</span>
        <p className="lead">I’m Danishpreet, a React Native and React developer from Amritsar.</p>
        <p>Since 2023 I’ve worked on production mobile apps, and as sole developer I’ve taken them from Figma files to the Play Store and App Store. Outside work I build things of my own: MedSaver, which helps people find cheaper generic medicines, and mobile games like Snack Jam and Prompt Injection, because I love making games.</p>
        <p>This planet is one of those side projects too.</p>
      </div>
    </section>
  );
}

function Contact() {
  return (
    <section className="contact" id="contact" data-scene="contact">
      <div className="contact-inner">
        <span className="eyebrow">Contact · the beacon</span>
        <h2>Say <em>hello.</em></h2>
        <p>I’m open to React Native, React and mobile roles, remote or in India.</p>
        <div className="panel-actions">
          <a className="btn play" href={CV} download>Download CV</a>
          <a className="btn ghost" href={'mailto:' + EMAIL}>Email</a>
          <a className="btn ghost" href={LINKEDIN} target="_blank" rel="noreferrer">LinkedIn</a>
          <a className="btn ghost" href={GITHUB} target="_blank" rel="noreferrer">GitHub</a>
        </div>
        <a className="mail" href={'mailto:' + EMAIL}>{EMAIL}</a>
      </div>
    </section>
  );
}

/* ---------- case study ---------- */
function CaseStudy({ p, nav }: { p: Project; nav: Nav }) {
  const idx = projects.findIndex((x) => x.id === p.id);
  const next = projects[(idx + 1) % projects.length];
  return (
    <main className="case">
      <div className="space-bg dim" aria-hidden="true" />
      <header className="topbar">
        <a className="brand" href="/" onClick={(e) => nav(e, '/')}><s />Pocket Planet <span>· Portfolio</span></a>
        <nav className="topnav" aria-label="Sections">
          <a href="/#work" onClick={(e) => nav(e, '/#work')}>← All work</a>
        </nav>
        <a className="btn small ghost" href={'mailto:' + EMAIL}>Contact</a>
      </header>
      <div className="case-hero">
        <span className="eyebrow">{p.num} · {p.kind} · {p.landmark}</span>
        <h1>{p.name}</h1>
        <p className="tagline">{p.tagline}</p>
        {p.credit && <p className="credit">{p.credit}</p>}
        <div className="panel-actions">
          {p.links.map((l) => <a key={l.href} className={'btn small ' + (l.kind === 'github' ? 'ghost' : 'play')} href={l.href} target="_blank" rel="noreferrer">{l.label} ↗</a>)}
        </div>
      </div>
      <div className={'case-shots' + (p.shots.every((s) => s.kind === 'phone') ? ' phones' : '')}>
        {p.shots.map((s) => (
          <figure key={s.src} className={'frame ' + s.kind}>
            <img src={s.src} alt={s.alt} loading="lazy" decoding="async" />
          </figure>
        ))}
      </div>
      <div className="case-grid">
        <div><h2>The problem</h2><p>{p.problem}</p></div>
        <div><h2>What I built</h2><ul className="did">{p.did.map((d) => <li key={d}>{d}</li>)}</ul></div>
        <div>
          <h2>Stack</h2><ul className="stack">{p.stack.map((s) => <li key={s}>{s}</li>)}</ul>
          <h2>Results</h2>
          <dl className="facts">
            {p.facts.map((f) => <div key={f.label}><dt>{f.label}</dt><dd>{f.value}</dd></div>)}
            {p.status && <div><dt>Status</dt><dd>{p.status}</dd></div>}
            {!p.facts.length && !p.status && <div><dt>Type</dt><dd>{p.kind}</dd></div>}
          </dl>
        </div>
      </div>
      <a className="next" href={'/work/' + next.id} onClick={(e) => nav(e, '/work/' + next.id)}>
        <span className="eyebrow">Next case study · {next.num}</span>
        <strong>{next.name}</strong>
        <span className="next-tag">{next.tagline}</span>
      </a>
    </main>
  );
}

function Footer({ nav }: { nav: Nav }) {
  return (
    <footer className="footer">
      <a href="/" onClick={(e) => nav(e, '/')}>Danishpreet Singh</a>
      <span>Amritsar, India</span>
      <a href={'mailto:' + EMAIL}>{EMAIL}</a>
    </footer>
  );
}
