import { useEffect, useRef, useState, type CSSProperties, type ReactNode } from 'react';
import { projects, byId, timeline, skills, EMAIL, LINKEDIN, GITHUB, CV } from '../data';
import hot from './hotspots.json';
import * as sfx from './sound';

type Nav = (e: React.MouseEvent<HTMLAnchorElement>, to: string) => void;
type Spot = { id: string; poly: number[][] };
type Shot = { w: number; h: number; spots: Spot[] };
const H = hot as unknown as Record<'a' | 'd' | 'f', Shot>;
// big areas first so a phone lying on the tablet stays clickable
for (const k of ['a', 'd'] as const) H[k].spots.sort((p, q) => place(q.poly).size - place(p.poly).size);

/** Where a spot sits on its still, in percent, and its outline relative to that box. */
function place(poly: number[][]) {
  const xs = poly.map((p) => p[0]), ys = poly.map((p) => p[1]);
  const x0 = Math.min(...xs), y0 = Math.min(...ys), w = Math.max(...xs) - x0, h = Math.max(...ys) - y0;
  const clip = 'polygon(' + poly.map(([x, y]) => `${((x - x0) / w) * 100}% ${((y - y0) / h) * 100}%`).join(',') + ')';
  return {
    area: { left: x0 + '%', top: y0 + '%', width: w + '%', height: h + '%', clipPath: clip } as CSSProperties,
    label: { left: xs.reduce((a, b) => a + b, 0) / xs.length + '%', top: ys.reduce((a, b) => a + b, 0) / ys.length + '%' } as CSSProperties,
    top: { left: x0 + w * 0.3 + '%', top: y0 + 2 + '%' } as CSSProperties,
    size: w * h,
  };
}

/** A rendered still at its own aspect ratio, so spots in percent always land on the right object. */
function Still({ name, w, h, alt, eager, children }: { name: string; w: number; h: number; alt: string; eager?: boolean; children?: ReactNode }) {
  return (
    <div className="still" style={{ aspectRatio: `${w} / ${h}` }}>
      <img
        src={`/desk/${name}.webp`}
        srcSet={`/desk/${name}-800.webp ${w / 2}w, /desk/${name}.webp ${w}w`}
        sizes="(max-width: 760px) 100vw, 100vw"
        width={w} height={h} alt={alt}
        loading={eager ? 'eager' : 'lazy'} decoding="async"
        {...(eager ? { fetchPriority: 'high' as const } : {})}
      />
      {children}
    </div>
  );
}

export default function DeskHome({ nav }: { nav: Nav }) {
  const [muted, setMuted] = useState(sfx.isMuted);
  const [hotId, setHotId] = useState<string | null>(null);
  const [role, setRole] = useState('engineer');
  const last = useRef<Record<string, number>>({});

  // audio may only start from a gesture
  useEffect(() => {
    const go = () => sfx.unlock();
    addEventListener('pointerdown', go, { passive: true });
    addEventListener('keydown', go);
    return () => { removeEventListener('pointerdown', go); removeEventListener('keydown', go); };
  }, []);

  // each set makes its sound as it comes into view: drawers slide, the lamp clicks, the phone buzzes
  useEffect(() => {
    const play: Record<string, () => void> = { work: () => sfx.drawer(), experience: () => sfx.drawer(), about: sfx.lampClick, contact: sfx.buzz };
    const io = new IntersectionObserver((es) => {
      for (const e of es) {
        const k = (e.target as HTMLElement).dataset.sound!;
        if (!e.isIntersecting || Date.now() - (last.current[k] || 0) < 5000) continue;
        last.current[k] = Date.now();
        play[k]?.();
      }
    }, { threshold: 0.35 });
    document.querySelectorAll('[data-sound]').forEach((el) => io.observe(el));
    return () => io.disconnect();
  }, []);

  const toggle = () => { sfx.unlock(); sfx.setMuted(!muted); setMuted(!muted); if (muted) setTimeout(sfx.lampClick, 30); };
  const jump = (sel: string) => (e: React.MouseEvent) => { e.preventDefault(); document.querySelector(sel)?.scrollIntoView({ behavior: 'smooth' }); };
  const r = timeline.find((t) => t.id === role)!;

  return (
    <>
      <header className="topbar">
        <a className="brand" href="#top" onClick={jump('#top')}>Danishpreet Singh</a>
        <nav className="links" aria-label="Sections">
          <a href="#work" onClick={jump('#work')}>Work</a>
          <a href="#experience" onClick={jump('#experience')}>Experience</a>
          <a href="#about" onClick={jump('#about')}>About</a>
          <a href="#contact" onClick={jump('#contact')}>Contact</a>
        </nav>
        <button className="snd" onClick={toggle} aria-pressed={!muted} title={muted ? 'Turn sound on' : 'Turn sound off'}>
          <span aria-hidden="true" className={'eq' + (muted ? '' : ' on')}><i /><i /><i /></span>
          <span className="snd-t">Sound {muted ? 'off' : 'on'}</span>
        </button>
      </header>

      <main className="desk">
        {/* the drawer front, with my name on masking tape */}
        <section className="opening" id="top">
          <Still name="opening" w={1600} h={1000} eager alt="A grey desk drawer, slightly open, with DANISHPREET SINGH handwritten on masking tape across the front." />
          <div className="opening-text">
            <h1 className="sr">Danishpreet Singh</h1>
            <p className="eyebrow">React Native &amp; React developer · Amritsar, Punjab</p>
            <p className="lede">I build React Native apps. I wrote ProfinWealth and Wysely on my own, and they’re live on Google Play.</p>
            <div className="acts">
              <a href="#work" onClick={jump('#work')}>Open the top drawer ↓</a>
              <a href={CV} download>CV (PDF)</a>
            </div>
          </div>
        </section>

        {/* top drawer: every phone is a project */}
        <section className="set" id="work" data-sound="work">
          <div className="set-head">
            <p className="eyebrow">Top drawer · work</p>
            <h2>The phones I test on</h2>
            <p className="note">Each one is a project. Pick one up.</p>
          </div>
          <Still name="work" w={H.a.w} h={H.a.h} alt="The open top drawer: test phones, a tablet, chargers and tangled cables, each phone labelled in marker on tape.">
            {H.a.spots.map((s, i) => {
              const p = byId(s.id)!, pl = place(s.poly);
              return (
                <span key={i}>
                  <a className={'spot' + (hotId === s.id ? ' hot' : '')} style={pl.area} href={'/work/' + p.id} aria-label={p.name + ' case study'}
                    onMouseEnter={() => { setHotId(s.id); sfx.tick(); }} onMouseLeave={() => setHotId(null)}
                    onFocus={() => setHotId(s.id)} onBlur={() => setHotId(null)}
                    onClick={(e) => { sfx.pickup(); nav(e, '/work/' + p.id); }} />
                  {i === H.a.spots.findIndex((x) => x.id === s.id) && <span className={'tape' + (hotId === s.id ? ' hot' : '')} style={s.id === 'promptinjection' ? pl.top : pl.label} aria-hidden="true">{p.name}</span>}
                </span>
              );
            })}
          </Still>
          <ol className="projects">
            {projects.map((p) => (
              <li key={p.id} className={hotId === p.id ? 'hot' : ''} onMouseEnter={() => setHotId(p.id)} onMouseLeave={() => setHotId(null)}>
                <span className="num">{p.num}</span>
                <div>
                  <h3><a href={'/work/' + p.id} onClick={(e) => { sfx.pickup(); nav(e, '/work/' + p.id); }}>{p.name}</a></h3>
                  <p className="kind">{p.kind}</p>
                  <p className="tagline">{p.tagline}</p>
                  <p className="tags">{p.tags.join(' · ')}</p>
                  {p.links.length > 0 && (
                    <p className="ext">{p.links.map((l) => <a key={l.href} href={l.href} target="_blank" rel="noreferrer">{l.label} ↗</a>)}</p>
                  )}
                </div>
              </li>
            ))}
          </ol>
        </section>

        {/* second drawer: old ID badges and the award */}
        <section className="set" id="experience" data-sound="experience">
          <div className="set-head">
            <p className="eyebrow">Second drawer · experience</p>
            <h2>Old badges</h2>
            <p className="note">Every job left a badge in here. Tap one.</p>
          </div>
          <div className="exp">
            <Still name="experience" w={H.d.w} h={H.d.h} alt="The second drawer: four ID badges on printed lanyards, from Scriptbox, Ikior and Laurasia and Gondwana Consultancy, lying on a Lasting Impression Award certificate.">
              {H.d.spots.map((s) => {
                const t = timeline.find((x) => x.id === s.id)!, pl = place(s.poly);
                return (
                  <button key={s.id} className={'spot' + (role === s.id ? ' sel' : '')} style={pl.area} aria-pressed={role === s.id}
                    aria-label={t.title + ', ' + t.where} onMouseEnter={sfx.tick} onClick={() => { setRole(s.id); sfx.clink(); }} />
                );
              })}
            </Still>
            <div className="role" aria-live="polite">
              <p className="when">{r.when}</p>
              <h3>{r.title}</h3>
              <p className="where">{r.where}</p>
              <p>{r.text}</p>
            </div>
          </div>
          <ol className="track">
            {timeline.map((t) => (
              <li key={t.id}><button className={role === t.id ? 'sel' : ''} onClick={() => { setRole(t.id); sfx.clink(); }}><span>{t.when}</span> {t.title}</button></li>
            ))}
          </ol>
        </section>

        {/* the desk top: who I am and what I use */}
        <section className="set" id="about" data-sound="about">
          <div className="set-head">
            <p className="eyebrow">Desk top · about</p>
            <h2>Where the apps get made</h2>
          </div>
          <Still name="desk" w={1600} h={1000} alt="My desk at night: a monitor with this drawer open in Blender, a laptop running a redux-saga file and the Metro bundler, a test phone on a stand, Goku and Luffy figures, a steel glass of chai, a notebook of Snack Jam level notes and a December 2026 calendar." />
          <div className="about">
            <div className="about-text">
              <p className="big">I built this desk in Blender. The monitor shows it open in the viewport; the drawers below it hold the work.</p>
              <p>I’ve been writing production mobile apps since 2023, and I’ve taken two of them from Figma files to the Play Store and App Store on my own. Outside work I build MedSaver, which finds cheaper generic medicines for the same salt, and small games like Snack Jam and Prompt Injection.</p>
            </div>
            <dl className="skills">
              {skills.map(([k, v]) => <div key={k}><dt>{k}</dt><dd>{v.join(', ')}</dd></div>)}
            </dl>
          </div>
        </section>

        {/* the phone on the desk: a message waiting to be written */}
        <section className="set contact" id="contact" data-sound="contact">
          <div className="contact-phone">
            <Still name="contact" w={H.f.w} h={H.f.h} alt="A phone face up on the desk, its lock screen showing a mail notification: Hiring for React Native? Tap to write to me.">
              {H.f.spots.map((s) => (
                <a key={s.id} className="spot" style={place(s.poly).area} href={'mailto:' + EMAIL} aria-label={'Email ' + EMAIL} onMouseEnter={sfx.tick} />
              ))}
            </Still>
          </div>
          <div className="contact-text">
            <p className="eyebrow">Contact</p>
            <a className="mail" href={'mailto:' + EMAIL}>{EMAIL.split('@')[0]}<wbr />@{EMAIL.split('@')[1]}</a>
            <p>Hiring for React Native or React? Write to me. I’m in Amritsar and happy to work remotely.</p>
            <div className="acts">
              <a href={CV} download>CV (PDF)</a>
              <a href={LINKEDIN} target="_blank" rel="noreferrer">LinkedIn ↗</a>
              <a href={GITHUB} target="_blank" rel="noreferrer">GitHub ↗</a>
            </div>
          </div>
        </section>
      </main>
    </>
  );
}
