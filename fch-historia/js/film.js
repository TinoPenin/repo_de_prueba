// Facultad de Ciencias Humanas · UNLPam — the whole film as data.
// World units: the slate is x 0…6400, y 0…1700. Front-panel strokes ('FL') are stored in panel-local units and move with
// slideX(t); back-board strokes ('BK') and right-panel strokes ('FR') are in world units; 'WORLD' strokes sit on top.
import { clamp, lerp, eio } from '/core/lib.js';
import { Stroke, catmull } from './chalk.js';
import { writeLatin, latinWidth } from './hand.js';
import { PW } from './stage.js';

// ───────── the voice: one ElevenLabs take (vo/narracion.wav), cut at its pauses into ten clips.
// a, b: where the clip sits in the take (s); at: where it starts in the film. audio.py places the clips the same way.
export const CLIPS = [
  { id: 'c1', a: 1.45, b: 3.25, at: 0.55 },
  { id: 'c2', a: 3.80, b: 6.90, at: 2.80 },
  { id: 'c3', a: 7.40, b: 11.05, at: 6.30 },
  { id: 'c4', a: 11.65, b: 18.95, at: 10.45 },
  { id: 'c5', a: 19.40, b: 27.95, at: 18.70 },
  { id: 'c6', a: 28.55, b: 33.60, at: 27.80 },
  { id: 'c7', a: 34.35, b: 39.85, at: 33.25 },
  { id: 'c8', a: 40.40, b: 47.00, at: 39.25 },
  { id: 'c9', a: 47.45, b: 53.40, at: 46.70 },
  { id: 'c10', a: 53.95, b: 58.80, at: 54.25 },
];
const C = Object.fromEntries(CLIPS.map(c => [c.id, c]));
const at = (id, off = 0) => C[id].at + off;                     // film time of a moment inside a clip
const end = id => C[id].at + C[id].b - C[id].a;

// subtitles: [text, offset inside the clip where the phrase starts]
export const SUB = {
  c1: [['Santa Rosa, 1960.', 0]],
  c2: [['En un aula se forman los profesores de La Pampa.', 0]],
  c3: [['Diez años después, esa aula quiere ser algo más grande.', 0]],
  c4: [['El 2 de octubre de 1970,', 0], ['un decreto la convierte en la Facultad de Ciencias Humanas.', 3.45]],
  c5: [['Se suma a la Universidad de La Pampa, nacida en 1958,', 0], ['que en el 73 pasa a ser nacional.', 5.8]],
  c6: [['En el 72 llega a General Pico,', 0], ['con Filosofía y Pedagogía.', 3.2]],
  c7: [['En el 75, la intervención cierra', 0], ['el Instituto de Estudios Regionales.', 3.0]],
  c8: [['Con la democracia vuelve a crecer:', 0], ['más carreras, institutos, investigación y revistas.', 2.55]],
  c9: [['Hoy enseña en tres sedes:', 0], ['Santa Rosa, General Pico y General Acha.', 2.45]],
  c10: [['Más de cincuenta años formando a quienes enseñan y piensan La Pampa.', 0]],
};
export const needOf = txt => Math.max(1.5, txt.replace(/\s/g, '').length / 15 + 1.5);

export function build(W = 1920, H = 1080) {
  const S = [], TX = [], EV = [], SUBS = [], T = {};
  const add = (arr, layer, phase = 'pre') => { arr.forEach(s => { s.layer = layer; s.phase = phase; S.push(s); }); return arr; };
  const text = (id, txt, layer, strokes, t1 = 1e9, pad = 8) => {
    let x0 = 1e9, y0 = 1e9, x1 = -1e9, y1 = -1e9;
    for (const s of strokes) for (const [x, y] of s.pts) { x0 = Math.min(x0, x); y0 = Math.min(y0, y); x1 = Math.max(x1, x); y1 = Math.max(y1, y); }
    TX.push({ id, text: txt, layer, box: [x0 - pad, y0 - pad, x1 + pad, y1 + pad], t0: strokes[0].t0, t1 });
  };
  const line = (pts, o, t0, dur) => { const s = new Stroke(o.smooth ? catmull(pts, 10) : pts, { kind: 'write', taper: .2, taperLen: .2, land: .6, skip: .14, endSpecks: true, specks: .6, ...o }); s.t0 = t0; s.t1 = t0 + dur; return s; };
  const W_ = (txt, x, by, cap, t, o = {}) => writeLatin(txt, x, by, cap, t, o);                       // left-aligned
  const Wc = (txt, cx, by, cap, t, o = {}) => writeLatin(txt, cx - latinWidth(txt, cap) / 2, by, cap, t, o);   // centred
  const dot = (x, y, r, t, color = 'orange') => line([[x - r, y], [x, y - r], [x + r, y], [x, y + r], [x - r * .9, y + 2]], { w: r * .7, color, smooth: true, taper: 0 }, t, .18);

  // voice clips and subtitles
  for (const c of CLIPS) {
    EV.push({ t: c.at, type: 'vo', id: c.id, a: c.a, b: c.b });
    const parts = SUB[c.id], e = end(c.id);
    parts.forEach(([txt, off], k) => {
      const t0 = c.at + off - .06, t1 = k + 1 < parts.length ? c.at + parts[k + 1][1] - .06 : e + .35;
      SUBS.push({ id: c.id + '-' + k, t0, t1, es: txt });
      EV.push({ t: +t0.toFixed(3), type: 'sub', t1: +t1.toFixed(3), es: txt });
    });
  }

  // ───────── S1 · the front panel: 1960, the Instituto del Profesorado; one wipe; 1970, the Facultad
  const BX = 1300;                                                       // centre of the lesson on the front panel
  const y1960 = Wc('1960', BX, 700, 230, .2, { seed: 3, lspeed: 22 });
  add(y1960, 'FL'); EV.push({ t: .2, type: 'first' });
  const inst = add(Wc('Instituto del Profesorado', BX, 880, 82, at('c2', .9), { seed: 4, lspeed: 70 }), 'FL');
  const sr = add(Wc('Santa Rosa', BX, 1010, 52, inst.end + .1, { seed: 5, lspeed: 90 }), 'FL');
  text('1960', '1960', 'FL', y1960); text('inst', 'Instituto del Profesorado', 'FL', inst); text('sr', 'Santa Rosa', 'FL', sr);

  // the wipe: one pass of the duster over the whole block, while the voice says "algo más grande"
  T.wipe0 = at('c3', 2.2); T.wipe1 = T.wipe0 + .95;
  const WP = [[420, 520], [1300, 540], [2200, 560], [2230, 700], [1300, 760], [400, 790], [420, 950], [1300, 970], [2220, 990]];
  const wipe = { t0: T.wipe0, t1: T.wipe1, w: 330, path: catmull(WP, 12) };
  [y1960, inst, sr].forEach(a => a.forEach(s => s.wiped = true));
  for (const [id, st, txt] of [['1960', y1960, '1960'], ['inst', inst, 'Instituto del Profesorado'], ['sr', sr, 'Santa Rosa']]) TX.find(q => q.id === id).t1 = T.wipe0 + .2;
  EV.push({ t: T.wipe0, type: 'wipe', d: .95 });

  // rewritten in the same place: 1970 as the voice says it, then the Facultad as it is named
  const y1970 = add(Wc('1970', BX, 700, 230, T.wipe1 + .2, { seed: 6, lspeed: 22 }), 'FL', 'post');
  const fac = add(Wc('Facultad de', BX, 860, 80, at('c4', 4.1), { seed: 7, lspeed: 80 }), 'FL', 'post');
  const ch = add(Wc('Ciencias Humanas', BX, 1015, 96, fac.end + .05, { seed: 8, lspeed: 55, color: 'orange' }), 'FL', 'post');
  const dec = add(Wc('Decreto 1.589 · 2 de octubre', BX, 1130, 44, ch.end + .15, { seed: 9, lspeed: 130 }), 'FL', 'post');
  const UW = latinWidth('Ciencias Humanas', 96) / 2 + 10;
  const und = add([line([[BX - UW, 1050], [BX + UW, 1044]], { w: 8, color: 'orange' }, ch.end + .05, .35)], 'FL', 'post');
  text('1970', '1970', 'FL', y1970); text('fac', 'Facultad de', 'FL', fac); text('ch', 'Ciencias Humanas', 'FL', ch); text('dec', 'Decreto 1.589 · 2 de octubre', 'FL', dec);
  EV.push({ t: ch.end, type: 'pluck', n: 0 });

  // ───────── S2 · the front panel slides away: the back board, a time line
  T.slide0 = end('c4') + .25; T.slide1 = T.slide0 + .95;
  EV.push({ t: T.slide0, type: 'slide', d: .95 });
  const TLY = 900;
  let t = T.slide1 - .1;
  add([line([[180, TLY], [1200, TLY - 4], [2200, TLY - 6], [3080, TLY - 9]], { w: 8, color: 'white', smooth: true, taper: .05 }, t, .55)], 'BK');
  const YRS = {};
  const year = (k, x, yr, lab, lab2, t0, o = {}) => {
    const col = o.color || 'white';
    add([line([[x, TLY - 30], [x, TLY + 30]], { w: 8, color: col }, t0, .1)], 'BK');
    const y = add(Wc(yr, x, TLY - 60, 80, t0 + .12, { seed: 20 + k, lspeed: 45, color: col }), 'BK');
    const l = add(Wc(lab, x, TLY + 105, 42, y.end + .05, { seed: 30 + k, lspeed: 110, color: col }), 'BK');
    let l2 = null; if (lab2) l2 = add(Wc(lab2, x, TLY + 170, 42, l.end + .04, { seed: 40 + k, lspeed: 110, color: col }), 'BK');
    text('y' + yr, yr, 'BK', y); text('l' + yr, lab + (lab2 ? ' ' + lab2 : ''), 'BK', l2 ? [...l, ...l2] : l);
    EV.push({ t: y[0].t0, type: 'tick' });
    return YRS[yr] = { y, l, l2, end: (l2 || l).end };
  };
  year(0, 740, '1970', 'Humanas', null, T.slide1 + .4, { color: 'orange' });
  year(1, 280, '1958', 'Universidad', 'de La Pampa', at('c5', 3.0));
  year(2, 1660, '1973', 'Nacional', null, at('c5', 6.3));
  year(3, 1200, '1972', 'General Pico', null, at('c6', .9));
  const fp = add(Wc('Filosofía · Pedagogía', 1200, TLY + 170, 34, at('c6', 3.3), { seed: 50, lspeed: 120 }), 'BK');
  text('fp', 'Filosofía · Pedagogía', 'BK', fp);
  year(4, 2160, '1975', 'Intervención', null, at('c7', 1.0));
  const ier1 = add(Wc('Estudios', 2160, TLY + 170, 36, at('c7', 3.0), { seed: 51, lspeed: 130 }), 'BK');
  const ier2 = add(Wc('Regionales', 2160, TLY + 230, 36, ier1.end + .04, { seed: 52, lspeed: 130 }), 'BK');
  const ier = [...ier1, ...ier2];
  const strike = add([line([[2160 - 120, TLY + 222], [2160 + 120, TLY + 168]], { w: 7, color: 'white' }, at('c7', 4.9), .25)], 'BK');
  text('ier', 'Estudios Regionales', 'BK', ier);
  EV.push({ t: at('c7', 4.9), type: 'strike' });
  year(5, 2700, '1983', 'Democracia', null, at('c8', .35));
  const LIST = [['+ carreras', 2.6], ['+ institutos', 3.65], ['+ investigación', 4.7], ['+ revistas', 5.8]];
  LIST.forEach(([w, off], i) => { const s = add(W_(w, 2530, TLY + 200 + i * 72, 42, at('c8', off), { seed: 60 + i, lspeed: 120 }), 'BK'); text('list' + i, w, 'BK', s); });
  EV.push({ t: end('c8') - .2, type: 'pluck', n: 1 });

  // ───────── S3 · the panel slides back; on the right panel, the three campuses, sewn to the Facultad by one orange line
  T.back0 = end('c8') + .1; T.back1 = T.back0 + .9;
  EV.push({ t: T.back0, type: 'slide', d: .9 });
  const SRp = [4560, 800], GPp = [5150, 380], GAp = [4180, 1180];
  const ts = add(Wc('Tres sedes', 5560, 1010, 96, at('c9', .3), { seed: 70, lspeed: 60 }), 'FR');
  text('ts', 'Tres sedes', 'FR', ts);
  // the line leaves "Ciencias Humanas" on the front panel, runs along the bottom, crosses the seam and lands on Santa Rosa
  T.thread = Math.max(T.back1 + .05, at('c9', .9));
  const TH = [[BX + UW - 20, 1060], [BX + 700, 1160], [2300, 1190], [3100, 1150], [3600, 1080], [4100, 960], [SRp[0] - 60, SRp[1] + 30]];
  const thread = line(TH, { w: 9, color: 'orange', smooth: true, taper: .04, wob: 1.2 }, T.thread, 1.45);
  thread.ease = u => u; thread.layer = 'WORLD'; thread.phase = 'pre'; S.push(thread);
  EV.push({ t: T.thread, type: 'thread', d: 1.45 });
  const sede = (p, name, t0, dx, k) => {
    const d = add([dot(p[0], p[1], 22, t0)], 'FR');
    const s = add(W_(name, p[0] + dx, p[1] + 28, 82, t0 + .2, { seed: 80 + k, lspeed: 70 }), 'FR');
    text('sede' + k, name, 'FR', s); EV.push({ t: t0, type: 'tap', big: 1 }); return s;
  };
  const sSR = sede(SRp, 'Santa Rosa', at('c9', 2.45), 60, 0);
  add([line([[SRp[0] + 20, SRp[1] - 30], [4800, 600], [GPp[0] - 25, GPp[1] + 25]], { w: 8, color: 'orange', smooth: true, taper: .05 }, at('c9', 3.55), .35)], 'FR');
  const sGP = sede(GPp, 'General Pico', at('c9', 3.85), 60, 1);
  add([line([[SRp[0] - 25, SRp[1] + 30], [4400, 1000], [GAp[0] + 20, GAp[1] - 25]], { w: 8, color: 'orange', smooth: true, taper: .05 }, at('c9', 4.75), .35)], 'FR');
  const sGA = sede(GAp, 'General Acha', at('c9', 5.0), 60, 2);

  // ───────── S4 · the whole wall, the logo; "+50 años"; the camera goes to the Facultad's sign
  const y50 = add(Wc('+50 años', 5650, 1560, 150, at('c10', .25), { seed: 90, lspeed: 40 }), 'FR');
  text('50', '+50 años', 'FR', y50);
  EV.push({ t: end('c10') + .2, type: 'bell' });
  T.DUR = +(end('c10') + 3.2).toFixed(2);

  // ───────── the sliding panel: away at S2, back at S3
  const slideX = tt => PW * (eio(clamp((tt - T.slide0) / (T.slide1 - T.slide0))) - eio(clamp((tt - T.back0) / (T.back1 - T.back0))));

  // ───────── camera: keys [t, cx, cy, s] (s for a 1920-wide frame), eased between keys; each shot has its own keys
  const F1 = [BX, 760, .98];                                   // the lesson frame on the front panel, clear of the subtitle plate
  const shots = [
    { t0: 0, keys: [[0, BX, 640, 1.25], [1.6, BX, 680, 1.2], [at('c2', .5), ...F1], [T.slide0, ...F1]] },
    { t0: T.slide0, keys: [[T.slide0, ...F1], [T.slide1, BX + 60, 780, .96], [T.slide1 + .9, 1150, 960, .62], [at('c6', .2), 1150, 960, .62],
      [at('c6', 1.0), 1350, 940, .78], [at('c7', .2), 1350, 940, .78], [at('c7', 1.0), 2250, 950, .78], [at('c8', .1), 2250, 950, .78],
      [at('c8', .9), 2560, 1060, .78], [T.back0, 2560, 1060, .78]] },
    { t0: T.back0, keys: [[T.back0, 2560, 1060, .78], [T.back1 + .2, 3300, 880, .38], [end('c9') + .2, 3350, 870, .38],
      [at('c10', .1), 3150, 420, .27], [at('c10', 2.6), 3150, 400, .27], [T.DUR, 1350, -650, .5]] },
  ];
  shots.forEach((s, i) => s.t1 = i + 1 < shots.length ? shots[i + 1].t0 : 1e9);
  const camAt = tt => {
    let i = 0; while (i + 1 < shots.length && tt >= shots[i + 1].t0) i++;
    const K = shots[i].keys;
    let k = 0; while (k + 1 < K.length - 1 && tt > K[k + 1][0]) k++;
    const a = K[k], b = K[Math.min(K.length - 1, k + 1)], u = b[0] > a[0] ? eio(clamp((tt - a[0]) / (b[0] - a[0]))) : 1;
    return { cx: lerp(a[1], b[1], u), cy: lerp(a[2], b[2], u), s: lerp(a[3], b[3], u), shot: i };
  };
  // chalk events for the sound: every stroke on screen, with its length, colour and pan
  for (const st of S) {
    if (st.t1 <= 0 || st.t0 >= T.DUR) continue;
    const c = camAt((st.t0 + st.t1) / 2), p = st.at(st.len / 2), x = p[0] + (st.layer === 'FL' ? slideX(st.t0) : 0);
    const sx = (x - c.cx) * c.s / W * 2;
    if (Math.abs(sx) > 1.3) continue;
    EV.push({ t: +st.t0.toFixed(3), type: 'chalk', d: +(st.t1 - st.t0).toFixed(3), len: Math.round(st.len * c.s), color: st.color, pan: +clamp(sx * .6, -.7, .7).toFixed(2), big: st.w > 12 ? 1 : 0 });
  }
  EV.sort((a, b) => a.t - b.t);
  return { S, TX, EV, SUBS, T, wipe, slideX, camAt, shots, DUR: T.DUR };
}
