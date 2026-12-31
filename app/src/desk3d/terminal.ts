// The monitor: a shell that answers. Painted on a canvas that becomes the screen texture.
import { projects, timeline, skills, EMAIL, LINKEDIN, GITHUB, CV } from '../data';

type Out = { t: string; c?: string };
export type TermActions = { open: (id: string) => void; view: (v: 'top' | 'badges' | 'contact' | 'about' | 'desk') => void; lamp: () => void; mail: () => void; poke: (pid: string) => void; sky: (p: 'day' | 'dusk' | 'night' | 'auto') => void };

const C = { txt: '#d6d2c6', dim: '#7c8178', hi: '#ffb067', ok: '#7fd18b', err: '#ff7a6b', link: '#8fb8ff' };
const PROMPT = 'danish@desk ~ % ';

export class Terminal {
  readonly canvas = document.createElement('canvas');
  private lines: Out[] = [];
  private input = '';
  private hist: string[] = [];
  private hi = 0;
  cursor = true;
  private act: TermActions;
  private onDraw: () => void;
  constructor(act: TermActions, onDraw: () => void) {
    this.act = act; this.onDraw = onDraw;
    this.canvas.width = 1792; this.canvas.height = 1000;
    this.print([
      { t: 'Last login: ' + new Date().toString().slice(0, 21) + ' on ttys002', c: C.dim },
      { t: '' },
      { t: 'Hi, I’m Danish. This terminal works: type a command and press Enter.', c: C.txt },
      { t: 'Try  help,  projects,  open snackjam,  contact  or  sudo hire-me', c: C.hi },
      { t: '' },
    ]);
  }

  /** Types a command out key by key, for the idle demo. Calls each() per character so the caller can click. */
  async demo(cmd: string, each: () => void) {
    for (const ch of cmd) { this.input += ch; each(); this.draw(); await sleep(70 + Math.random() * 70); }
    await sleep(250); this.enter();
  }

  key(e: KeyboardEvent): boolean {
    if (e.metaKey || e.ctrlKey || e.altKey) return false;
    if (e.key === 'Enter') this.enter();
    else if (e.key === 'Backspace') this.input = this.input.slice(0, -1);
    else if (e.key === 'ArrowUp') { if (this.hi > 0) this.input = this.hist[--this.hi] ?? ''; }
    else if (e.key === 'ArrowDown') { this.hi = Math.min(this.hist.length, this.hi + 1); this.input = this.hist[this.hi] ?? ''; }
    else if (e.key === 'Tab') this.complete();
    else if (e.key.length === 1 && this.input.length < 60) this.input += e.key;
    else return false;
    this.cursor = true; this.draw();
    return true;
  }

  run(cmd: string) { this.input = cmd; this.enter(); }

  /** The shell notices what you do in the room: a dim line, as if your clicks were commands. */
  note(cmd: string) {
    if (!cmd) return;
    this.lines.push({ t: PROMPT + cmd, c: C.dim }); this.print([]); this.draw();
  }

  private complete() {
    const words = ['help', 'whoami', 'projects', 'open ', 'experience', 'skills', 'contact', 'cv', 'lamp', 'about', 'poke goku', 'poke luffy', 'day', 'dusk', 'night', 'time', 'clear', 'sudo hire-me', ...projects.map((p) => 'open ' + p.id)];
    const m = words.filter((w) => w.startsWith(this.input));
    if (m.length === 1) this.input = m[0];
  }

  private enter() {
    const raw = this.input.trim(); this.input = '';
    this.lines.push({ t: PROMPT + raw, c: C.ok });
    if (raw) { this.hist.push(raw); this.hi = this.hist.length; }
    const [cmd, ...rest] = raw.toLowerCase().split(/\s+/), arg = rest.join(' ');
    const P = (t: string, c = C.txt) => ({ t, c });
    switch (cmd) {
      case '': break;
      case 'help': this.print([P('whoami        who I am'), P('projects      what’s in the top drawer'), P('open <name>   pull one out, e.g. open wysely'),
        P('experience    the badges in the second drawer'), P('skills        what I work with'), P('contact       how to reach me'),
        P('about         the laptop, with the long version'), P('cv            download my CV'), P('lamp          you’ll see'),
        P('poke <name>   goku or luffy. they don’t mind'), P('day / dusk / night   change the window (time puts it back)'), P('clear         tidy up'), P('exit          back to the desk'), P('')]); break;
      case 'day': case 'dusk': case 'night': this.print([P(cmd === 'day' ? 'Opening the blinds.' : cmd === 'dusk' ? 'Golden hour.' : 'Lights of the city.', C.hi), P('')]); this.act.sky(cmd); break;
      case 'time': case 'date': this.print([P(new Date().toString().slice(0, 24)), P('The window follows your clock again.', C.dim), P('')]); this.act.sky('auto'); break;
      case 'about': this.print([P('opening about.md on the laptop…', C.hi), P('')]); this.act.view('about'); break;
      case 'poke': if (arg === 'goku' || arg === 'luffy') { this.print([P(arg === 'goku' ? 'Kakarot felt that.' : 'Shishishi!', C.hi), P('')]); this.act.poke(arg); }
        else this.print([P('poke who? goku or luffy.', C.err), P('')]); break;
      case 'whoami': this.print([P('Danishpreet Singh', C.hi), P('React Native & React developer, Amritsar, Punjab'),
        P('Sole developer on ProfinWealth and Wysely, both live on Google Play.'), P('')]); break;
      case 'ls': case 'projects': this.print([...projects.map((p) => P(`${p.num}  ${p.id.padEnd(16)} ${p.tagline}`)), P('open <name> to see one', C.dim), P('')]); this.act.view('top'); break;
      case 'open': case 'cat': {
        const p = projects.find((x) => x.id === arg || x.num === arg || x.name.toLowerCase() === arg);
        if (p) { this.print([P(`opening ${p.name}…`, C.hi), P('')]); this.act.open(p.id); }
        else this.print([P(`open: no project called “${arg}”. Try projects.`, C.err), P('')]);
        break;
      }
      case 'experience': case 'exp': this.print([...timeline.map((r) => P(`${r.when.padEnd(18)} ${r.title}, ${r.where}`)), P('')]); this.act.view('badges'); break;
      case 'skills': this.print([...skills.map(([k, v]) => P(`${(k + ':').padEnd(14)} ${v.join(', ')}`)), P('')]); break;
      case 'contact': this.print([P(EMAIL, C.link), P(LINKEDIN, C.link), P(GITHUB, C.link), P('')]); this.act.view('contact'); break;
      case 'cv': this.print([P('downloading Danishpreet-Singh-CV.pdf…', C.hi), P('')]); open(CV, '_blank'); break;
      case 'lamp': this.act.lamp(); this.print([P('click.'), P('')]); break;
      case 'clear': this.lines = []; break;
      case 'sudo': this.print(arg.startsWith('hire') ? [P('[sudo] password for recruiter: ********', C.dim), P('Permission granted. Opening messages…', C.ok), P('')] : [P('Nice try.', C.err), P('')]);
        if (arg.startsWith('hire')) this.act.mail(); break;
      case 'chai': case 'coffee': this.print([P('The chai glass is on the right. It is cold. It is always cold.'), P('')]); break;
      case 'exit': this.act.view('desk'); break;
      default: this.print([P(`zsh: command not found: ${cmd}`, C.err), P('Type help to see what works.', C.dim), P('')]);
    }
    this.draw();
  }

  private print(o: Out[]) { this.lines.push(...o); this.lines = this.lines.slice(-200); }

  draw() {
    const g = this.canvas.getContext('2d')!, W = this.canvas.width, H = this.canvas.height;
    g.fillStyle = '#0d0f10'; g.fillRect(0, 0, W, H);
    g.fillStyle = '#1b1e21'; g.fillRect(0, 0, W, 56);
    ['#ff5f57', '#febc2e', '#28c840'].forEach((c, i) => { g.fillStyle = c; g.beginPath(); g.arc(36 + i * 30, 28, 9, 0, 7); g.fill(); });
    g.fillStyle = '#8a8f87'; g.font = '400 22px GeistMono'; g.textAlign = 'center'; g.fillText('danish — zsh — 120×32', W / 2, 36); g.textAlign = 'left';
    const lh = 38, top = 100, rows = Math.floor((H - top - 30) / lh);
    const all = [...this.lines, { t: PROMPT + this.input, c: C.ok, prompt: true } as Out & { prompt?: boolean }];
    const view = all.slice(-rows);
    g.font = '400 27px GeistMono';
    view.forEach((l, i) => {
      const y = top + i * lh;
      if ((l as { prompt?: boolean }).prompt) {
        g.fillStyle = C.ok; g.fillText(PROMPT, 40, y);
        const px = 40 + g.measureText(PROMPT).width;
        g.fillStyle = C.txt; g.fillText(this.input, px, y);
        if (this.cursor) { g.fillStyle = C.hi; g.fillRect(px + g.measureText(this.input).width + 2, y - 26, 15, 32); }
      } else { g.fillStyle = l.c ?? C.txt; g.fillText(l.t, 40, y); }
    });
    this.onDraw();
  }
}

const sleep = (ms: number) => new Promise((r) => setTimeout(r, ms));
