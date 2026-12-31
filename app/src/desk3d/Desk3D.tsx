import { useCallback, useEffect, useRef, useState } from 'react';
import { projects, byId, timeline, EMAIL, LINKEDIN, GITHUB, CV } from '../data';
import DeskHome from '../desk/DeskHome';
import * as sfx from '../desk/sound';
import type { DeskWorld, Draft, Pick, View } from './world';

type Nav = (e: React.MouseEvent<HTMLAnchorElement>, to: string) => void;

const CAPTION: Record<View, { eyebrow: string; title: string; note: string }> = {
  desk: { eyebrow: '', title: '', note: '' },
  about: { eyebrow: 'About', title: '', note: '' },
  monitor: { eyebrow: 'Terminal', title: '', note: '' },
  top: { eyebrow: 'Top drawer · work', title: 'The phones I test on', note: 'Each phone is a project. Click one to read about it, or drag it out.' },
  badges: { eyebrow: 'Second drawer · experience', title: 'Old badges', note: 'Every job left a badge in here. Click one.' },
  contact: { eyebrow: 'Contact', title: 'Write to me', note: '' },
};
const NAV: [View, string][] = [['desk', 'Desk'], ['about', 'About'], ['top', 'Work'], ['badges', 'Experience'], ['contact', 'Contact']];

function canGL() {
  try { const c = document.createElement('canvas'); return !!(c.getContext('webgl2') || c.getContext('webgl')); } catch { return false; }
}

/** The home page: the live desk when the browser can draw it, the still renders otherwise. */
export default function Home({ nav }: { nav: Nav }) {
  const [mode, setMode] = useState<'3d' | 'page'>(() =>
    canGL() && !matchMedia('(prefers-reduced-motion: reduce)').matches && localStorage.getItem('desk-mode') !== 'page' ? '3d' : 'page');
  const choose = (m: '3d' | 'page') => { localStorage.setItem('desk-mode', m); setMode(m); scrollTo(0, 0); };
  if (mode === 'page') return (
    <>
      <DeskHome nav={nav} />
      {canGL() && <button className="mode-btn" onClick={() => choose('3d')}>Open the live desk</button>}
    </>
  );
  return <Desk3D nav={nav} onPage={() => choose('page')} />;
}

function Desk3D({ nav, onPage }: { nav: Nav; onPage: () => void }) {
  const canvas = useRef<HTMLCanvasElement>(null);
  const world = useRef<DeskWorld | null>(null);
  const [progress, setProgress] = useState(0);
  const [ready, setReady] = useState(false);
  const [failed, setFailed] = useState(false);
  const [view, setView] = useState<View>('desk');
  const [focus, setFocus] = useState<Pick | null>(null);
  const tag = useRef<HTMLDivElement>(null);
  const [title, setTitle] = useState(false);
  useEffect(() => {
    if (!title) return;
    const end = () => setTitle(false), t = setTimeout(end, 5200);
    addEventListener('pointerdown', end, { once: true }); addEventListener('wheel', end, { once: true }); addEventListener('keydown', end, { once: true });
    return () => { clearTimeout(t); removeEventListener('pointerdown', end); removeEventListener('wheel', end); removeEventListener('keydown', end); };
  }, [title]);
  const [muted, setMuted] = useState(sfx.isMuted);
  const [hint, setHint] = useState(true);
  // the "this is my desk" line: once, for a few seconds, then out of the way
  const [cueGone, setCueGone] = useState(false);
  useEffect(() => {
    if (!ready || title || cueGone) return;
    const end = () => setCueGone(true), t = setTimeout(end, 7000);
    addEventListener('pointerdown', end); addEventListener('wheel', end); addEventListener('keydown', end);
    return () => { clearTimeout(t); removeEventListener('pointerdown', end); removeEventListener('wheel', end); removeEventListener('keydown', end); };
  }, [ready, title, cueGone]);

  useEffect(() => {
    let alive = true;
    const mobile = matchMedia('(max-width: 760px), (pointer: coarse)').matches;
    import('./world').then(({ createWorld }) => {
      if (!alive || !canvas.current) return;
      world.current = createWorld({
        canvas: canvas.current, mobile,
        // the phone on the desk: in the contact view it puts you in the message box, elsewhere it opens mail
        onPick: (p) => { if (p.kind !== 'mail') return; document.getElementById('c-msg')?.focus(); },
        onFocus: setFocus,
        onHover: (h) => {
          // moved directly, not through state: it follows the pointer and must not re-render the page
          const el = tag.current; if (!el) return;
          if (!h) { el.classList.remove('on'); return; }
          el.textContent = h.label; el.style.transform = `translate(${h.x + 16}px, ${h.y + 18}px)`; el.classList.add('on');
        },
        onView: (v) => { setView(v); setHint(false); },
        onProgress: setProgress,
        onReady: () => {
          setReady(true); setTitle(true);
          const h = location.hash.slice(1) as View;
          if (NAV.some(([v]) => v === h) && h !== 'desk') setTimeout(() => world.current?.setView(h), 600);
        },
        onError: () => setFailed(true),
      });
    }).catch(() => setFailed(true));
    return () => { alive = false; world.current?.dispose(); world.current = null; };
  }, []);

  useEffect(() => { if (failed) onPage(); }, [failed, onPage]);

  const draft = useCallback((d: Draft) => world.current?.draft(d), []);
  const go = (v: View) => (e: React.MouseEvent) => { e.preventDefault(); sfx.unlock(); world.current?.setView(v); };
  const toggle = () => { sfx.unlock(); sfx.setMuted(!muted); setMuted(!muted); };
  const p = focus?.kind === 'project' ? byId(focus.id) : undefined;
  const r = focus?.kind === 'role' ? timeline.find((t) => t.id === focus.id) : undefined;
  const cap = CAPTION[view];

  return (
    <div className={'live' + (focus ? ' focused' : '')}>
      <canvas ref={canvas} className={'live-gl' + (ready ? ' on' : '')} aria-label="A 3D desk you can interact with" />
      {!ready && (
        <div className="live-load" aria-live="polite">
          <img src="/desk/desk-800.webp" alt="" />
          <div className="bar"><i style={{ transform: `scaleX(${Math.max(0.04, progress)})` }} /></div>
          <p>Setting the desk up · {Math.round(progress * 100)}%</p>
        </div>
      )}


      <div className="hover-tag" ref={tag} aria-hidden="true" />
      <h1 className="sr">Danishpreet Singh, React Native and React developer in Amritsar</h1>
      {title && (
        <div className="intro-title" aria-hidden="true">
          <p>Danishpreet Singh</p>
          <span>React Native &amp; React developer · Amritsar</span>
        </div>
      )}
      {view === 'desk' && ready && !title && (
        <div className={'cue' + (cueGone ? ' gone' : '')} key="cue">
          <p>This is my desk. <b>The sticky notes on the wall are the menu</b>. Or just pick things up and open the drawers.</p>
        </div>
      )}
      {view !== 'desk' && !focus && <div className={'cap cap-' + view} key={view}>
        {cap.eyebrow && <p className="eyebrow">{cap.eyebrow}</p>}
        {cap.title && <h2>{cap.title}</h2>}
        {view === 'contact' && <Contact draft={draft} />}
        {cap.note && <p className="note">{cap.note}</p>}
        {view === 'monitor' && <Shell run={(c) => world.current?.run(c)} />}
        {view === 'about' && (
          <div className="acts">
            <a href={CV} download>CV (PDF)</a>
            <a href="#top" onClick={go('top')}>See my work ↓</a>
          </div>
        )}
      </div>}

      {(p || r) && (
        <section className={'focus focus-' + focus!.kind} key={focus!.id} aria-live="polite" aria-label={p?.name ?? r!.title}>
          {p && (
            <>
              <p className="f-num">{p.num}<span>/ 0{projects.length}</span></p>
              <p className="f-kind">{p.kind}</p>
              <h2 className="f-name">{p.name}</h2>
              <p className="f-tag">{p.tagline}</p>
              <dl className="f-facts">{p.facts.slice(0, 3).map((f) => <div key={f.label}><dt>{f.label}</dt><dd>{f.value}</dd></div>)}</dl>
              {(p.credit || p.status) && <p className="f-credit">{[p.credit, p.status].filter(Boolean).join('. ')}</p>}
              <div className="f-acts">
                <a className="primary" href={'/work/' + p.id} onClick={(e) => nav(e, '/work/' + p.id)}>Read the case study</a>
                {p.links.map((l) => <a key={l.href} href={l.href} target="_blank" rel="noreferrer">{l.label} ↗</a>)}
              </div>
            </>
          )}
          {r && (
            <>
              <p className="f-num">{r.when}</p>
              <p className="f-kind">{r.where}</p>
              <h2 className="f-name">{r.title}</h2>
              <p className="f-tag">{r.text}</p>
            </>
          )}
          <div className="f-nav">
            <button onClick={() => world.current?.focusStep(-1)} aria-label="Previous">←</button>
            <button onClick={() => world.current?.focusStep(1)} aria-label="Next">→</button>
            <button className="f-back" onClick={() => world.current?.unfocus()}>Put it back <kbd className="hide-touch">Esc</kbd></button>
          </div>
        </section>
      )}

      {view !== 'desk' && !focus && ready && (
        <button className="back" onClick={() => { sfx.unlock(); world.current?.setView('desk'); }}>
          <span aria-hidden="true">←</span> Back to the desk <kbd className="hide-touch">Esc</kbd>
        </button>
      )}

      <div className="dock">
        <ol className="steps" aria-hidden="true">{NAV.map(([v]) => <li key={v} className={view === v ? 'here' : ''} />)}</ol>
        {hint && ready && <p className="hint">Drag to pick up · scroll to move · Esc to step back</p>}
        <button className="snd" onClick={toggle} aria-pressed={!muted} title={muted ? 'Turn sound on' : 'Turn sound off'}>
          <span aria-hidden="true" className={'eq' + (muted ? '' : ' on')}><i /><i /><i /></span>
          <span className="snd-t">Sound {muted ? 'off' : 'on'}</span>
        </button>
        <button className="mode" onClick={onPage}>Plain page</button>
      </div>

      {/* everything on the desk, as text, for screen readers and search */}
      <div className="sr">
        <h2>Projects</h2>
        <ul>{projects.map((x) => <li key={x.id}><a href={'/work/' + x.id}>{x.name}</a>: {x.tagline}</li>)}</ul>
        <h2>Experience</h2>
        <ul>{timeline.map((x) => <li key={x.id}>{x.when}: {x.title}, {x.where}. {x.text}</li>)}</ul>
        <h2>Contact</h2>
        <p><a href={'mailto:' + EMAIL}>{EMAIL}</a></p>
      </div>
    </div>
  );
}

/** Under the monitor: a command line for touch screens, and the commands worth trying. */
function Shell({ run }: { run: (c: string) => void }) {
  const [v, setV] = useState('');
  return (
    <div className="shell">
      <p className="note hide-touch">Type <b>help</b> and press Enter. Esc to step back.</p>
      <form className="only-touch" onSubmit={(e) => { e.preventDefault(); if (v.trim()) { run(v); setV(''); } }}>
        <span>%</span>
        <input value={v} onChange={(e) => setV(e.target.value)} placeholder="type a command" autoCapitalize="off" autoCorrect="off" spellCheck={false} enterKeyHint="go" aria-label="Terminal command" />
      </form>
      <div className="chips">{['help', 'projects', 'open wysely', 'poke goku', 'sudo hire-me'].map((c) => <button key={c} onClick={() => run(c)}>{c}</button>)}</div>
    </div>
  );
}

/** Amritsar's time, kept current, and whether he is likely at his desk. */
function useAmritsar() {
  const fmt = () => {
    const d = new Date(), t = new Intl.DateTimeFormat('en-GB', { timeZone: 'Asia/Kolkata', hour: '2-digit', minute: '2-digit', hourCycle: 'h23' }).format(d);
    const h = +t.slice(0, 2);
    return { t, awake: h >= 9 && h < 23 };
  };
  const [now, setNow] = useState(fmt);
  useEffect(() => { const i = setInterval(() => setNow(fmt()), 20000); return () => clearInterval(i); }, []);
  return now;
}

/** Contact: write the message here and watch it land on the phone on the desk. It goes out through EmailJS;
 *  without its keys, or if that fails, the same message opens in the visitor's mail app instead. */
const EJS = { service: import.meta.env.VITE_EMAILJS_SERVICE_ID as string | undefined, template: import.meta.env.VITE_EMAILJS_TEMPLATE_ID as string | undefined, key: import.meta.env.VITE_EMAILJS_PUBLIC_KEY as string | undefined };
const hasEJS = !!(EJS.service && EJS.template && EJS.key);
function Contact({ draft }: { draft: (d: Draft) => void }) {
  const [name, setName] = useState(''), [from, setFrom] = useState(''), [msg, setMsg] = useState(''), [copied, setCopied] = useState(false);
  const [state, setState] = useState<'idle' | 'sending' | 'sent' | 'failed'>('idle');
  const now = useAmritsar();
  const sent = state === 'sent';
  useEffect(() => { draft({ name, text: msg, sent }); }, [name, msg, sent, draft]);
  useEffect(() => () => draft(null), [draft]);
  const edit = <T,>(set: (v: T) => void) => (v: T) => { set(v); if (state !== 'sending') setState('idle'); };
  const subject = name.trim() ? 'Hello from ' + name.trim() : 'Hello from your portfolio';
  const href = 'mailto:' + EMAIL + '?subject=' + encodeURIComponent(subject) + '&body=' + encodeURIComponent(msg.trim() + (name.trim() ? '\n\n' + name.trim() : ''));
  const copy = () => { void navigator.clipboard?.writeText(EMAIL).then(() => { setCopied(true); setTimeout(() => setCopied(false), 1800); }); };
  const send = async () => {
    sfx.unlock();
    if (!hasEJS) { setState('sent'); location.href = href; return; }
    setState('sending');
    try {
      const r = await fetch('https://api.emailjs.com/api/v1.0/email/send', {
        method: 'POST', headers: { 'Content-Type': 'application/json' },
        // several names for the same fields, so the template can use whichever it was written with
        body: JSON.stringify({ service_id: EJS.service, template_id: EJS.template, user_id: EJS.key, template_params: {
          from_name: name.trim() || 'Someone', name: name.trim() || 'Someone', from_email: from.trim(), email: from.trim(), reply_to: from.trim(),
          to_name: 'Danishpreet', message: msg.trim(), subject, title: subject } }),
      });
      if (!r.ok) throw new Error(await r.text());
      setState('sent'); sfx.clink(); // the message stays, so the phone keeps showing what was sent
    } catch { setState('failed'); }
  };
  const label = { idle: 'Send', sending: 'Sending…', sent: 'Sent ✓', failed: 'Try again' }[state];
  return (
    <div className="c-box">
      <p className="c-sub">Hiring for React Native or React, or building something? Write it here. It shows up on the phone on my desk, then lands in my inbox.</p>
      <form className="compose" onSubmit={(e) => { e.preventDefault(); if (!msg.trim()) { document.getElementById('c-msg')?.focus(); return; } if (state !== 'sending') void send(); }}>
        <label className="c-to"><span>To</span><b>Danishpreet Singh</b></label>
        <label><span>From</span><input value={name} onChange={(e) => edit(setName)(e.target.value)} placeholder="Your name" autoComplete="name" maxLength={60} /></label>
        {hasEJS && <label><span>Email</span><input type="email" required value={from} onChange={(e) => edit(setFrom)(e.target.value)} placeholder="you@company.com" autoComplete="email" maxLength={120} /></label>}
        <textarea id="c-msg" value={msg} onChange={(e) => edit(setMsg)(e.target.value)} placeholder="What are you working on?" rows={matchMedia("(orientation: portrait)").matches ? 2 : 4} maxLength={1200} aria-label="Message" />
        <div className="c-row">
          <button type="submit" className="primary" disabled={!msg.trim() || state === 'sending' || sent}>{label}</button>
          <span className="c-hint" role="status">
            {state === 'sent' && hasEJS ? 'Got it. I’ll reply to ' + (from.trim() || 'you') + '.'
              : state === 'failed' ? <>Couldn’t send just now. <a href={href}>Open it in your mail app</a> instead.</>
              : hasEJS ? 'Goes straight to my inbox.' : 'Opens your mail app with this filled in.'}
          </span>
        </div>
      </form>
      <div className="c-links">
        <button onClick={copy} className="c-card"><small>{copied ? 'Copied ✓' : 'Email · copy'}</small><b>{EMAIL}</b></button>
        <a className="c-card" href={LINKEDIN} target="_blank" rel="noreferrer"><small>Work history ↗</small><b>LinkedIn</b></a>
        <a className="c-card" href={GITHUB} target="_blank" rel="noreferrer"><small>Code ↗</small><b>GitHub</b></a>
        <a className="c-card" href={CV} download><small>Download</small><b>CV (PDF)</b></a>
      </div>
      <p className="c-clock"><i className={now.awake ? 'on' : ''} /> It’s {now.t} in Amritsar · {now.awake ? 'probably at my desk' : 'I’ll reply in the morning'}. Open to remote work.</p>
    </div>
  );
}
