// Desk sounds, synthesised with Web Audio: no files to load or license.
// Browsers only allow audio after a click, tap or key press, so nothing plays before that.

let ctx: AudioContext | null = null;
let master: GainNode | null = null;
let noiseBuf: AudioBuffer | null = null;
let muted = localStorage.getItem('desk-muted') === '1';

function ac() {
  if (!ctx) {
    ctx = new AudioContext();
    master = ctx.createGain();
    master.gain.value = muted ? 0 : 0.7;
    master.connect(ctx.destination);
    noiseBuf = ctx.createBuffer(1, ctx.sampleRate * 2, ctx.sampleRate);
    const d = noiseBuf.getChannelData(0);
    for (let i = 0; i < d.length; i++) d[i] = Math.random() * 2 - 1;
  }
  return ctx;
}

/** Call from a user gesture (first pointerdown or keydown). */
export function unlock() {
  const c = ac();
  if (c.state === 'suspended') void c.resume().then(room); else room();
}

export const isMuted = () => muted;
export function setMuted(m: boolean) {
  muted = m;
  localStorage.setItem('desk-muted', m ? '1' : '0');
  if (master && ctx) master.gain.setTargetAtTime(m ? 0 : 0.7, ctx.currentTime, 0.02);
}

const ready = () => !!ctx && ctx.state === 'running' && !muted;

function noise(t: number, dur: number, type: BiquadFilterType, freq: number, q: number, peak: number, attack = 0.005, freqEnd?: number) {
  const c = ctx!;
  const src = c.createBufferSource(); src.buffer = noiseBuf; src.playbackRate.value = 0.8 + Math.random() * 0.4;
  const f = c.createBiquadFilter(); f.type = type; f.frequency.setValueAtTime(freq, t); f.Q.value = q;
  if (freqEnd) f.frequency.exponentialRampToValueAtTime(freqEnd, t + dur);
  const g = c.createGain(); g.gain.setValueAtTime(0, t); g.gain.linearRampToValueAtTime(peak, t + attack); g.gain.exponentialRampToValueAtTime(0.0001, t + dur);
  src.connect(f).connect(g).connect(master!);
  src.start(t, Math.random()); src.stop(t + dur + 0.05);
}

function tone(t: number, freq: number, dur: number, peak: number, type: OscillatorType = 'sine', freqEnd?: number) {
  const c = ctx!;
  const o = c.createOscillator(); o.type = type; o.frequency.setValueAtTime(freq, t);
  if (freqEnd) o.frequency.exponentialRampToValueAtTime(freqEnd, t + dur);
  const g = c.createGain(); g.gain.setValueAtTime(0, t); g.gain.linearRampToValueAtTime(peak, t + 0.003); g.gain.exponentialRampToValueAtTime(0.0001, t + dur);
  o.connect(g).connect(master!); o.start(t); o.stop(t + dur + 0.05);
}

/** Wooden drawer on worn runners: a rumble that rises with speed, ball-bearing grit, then the stop. */
export function drawer(open = true) {
  if (!ready()) return;
  const t = ctx!.currentTime, len = open ? 0.55 : 0.45;
  noise(t, len, 'bandpass', 220, 0.9, 0.5, 0.12, 140);
  noise(t, len, 'bandpass', 2400, 2.5, 0.06, 0.1, 1600);
  for (let i = 0; i < 9; i++) noise(t + 0.05 + i * (len / 10) + Math.random() * 0.02, 0.03, 'highpass', 3000, 1, 0.025);
  // the stop: a dull wood knock plus whatever is inside sliding into the back
  tone(t + len, 95, 0.18, 0.55, 'sine', 60);
  noise(t + len, 0.12, 'lowpass', 900, 0.7, 0.35);
  noise(t + len + 0.03, 0.08, 'bandpass', 1800, 3, 0.08);
}

/** A phone picked up off chipboard: soft scrape, then a light tap of plastic. */
export function pickup() {
  if (!ready()) return;
  const t = ctx!.currentTime;
  noise(t, 0.09, 'bandpass', 1500, 1.2, 0.12, 0.02);
  noise(t + 0.08, 0.04, 'highpass', 2500, 0.8, 0.18);
  tone(t + 0.08, 1900, 0.04, 0.05, 'triangle');
}

/** Metal lanyard clips and a split ring touching. */
export function clink() {
  if (!ready()) return;
  const t = ctx!.currentTime;
  [[3120, 0.09], [4710, 0.06], [6230, 0.04], [7980, 0.03]].forEach(([f, a], i) => tone(t + i * 0.002, f * (0.97 + Math.random() * 0.06), 0.35, a));
  [[3480, 0.06], [5260, 0.04]].forEach(([f, a]) => tone(t + 0.07, f, 0.25, a));
  noise(t + 0.04, 0.12, 'lowpass', 800, 0.5, 0.05);
}

/** Desk lamp switch: a stiff click with a small spring ring. */
export function lampClick() {
  if (!ready()) return;
  const t = ctx!.currentTime;
  noise(t, 0.025, 'highpass', 1800, 0.7, 0.4, 0.001);
  tone(t, 2600, 0.06, 0.08, 'square', 1800);
  noise(t + 0.06, 0.02, 'bandpass', 3000, 2, 0.15, 0.001);
}

/** A phone vibrating face up on a wooden desk: two buzzes, with the desk rattling along. */
export function buzz() {
  if (!ready()) return;
  const t = ctx!.currentTime;
  for (const s of [0, 0.5]) {
    const o = ctx!.createOscillator(); o.type = 'sawtooth'; o.frequency.value = 175;
    const f = ctx!.createBiquadFilter(); f.type = 'lowpass'; f.frequency.value = 520; f.Q.value = 4;
    const g = ctx!.createGain(); g.gain.setValueAtTime(0, t + s); g.gain.linearRampToValueAtTime(0.22, t + s + 0.03);
    g.gain.setValueAtTime(0.22, t + s + 0.32); g.gain.linearRampToValueAtTime(0, t + s + 0.36);
    o.connect(f).connect(g).connect(master!); o.start(t + s); o.stop(t + s + 0.4);
    noise(t + s, 0.36, 'bandpass', 1100, 6, 0.05, 0.03);
  }
}

/** A key on a mechanical keyboard, for small UI hovers. Very quiet. */
export function tick() {
  if (!ready()) return;
  const t = ctx!.currentTime;
  noise(t, 0.018, 'bandpass', 4200, 1.5, 0.06, 0.001);
  tone(t, 380, 0.03, 0.03, 'sine', 220);
}

/** Something landing on the desk. `v` is impact speed in m/s; louder and brighter the harder it hits. */
export function impact(kind: string, v: number) {
  if (!ready() || v < 0.18) return;
  const t = ctx!.currentTime, a = Math.min(1, (v - 0.15) / 2.2);
  const pitch = 0.9 + Math.random() * 0.2;
  if (kind === 'metal') {
    // steel glass: a short ring over a dull knock
    [[1840, 0.5], [2930, 0.3], [4410, 0.18]].forEach(([f, k]) => tone(t, f * pitch, 0.25 + a * 0.5, k * a * 0.35));
    noise(t, 0.05, 'lowpass', 1200, 0.7, a * 0.3);
  } else if (kind === 'paper') {
    noise(t, 0.08, 'lowpass', 700 + a * 900, 0.6, a * 0.35, 0.004);
  } else if (kind === 'phone') {
    // glass and aluminium on laminate: a click with a little body
    noise(t, 0.035, 'bandpass', 3200 * pitch, 1.4, a * 0.45, 0.001);
    tone(t, 210 * pitch, 0.07, a * 0.4, 'sine', 120);
    noise(t + 0.004, 0.06, 'lowpass', 900, 0.8, a * 0.25);
  } else {
    // hollow plastic
    noise(t, 0.04, 'bandpass', 1700 * pitch, 2, a * 0.4, 0.001);
    tone(t, 330 * pitch, 0.06, a * 0.25, 'triangle', 180);
  }
}

/** Drawer sliding while dragged by hand: call with the current speed, it keeps a single rumble going. */
let slide: { src: AudioBufferSourceNode; g: GainNode; f: BiquadFilterNode } | null = null;
export function sliding(speed: number) {
  if (!ready()) return;
  const c = ctx!;
  if (!slide) {
    const src = c.createBufferSource(); src.buffer = noiseBuf; src.loop = true;
    const f = c.createBiquadFilter(); f.type = 'bandpass'; f.Q.value = 0.9; f.frequency.value = 180;
    const g = c.createGain(); g.gain.value = 0;
    src.connect(f).connect(g).connect(master!); src.start();
    slide = { src, g, f };
  }
  const s = Math.min(1, speed / 0.8);
  slide.g.gain.setTargetAtTime(s * 0.55, c.currentTime, 0.03);
  slide.f.frequency.setTargetAtTime(140 + s * 220, c.currentTime, 0.05);
}

/** A mechanical key: a sharp tick on the way down, a softer thock off the plate. Space and Enter are deeper. */
export function key(big = false) {
  if (!ready()) return;
  const t = ctx!.currentTime, p = 0.9 + Math.random() * 0.2;
  noise(t, 0.012, 'bandpass', (big ? 2600 : 4200) * p, 1.8, 0.11, 0.0008);
  tone(t + 0.004, (big ? 150 : 230) * p, 0.035, big ? 0.09 : 0.05, 'triangle', big ? 90 : 140);
}

/** Room tone: the hum of a computer fan and a far-off street, so the room is never dead silent. Starts once, loops forever, under the master mute. */
let roomOn = false;
export function room() {
  if (roomOn || !ctx || ctx.state !== 'running') return;
  roomOn = true;
  const c = ctx, t = c.currentTime;
  const src = c.createBufferSource(); src.buffer = noiseBuf; src.loop = true; src.playbackRate.value = 0.5;
  const lp = c.createBiquadFilter(); lp.type = 'lowpass'; lp.frequency.value = 320; lp.Q.value = 0.4; // brown-ish: the street
  const fan = c.createBiquadFilter(); fan.type = 'bandpass'; fan.frequency.value = 118; fan.Q.value = 6;   // the PC fan's tone
  const g1 = c.createGain(), g2 = c.createGain();
  g1.gain.setValueAtTime(0, t); g1.gain.linearRampToValueAtTime(0.05, t + 4);
  g2.gain.setValueAtTime(0, t); g2.gain.linearRampToValueAtTime(0.035, t + 4);
  // the street breathes: a slow swell now and then, like a car going past
  const lfo = c.createOscillator(), lg = c.createGain(); lfo.frequency.value = 0.045; lg.gain.value = 0.02;
  lfo.connect(lg).connect(g1.gain); lfo.start();
  src.connect(lp).connect(g1).connect(master!);
  src.connect(fan).connect(g2).connect(master!);
  src.start();
}

/** A desk lamp catching: the switch, then the filament stutters (a tick and a mains buzz each time it catches) and settles
 *  into a faint hum. `steps` are [seconds, level] pairs, the same ones that drive the light, so sound and light agree.
 *  Before the visitor has clicked anything the browser may keep audio locked; then the light flickers in silence. */
export function flicker(steps: [number, number][]) {
  const c = ac(), asked = performance.now();
  const go = () => {
    if (!ready() || performance.now() - asked > 300) return; // unlocked too late: a flicker sound now would be out of step
    const t = c.currentTime;
    noise(t, 0.025, 'highpass', 1800, 0.7, 0.4, 0.001); tone(t, 2600, 0.05, 0.06, 'square', 1800); // the switch
    let prev = 0;
    for (const [at, lv] of steps) {
      if (lv > prev + 0.3) { // it catches
        noise(t + at, 0.04, 'bandpass', 3200, 2.5, 0.18 * lv, 0.001);
        tone(t + at, 100, Math.min(0.09, 0.03 + lv * 0.06), 0.05 * lv, 'sawtooth');
      }
      prev = lv;
    }
    const end = steps[steps.length - 1][0];
    tone(t + end, 100, 0.9, 0.022, 'sawtooth'); tone(t + end, 200, 0.6, 0.01, 'sine');
  };
  if (c.state === 'running') go(); else void c.resume().then(go).catch(() => {});
}

/** An office chair turning: a dry squeak of the gas lift, throttled so a drag doesn't machine-gun it. */
let creakAt = 0;
export function creak(v: number) {
  if (!ready()) return;
  const t = ctx!.currentTime; if (t - creakAt < 0.18) return; creakAt = t;
  noise(t, 0.09 + 0.08 * v, 'bandpass', 900 + Math.random() * 500, 9, 0.08 + 0.12 * v, 0.01, 1400);
  tone(t, 180 + Math.random() * 60, 0.07, 0.015 * v, 'triangle', 240);
}
