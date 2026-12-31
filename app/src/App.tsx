import { useCallback, useEffect, useState } from 'react';
import { projects, byId, EMAIL, type Project } from './data';
import Home from './desk3d/Desk3D';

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

/* ---------- case study ---------- */
const CLIPS = new Set(['profinwealth', 'medsaver', 'promptinjection', 'snackjam', 'threads']);

// tilt of each taped print, so the sheet looks put together by hand and not by a grid
const TILT = [-2.2, 1.6, -0.8, 2.4, -1.4];

function CaseStudy({ p, nav }: { p: Project; nav: Nav }) {
  const idx = projects.findIndex((x) => x.id === p.id);
  const next = projects[(idx + 1) % projects.length];
  const phone = p.shots.every((s) => s.kind === 'phone');
  const hero = p.shots[0];
  const store = p.links.some((l) => l.kind === 'store');
  const stamp = store ? 'Shipped · on the store' : p.status ? 'Not published' : p.links.some((l) => l.kind === 'live') ? 'Live on the web' : 'Built';
  return (
    <main className="dossier">
      <header className="topbar">
        <a className="brand" href="/" onClick={(e) => nav(e, '/')}>Danishpreet Singh</a>
        <nav className="links" aria-label="Sections">
          <a href="/#top" onClick={(e) => nav(e, '/#top')}>← Back to the drawer</a>
          <a href={'mailto:' + EMAIL}>Contact</a>
        </nav>
      </header>

      <article className="folder">
        <p className="folder-tab">File {p.num} · {p.name}</p>
        <div className="sheet">
          <section className="sheet-head">
            <div className="head-copy">
              <p className="typed">{p.kind}</p>
              <h1>{p.name}</h1>
              <p className="lede">{p.tagline}</p>
              <p className="stamp" aria-label={'Status: ' + stamp}>{stamp}</p>
              <dl className="spec">
                {p.facts.map((f) => <div key={f.label}><dt>{f.label}</dt><dd>{f.value}</dd></div>)}
                {p.status && <div><dt>Status</dt><dd>{p.status}</dd></div>}
                <div><dt>Parts</dt><dd>{p.stack.join(' / ')}</dd></div>
              </dl>
              {p.links.length > 0 && (
                <p className="sheet-links">{p.links.map((l) => <a key={l.href} href={l.href} target="_blank" rel="noreferrer">{l.label} ↗</a>)}</p>
              )}
            </div>
            <figure className={'held ' + (phone ? 'phone' : 'wide')}>
              <span className="mtape" aria-hidden="true" />
              {CLIPS.has(p.id)
                ? <video autoPlay muted loop playsInline poster={hero?.src}>
                    <source src={`/clips/${p.id}.webm`} type="video/webm" />
                    <source src={`/clips/${p.id}.mp4`} type="video/mp4" />
                  </video>
                : hero && <img src={hero.src} alt={hero.alt} />}
            </figure>
          </section>

          <section className="sheet-row">
            <h2>The brief</h2>
            <p>{p.problem}</p>
            {p.credit && <aside className="sticky">{p.credit}</aside>}
          </section>

          <section className="sheet-row">
            <h2>What I did</h2>
            <ul className="ticks">{p.did.map((d) => <li key={d}>{d}</li>)}</ul>
          </section>

          {p.shots.length > 1 && (
            <section className="prints" aria-label="Screens">
              {p.shots.map((s, i) => (
                <figure key={s.src} className={'print ' + s.kind} style={{ '--tilt': TILT[i % TILT.length] + 'deg' } as React.CSSProperties}>
                  <span className="mtape" aria-hidden="true" />
                  <img src={s.src} alt={s.alt} loading="lazy" decoding="async" />
                  <figcaption>fig. {i + 1}</figcaption>
                </figure>
              ))}
            </section>
          )}
        </div>
      </article>

      <a className="next-file" href={'/work/' + next.id} onClick={(e) => nav(e, '/work/' + next.id)}>
        <span className="folder-tab">File {next.num} · {next.name}</span>
        <span className="next-line"><strong>{next.name}</strong> {next.tagline} <b>Open →</b></span>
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
