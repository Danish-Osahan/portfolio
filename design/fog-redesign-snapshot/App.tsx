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
  const [visited, setVisited] = useState<string[]>([]);
  const [active, setActive] = useState<string | null>(null);
  const [started, setStarted] = useState(false);
  const [loaded, setLoaded] = useState(false);
  const [noGL, setNoGL] = useState(false);
  const canvasRef = useRef<HTMLCanvasElement>(null);
  const handle = useRef<WorldHandle | null>(null);
  const [labels, setLabels] = useState<Record<string, Label>>({});
  const [expLocal, setExpLocal] = useState(0);
  const [hover, setHover] = useState<string | null>(null);
  const reduced = useMemo(() => matchMedia('(prefers-reduced-motion: reduce)').matches, []);
  const sections = useRef<Section[]>([]);
  const activeRef = useRef<string | null>(null);
  const visitedRef = useRef<string[]>([]);
  visitedRef.current = visited;

  const goTo = useCallback((id: string) => {
    const el = document.getElementById('p-' + id);
    if (!el) return;
    const r = el.getBoundingClientRect();
    scrollTo({ top: scrollY + r.top + r.height / 2 - innerHeight / 2, behavior: reduced ? 'auto' : 'smooth' });
  }, [reduced]);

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
        onPick: goTo,
        onHover: setHover,
        onReady: () => setLoaded(true),
        onLabels: setLabels,
      });
      handle.current.setCollected(visitedRef.current);
    } catch {
      setNoGL(true);
    }
  }, [reduced, goTo]);

  // load 3D after first interaction or idle
  useEffect(() => {
    let done = false;
    const evs = ['pointerdown', 'wheel', 'touchstart', 'keydown', 'scroll'] as const;
    const go = () => { if (done) return; done = true; start(); cleanup(); };
    const cleanup = () => evs.forEach((e) => removeEventListener(e, go));
    evs.forEach((e) => addEventListener(e, go, { passive: true }));
    const t = setTimeout(go, 900);
    return () => { cleanup(); clearTimeout(t); };
  }, [start]);

  useEffect(() => { handle.current?.setCollected(visited); }, [visited]);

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
        return { key: s.key, top, bottom: top + r.height };
      });
      if (!ss.length) return;
      let i = 0;
      for (let j = 0; j < ss.length; j++) if (mid >= ss[j].top) i = j;
      const cur = ss[i];
      const local = Math.min(1, Math.max(0, (mid - cur.top) / Math.max(1, cur.bottom - cur.top)));
      let key = cur.key, next = cur.key, blend = 0;
      if (i < ss.length - 1 && local > 0.72) { next = ss[i + 1].key; blend = (local - 0.72) / 0.28 * 0.5; }
      if (i > 0 && local < 0.28) { key = ss[i - 1].key; next = cur.key; blend = 0.5 + (local / 0.28) * 0.5; }
      const v: ViewState = { key, local, next, blend };
      handle.current?.setView(v);
      if (cur.key === 'experience') setExpLocal((prev) => (Math.abs(prev - local) > 0.01 ? local : prev));
      const pid = ORDER.includes(cur.key) ? cur.key : null;
      if (pid !== activeRef.current) {
        activeRef.current = pid;
        setActive(pid);
        handle.current?.setActive(pid);
        if (pid) setVisited((c) => (c.includes(pid) ? c : [...c, pid]));
      }
    };
    const onScroll = () => { if (!raf) raf = requestAnimationFrame(update); };
    addEventListener('scroll', onScroll, { passive: true });
    addEventListener('resize', onScroll);
    update();
    return () => { removeEventListener('scroll', onScroll); removeEventListener('resize', onScroll); if (raf) cancelAnimationFrame(raf); };
  }, [loaded]);

  const to = (sel: string) => (e: React.MouseEvent) => {
    e.preventDefault();
    document.querySelector(sel)?.scrollIntoView({ behavior: reduced ? 'auto' : 'smooth' });
  };

  return (
    <>
      <div className="stage" aria-hidden="true">
        <canvas ref={canvasRef} className={'gl' + (loaded ? ' show' : '')} />
      </div>

      <header className="topbar">
        <a className="brand" href="#top" onClick={to('#top')}>Danishpreet Singh</a>
        <nav className="links" aria-label="Sections">
          <a href="#work" onClick={to('#work')}>Work</a>
          <a href="#experience" onClick={to('#experience')}>Experience</a>
          <a href="#contact" onClick={to('#contact')}>Contact</a>
        </nav>
        <ol className="windows" aria-label="Projects, lit once you have seen them">
          {ORDER.map((id) => {
            const pr = byId(id)!;
            const on = visited.includes(id);
            return (
              <li key={id}>
                <button className={(on ? 'on' : '') + (active === id ? ' here' : '')} onClick={() => goTo(id)} aria-label={pr.name + (on ? ', seen' : '')} title={pr.name} />
              </li>
            );
          })}
        </ol>
      </header>

      <div className="labels">
        {loaded && ORDER.map((id) => {
          const l = labels[id];
          if (!l || !l.visible) return null;
          return (
            <button key={id} className={'lbl' + (hover === id ? ' hot' : '') + (visited.includes(id) ? ' on' : '')} style={{ left: l.x, top: l.y }} onClick={() => goTo(id)}>
              {byId(id)!.name}
            </button>
          );
        })}
      </div>

      <main>
        <section className="hero" id="top" data-scene="hero">
          <h1 className="ui">Danishpreet<br />Singh</h1>
          <div className="hero-foot ui">
            <p className="lede">I build React Native apps. I wrote ProfinWealth and Wysely on my own, and they're live on Google Play.</p>
            <p className="meta">Amritsar, Punjab · open to React Native and React roles, remote or in India</p>
            <div className="acts">
              <a href="#work" onClick={to('#work')}>The seven projects ↓</a>
              <a href={CV} download>CV (PDF)</a>
            </div>
          </div>
          <p className="hint">{noGL ? 'This browser has no WebGL, so the planet is off. Everything else is below.' : started && !loaded ? 'Loading the planet' : 'Drag to turn the planet. A project’s windows light up once you’ve seen it.'}</p>
        </section>

        {projects.map((pr, i) => (
          <section key={pr.id} className="story" id={'p-' + pr.id} data-scene={pr.id}>
            {i === 0 && <span id="work" />}
            <div className="story-inner">
              <ProjectText p={pr} nav={nav} />
            </div>
          </section>
        ))}

        <Experience local={expLocal} />
        <Skills />
        <About />
        <Contact />
      </main>
    </>
  );
}

function ProjectText({ p, nav }: { p: Project; nav: Nav }) {
  return (
    <article className="proj ui">
      <p className="kind">{p.kind}</p>
      <h2>{p.name}</h2>
      <p className="tagline">{p.tagline}</p>
      <p className="tags">{p.tags.join(' / ')}</p>
      {(p.credit || p.status) && <p className="credit">{[p.credit, p.status].filter(Boolean).join('. ')}</p>}
      <div className="acts">
        <a href={'/work/' + p.id} onClick={(e) => nav(e, '/work/' + p.id)}>Case study →</a>
        {p.links.map((l) => <a key={l.href} href={l.href} target="_blank" rel="noreferrer">{l.label} ↗</a>)}
      </div>
    </article>
  );
}

const timeline = [
  { id: 'scriptbox', when: 'Jul–Nov 2023', title: 'Web Developer Intern', where: 'Scriptbox', text: 'Frontend for Scriptbox’s tiffin service website, in React.' },
  { id: 'ikior', when: 'Dec 2023–Jan 2024', title: 'React Native Developer Intern', where: 'Ikior', text: 'Sleep tracking from the phone’s motion sensors, and React Native screens from Figma.' },
  { id: 'trainee', when: 'Jan–Jul 2024', title: 'Software Trainee', where: 'Laurasia and Gondwana Consultancy, Amritsar', text: 'First production React Native apps. Figma designs turned into reusable components.' },
  { id: 'engineer', when: 'Aug 2024–now', title: 'Software Engineer', where: 'Laurasia and Gondwana Consultancy, Amritsar', text: 'Promoted from trainee. Only developer on ProfinWealth and Wysely, both on Google Play.' },
  { id: 'award', when: 'Dec 2026', title: 'Lasting Impression Award', where: 'Laurasia and Gondwana Consultancy', text: 'The company’s Lasting Impression Award.' },
];

function Experience({ local }: { local: number }) {
  const cur = Math.round(Math.min(1, Math.max(0, (local - 0.04) / 0.92)) * (timeline.length - 1));
  const t = timeline[cur];
  return (
    <section className="experience" id="experience" data-scene="experience">
      <div className="exp-sticky">
        <h2 className="exp-head ui">From a tiffin-service website to two apps on Google Play</h2>
        <div className="exp-now ui" aria-live="polite">
          <p className="when">{t.when}</p>
          <h3>{t.title}</h3>
          <p className="where">{t.where}</p>
          <p className="what">{t.text}</p>
        </div>
        <ol className="exp-track ui">
          {timeline.map((x, i) => <li key={x.id} className={i === cur ? 'here' : i < cur ? 'past' : ''}>{x.when}</li>)}
        </ol>
        {/* every role stays in the page for screen readers and no-JS readers */}
        <ul className="sr">{timeline.map((x) => <li key={x.id}>{x.when}: {x.title}, {x.where}. {x.text}</li>)}</ul>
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
      <dl className="skill-list ui">
        {skills.map(([k, v]) => (
          <div key={k}><dt>{k}</dt><dd>{v.join(', ')}</dd></div>
        ))}
      </dl>
    </section>
  );
}

function About() {
  return (
    <section className="about" id="about" data-scene="about">
      <div className="about-text ui">
        <p className="big">I built this planet in Blender and three.js. Each building on it is one of the projects above.</p>
        <p>I've been writing production mobile apps since 2023, and I've taken two of them from Figma files to the Play Store and App Store on my own. Outside work I build MedSaver, which finds cheaper generic medicines for the same salt, and small games like Snack Jam and Prompt Injection.</p>
      </div>
    </section>
  );
}

function Contact() {
  return (
    <section className="contact" id="contact" data-scene="contact">
      <div className="contact-inner ui">
        <a className="mail" href={'mailto:' + EMAIL}>{EMAIL.split('@')[0]}<wbr />@{EMAIL.split('@')[1]}</a>
        <p>Hiring for React Native or React? Write to me. I'm in Amritsar and happy to work remotely.</p>
        <div className="acts">
          <a href={CV} download>CV (PDF)</a>
          <a href={LINKEDIN} target="_blank" rel="noreferrer">LinkedIn ↗</a>
          <a href={GITHUB} target="_blank" rel="noreferrer">GitHub ↗</a>
        </div>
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
      <header className="topbar">
        <a className="brand" href="/" onClick={(e) => nav(e, '/')}>Danishpreet Singh</a>
        <nav className="links" aria-label="Sections">
          <a href="/#work" onClick={(e) => nav(e, '/#work')}>← All work</a>
          <a href={'mailto:' + EMAIL}>Contact</a>
        </nav>
      </header>
      <div className="case-hero">
        <p className="kind">{p.kind}</p>
        <h1>{p.name}</h1>
        <p className="tagline">{p.tagline}</p>
        {p.credit && <p className="credit">{p.credit}</p>}
        <div className="acts">
          {p.links.map((l) => <a key={l.href} href={l.href} target="_blank" rel="noreferrer">{l.label} ↗</a>)}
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
          <h2>Stack</h2><p>{p.stack.join(', ')}</p>
          <dl className="facts">
            {p.facts.map((f) => <div key={f.label}><dt>{f.label}</dt><dd>{f.value}</dd></div>)}
            {p.status && <div><dt>Status</dt><dd>{p.status}</dd></div>}
          </dl>
        </div>
      </div>
      <a className="next" href={'/work/' + next.id} onClick={(e) => nav(e, '/work/' + next.id)}>
        <span className="kind">Next</span>
        <strong>{next.name} →</strong>
      </a>
    </main>
  );
}

function Footer({ nav }: { nav: Nav }) {
  return (
    <footer className="footer">
      <a href="/" onClick={(e) => nav(e, '/')}>Danishpreet Singh</a>
      <span>Amritsar, Punjab</span>
      <a href={'mailto:' + EMAIL}>{EMAIL}</a>
    </footer>
  );
}
