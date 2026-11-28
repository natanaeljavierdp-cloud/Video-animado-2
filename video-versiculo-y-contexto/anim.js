// Motion-graphics timeline: render(t) sets every element for time t (seconds). Deterministic.
const $ = id => document.getElementById(id);
const clamp = (x, a = 0, b = 1) => Math.max(a, Math.min(b, x));
const p = (t, s, d) => clamp((t - s) / d);
const eo = x => 1 - Math.pow(1 - x, 3);
const eio = x => x < .5 ? 4 * x * x * x : 1 - Math.pow(-2 * x + 2, 3) / 2;
const back = x => { const c1 = 1.9, c3 = c1 + 1; return x <= 0 ? 0 : 1 + c3 * Math.pow(x - 1, 3) + c1 * Math.pow(x - 1, 2); };
const lerp = (a, b, k) => a + (b - a) * k;
function rng(seed) { return () => { seed |= 0; seed = seed + 0x6D2B79F5 | 0; let t = Math.imul(seed ^ seed >>> 15, 1 | seed); t = t + Math.imul(t ^ t >>> 7, 61 | t) ^ t; return ((t ^ t >>> 14) >>> 0) / 4294967296; }; }
const NS = 'http://www.w3.org/2000/svg';
function mk(tag, attrs, parent) { const e = document.createElementNS(NS, tag); for (const k in attrs) e.setAttribute(k, attrs[k]); if (parent) parent.appendChild(e); return e; }
const NAVY = [14, 26, 43], GOLD = [154, 116, 50], CREAM = [247, 244, 236];
const mix = (a, b, k) => `rgb(${a.map((v, i) => Math.round(lerp(v, b[i], k))).join(',')})`;
let T = 0;

// ---------- build generated art ----------
function build() {
  const R = rng(7);
  // stars
  const st = $('stars');
  window.STARS = [];
  for (let i = 0; i < 55; i++) {
    const x = R() * 1080, y = 60 + R() * 1150, r = 1.5 + R() * 3.2;
    if (Math.hypot(x - 860, y - 250) < 130) continue;
    const big = R() < .18;
    const e = big ? mk('path', { d: `M${x} ${y - r * 3} L${x + r * .8} ${y - r * .8} L${x + r * 3} ${y} L${x + r * .8} ${y + r * .8} L${x} ${y + r * 3} L${x - r * .8} ${y + r * .8} L${x - r * 3} ${y} L${x - r * .8} ${y - r * .8} Z`, fill: '#F2DDAE' }, st)
      : mk('circle', { cx: x, cy: y, r, fill: '#F7F4EC' }, st);
    STARS.push({ e, w: .8 + R() * 2.2, ph: R() * 6.28, d: R() * 1.2 });
  }
  // floating particles
  const pa = $('particles');
  window.PARTS = [];
  for (let i = 0; i < 24; i++) PARTS.push({ e: mk('circle', { r: 2.5 + R() * 4, fill: '#9A7432' }, pa), x: R() * 1080, y: R() * 1920, sp: 18 + R() * 30, a: 20 + R() * 40, w: .3 + R() * .6, ph: R() * 6 });
  // serpent coiled around the pole
  let d = '';
  for (let i = 0; i <= 60; i++) {
    const k = i / 60, y = 760 - k * 290, amp = 46 * (1 - k * .35);
    const x = 540 + amp * Math.sin(k * Math.PI * 3.2);
    d += (i ? 'L' : 'M') + x.toFixed(1) + ' ' + y.toFixed(1);
  }
  $('serpent').setAttribute('d', d);
  const end = 760 - 290, ex = 540 + 46 * .65 * Math.sin(Math.PI * 3.2);
  window.SHEAD = [ex + 16, end - 6];
  // desert people
  const pg = $('people');
  window.PEOPLE = [];
  [[175, 1], [330, 1], [760, -1], [905, -1]].forEach(([x, dir], i) => {
    const g = mk('g', { transform: `translate(${x} ${1000 + (i % 2) * 18})` }, pg);
    const body = mk('path', { d: 'M-24 -150 Q0 -164 24 -150 L46 0 L-46 0 Z', fill: '#0E1A2B' }, g);
    const head = mk('circle', { r: 21, fill: '#0E1A2B' }, g);
    const spark = mk('path', { d: 'M0 -14 L4 -4 L14 0 L4 4 L0 14 L-4 4 L-14 0 L-4 -4 Z', fill: '#9A7432' }, g);
    PEOPLE.push({ g, body, head, spark, dir, i });
  });
  // wind lines
  const wg = $('wind');
  window.WIND = [];
  [[560, 0], [700, 420], [880, 800], [620, 1100]].forEach(([y, off]) => WIND.push({ e: mk('path', { d: `M0 ${y} q40 -16 80 0 t80 0 t60 -6` }, wg), off }));
  // crowd inside the circle
  const cg = $('crowd');
  const cols = ['#0E1A2B', '#9A7432', '#4F6D8F', '#B07A4F', '#6E8B6A', '#8C5A46', '#C9A15A', '#3E4F66', '#A0675B'];
  const pts = [];
  for (let row = -5; row <= 5; row++) for (let c = -6; c <= 6; c++) {
    const x = c * 58 + (row % 2 ? 29 : 0) + (R() - .5) * 12, y = row * 54 + (R() - .5) * 10;
    if (Math.hypot(x, y + 10) < 262) pts.push([x, y]);
  }
  pts.sort((a, b) => a[1] - b[1]);
  window.CROWD = [];
  pts.forEach(([x, y]) => {
    const s = .72 + R() * .45, col = cols[Math.floor(R() * cols.length)], v = R();
    const g = mk('g', { transform: `translate(${x.toFixed(1)} ${y.toFixed(1)})` }, cg);
    const ig = mk('g', {}, g);
    if (v < .3) mk('ellipse', { cx: 0, cy: -10 * s, rx: 17 * s, ry: 20 * s, fill: col, opacity: .75 }, ig); // long hair
    mk('path', { d: `M${-26 * s} ${30 * s} Q${-26 * s} ${4 * s} 0 ${4 * s} Q${26 * s} ${4 * s} ${26 * s} ${30 * s} Z`, fill: col }, ig);
    mk('circle', { cx: 0, cy: -14 * s, r: 13 * s, fill: col }, ig);
    if (v > .82) mk('circle', { cx: 0, cy: -30 * s, r: 7 * s, fill: col }, ig); // bun
    CROWD.push({ ig, d: Math.hypot(x, y) });
  });
  CROWD.sort((a, b) => a.d - b.d);
}

// ---------- stroke drawing ----------
const D = new Map();
function initDraw() {
  document.querySelectorAll('.draw').forEach(el => {
    const L = el.getTotalLength() + 2;
    const f = el.getAttribute('fill');
    D.set(el, { L, fill: f && f !== 'none' });
    el.style.strokeDasharray = L + ' ' + L;
    el.style.strokeDashoffset = L;
  });
}
function draw(el, pr) {
  const d = D.get(el); if (!d) return;
  el.style.strokeDashoffset = d.L * (1 - pr);
  if (d.fill) el.style.fillOpacity = clamp((pr - .55) / .45);
}
function drawG(root, start, dur, stag) {
  (typeof root === 'string' ? $(root) : root).querySelectorAll('.draw').forEach((el, i) => draw(el, eo(p(T, start + i * stag, dur))));
}
const css = (el, o, tr) => { el = typeof el === 'string' ? $(el) : el; if (o !== null && o !== undefined) el.style.opacity = o; if (tr !== undefined) el.style.transform = tr; };
// pop-in for HTML: returns [opacity, transform]
function popIn(id, s, dur = .5, dy = 0) { const k = p(T, s, dur); css(id, eo(p(T, s, dur * .5)), `translateY(${(1 - eo(k)) * dy}px) scale(${.55 + .45 * back(k)})`); }
function slideIn(id, s, dur = .6, dy = 80) { const k = eo(p(T, s, dur)); css(id, k, `translateY(${(1 - k) * dy}px)`); }
function hl(id, s) { const k = eo(p(T, s, .45)); const el = $(id); el.style.backgroundSize = `${k * 100}% 40%`; el.style.color = mix(NAVY, GOLD, k); el.style.fontWeight = k > .5 ? 600 : 500; }

function scene(id, a, b) {
  const el = $(id);
  if (T < a - .02 || T > b + .02) { el.style.display = 'none'; return false; }
  el.style.display = 'block';
  const ein = eo(p(T, a, .5)), eout = eio(p(T, b - .45, .45));
  el.style.opacity = Math.min(ein, 1 - eout);
  el.style.transform = `translateX(${(1 - ein) * 90 - eout * 90}px)`;
  return true;
}

let lastSub = -1;
function subs(t) {
  const el = $('subIn');
  let idx = -1;
  if (t < 62.85) for (let i = 0; i < SUBS.length; i++) if (t >= SUBS[i].s && t < SUBS[i].e) { idx = i; break; }
  if (idx !== lastSub) {
    el.innerHTML = idx < 0 ? '' : SUBS[idx].w.map(([w, g]) => g ? `<span class="g">${w}</span>` : w).join(' ');
    lastSub = idx;
  }
  if (idx < 0) return;
  const s = SUBS[idx].s, k = p(t, s, .2);
  el.style.opacity = eo(p(t, s, .07));
  el.style.transform = `scale(${.72 + .28 * back(k)})`;
  el.className = (t > 22.45 && t < 37.75) ? 'night' : '';
}

// ---------- main timeline ----------
function render(t) {
  T = t;
  const night = Math.min(eo(p(t, 22.2, .6)), 1 - eio(p(t, 37.4, .6)));
  css('bgNight', night);
  css('stars', night);
  STARS.forEach(s => s.e.style.opacity = clamp((t - 22.5 - s.d) / .6) * (.45 + .55 * (.5 + .5 * Math.sin(t * s.w + s.ph))));
  const endFade = 1 - eio(p(t, 65.75, .4));
  css('particles', (1 - night) * endFade * .22);
  PARTS.forEach(q => { const y = ((q.y - t * q.sp) % 1920 + 1920) % 1920; q.e.setAttribute('cx', (q.x + Math.sin(t * q.w + q.ph) * q.a).toFixed(1)); q.e.setAttribute('cy', y.toFixed(1)); });

  // ===== 1. Hook
  if (scene('s1', -1, 9.95)) {
    const k1 = back(p(t, .05, .6)), mv = eio(p(t, 6.1, .7));
    css('s1title', eo(p(t, .05, .3)), `translateY(${-190 * mv}px) scale(${(.4 + .6 * k1) * (1 - .32 * mv) * (1 + .012 * Math.sin(t * 2))})`);
    draw($('s1line'), eo(p(t, .55, .6))); $('s1line').style.opacity = 1 - eo(p(t, 6.0, .4));
    [['ic1', 3.2], ['ic2', 4.12], ['ic3', 5.0]].forEach(([id, s], i) => {
      const g = $(id), ib = g.querySelector('.ib');
      drawG(g, s, .6, .07);
      const out = eio(p(t, 6.05 + i * .06, .5));
      ib.style.opacity = eo(p(t, s, .25)) * (1 - out);
      ib.style.transform = `translate(0px,${Math.sin(t * 1.8 + i) * 6 + out * 70}px) scale(${.3 + .7 * back(p(t, s, .55))})`;
    });
    popIn('s1q', 7.3, .55, 60);
    const qb = $('qmark').querySelector('.ib'), kq = p(t, 7.75, .6);
    drawG('qmark', 7.75, .7, 0);
    qb.style.opacity = eo(p(t, 7.75, .25));
    qb.style.transform = `rotate(${Math.sin(t * 2.4) * 6}deg) scale(${.2 + .8 * back(kq)})`;
  }

  // ===== 2. The verse
  if (scene('s2', 9.95, 22.35)) {
    drawG('bible', 10.15, .7, .1);
    const rb = eo(p(t, 11.35, .4));
    css('ribbon', rb, `translateY(${(1 - rb) * -30}px)`);
    const rk = p(t, 11.6, .5);
    css('rays', eo(rk) * (.55 + .35 * Math.sin(t * 2.5)), '');
    $('bible').style.transform = `translateY(${Math.sin(t * 1.6) * 5}px)`;
    const kc = eo(p(t, 12.45, .65));
    css('card316', kc, `translateY(${(1 - kc) * 110}px) scale(${.95 + .05 * kc})`);
    hl('h1', 14.3); hl('h2', 16.5); hl('h3', 17.86); hl('h4', 21.08);
  }

  // ===== 3. Night conversation
  if (scene('s3', 22.35, 37.72)) {
    const km = eo(p(t, 22.5, .9));
    css('moon', km);
    drawG('house', 22.75, .75, .16);
    css('interior', eo(p(t, 23.9, .7)));
    const fl = 1 + .08 * Math.sin(t * 13) + .05 * Math.sin(t * 7.3);
    $('flame').style.transform = `translate(33px,-10px) scale(${1 / fl},${fl}) translate(-33px,10px)`;
    $('lampGlow').style.opacity = .75 + .25 * Math.sin(t * 5.1);
    const kf = eo(p(t, 25.5, .6));
    const talkN = Math.sin(t * 2.2), talkJ = Math.sin(t * 2.2 + 2);
    $('fN').style.opacity = kf; $('fJ').style.opacity = kf;
    $('fN').querySelector('.fig').style.transform = `translate(${(1 - kf) * -50}px,0) rotate(${2.5 + talkN * 1.5}deg)`;
    $('fJ').querySelector('.fig').style.transform = `translate(${(1 - kf) * 50}px,0) rotate(${-2.5 + talkJ * 1.5}deg)`;
    const out3 = 1 - eio(p(t, 33.25, .45));
    const kc = eo(p(t, 27.85, .6));
    css('card32', kc * out3, `translateY(${(1 - kc) * 100}px)`);
    hl('h5', 28.1);
    const kl = p(t, 30.15, .5);
    css('nicoLabel', eo(p(t, 30.15, .25)) * out3, `scale(${.5 + .5 * back(kl)})`);
    const kb = p(t, 35.3, .6);
    css('bubble', eo(p(t, 35.3, .3)), `translate(330px,470px) scale(${.2 + .8 * back(kb)}) translate(-330px,-470px) translateY(${Math.sin(t * 2) * 6}px)`);
  }

  // ===== 4. Desert / bronze serpent
  if (scene('s4', 37.7, 47.75)) {
    drawG('dunes', 37.8, .9, .12);
    drawG('sun', 37.95, .8, 0);
    $('sun').style.transform = `translate(870px,300px) scale(${1 + .04 * Math.sin(t * 1.5)})`;
    WIND.forEach((w, i) => { const x = ((t * 70 + w.off) % 1400) - 250; w.e.style.transform = `translateX(${x}px)`; w.e.style.opacity = .3 + .3 * Math.sin(t * 1.3 + i); });
    css('people', eo(p(t, 38.2, .6)));
    draw($('pole'), eio(p(t, 38.85, .65)));
    css('poleTop', eo(p(t, 39.4, .25)));
    draw($('serpent'), eio(p(t, 39.7, .9)));
    const kh = p(t, 40.5, .45);
    css('shead', eo(p(t, 40.5, .2)), `translate(${SHEAD[0]}px,${SHEAD[1] + Math.sin(t * 2) * 3}px) scale(${back(kh)})`);
    popIn('numLabel', 39.0, .5, 30);
    PEOPLE.forEach(q => {
      const look = eio(p(t, 41.3, .5)), rise = back(p(t, 41.95 + q.i * .13, .6));
      const sy = .56 + .44 * rise;
      q.body.style.transform = `scale(1,${sy})`;
      const hx = q.dir * (16 * (1 - look) * (1 - rise)), hy = -150 * sy - 15 + 10 * (1 - look) * (1 - rise);
      q.head.style.transform = `translate(${hx}px,${hy}px)`;
      const sk = p(t, 42.3 + q.i * .13, .5);
      q.spark.style.opacity = eo(sk) * (1 - eio(p(t, 44.5, .5)));
      q.spark.style.transform = `translate(${q.dir * 34}px,${-205 - 20 * eo(sk)}px) scale(${back(sk)}) rotate(${t * 40}deg)`;
    });
    const ks = eio(p(t, 43.0, .7)), sc = 1 - .254 * ks;
    $('desertArt').style.transform = `translate(540px,${412 - 112 * ks}px) scale(${sc}) translate(-540px,-412px)`;
    const kc = eo(p(t, 43.25, .65));
    css('card314', kc, `translateY(${(1 - kc) * 110}px)`);
    hl('h6', 46.75);
  }

  // ===== 5a. Unigénito = único
  if (scene('s5a', 47.75, 51.6)) {
    const ku = p(t, 47.92, .5), km = eio(p(t, 48.85, .5));
    css('uni', eo(p(t, 47.92, .2)) * (1 - km), `scale(${(.5 + .5 * back(ku)) * (1 - .25 * km)},${(.5 + .5 * back(ku)) * (1 - .6 * km)})`);
    $('uni').style.filter = `blur(${km * 12}px)`;
    const kn = p(t, 48.9, .55);
    css('unico', eo(p(t, 48.9, .3)), `scale(${.4 + .6 * back(kn)})`);
    $('unico').style.filter = `blur(${(1 - eo(kn)) * 10}px)`;
    const md = $('medal').querySelector('.ib'), kd = p(t, 49.15, .55);
    md.style.opacity = eo(p(t, 49.15, .25));
    md.style.transform = `translateY(${Math.sin(t * 2) * 5}px) scale(${back(kd)}) rotate(${(1 - eo(kd)) * -40}deg)`;
    slideIn('clase', 50.1, .6, 60);
  }

  // ===== 5b. Todo aquel
  if (scene('s5b', 51.5, 55.02)) {
    popIn('todo', 51.62, .55, 40);
    const kc = p(t, 51.8, .7);
    $('circ').style.transform = `translate(540px,790px) scale(${.15 + .85 * back(kc)})`;
    draw($('ring'), eio(p(t, 51.8, .8)));
    const n = CROWD.length;
    CROWD.forEach((c, i) => { const k = p(t, 52.3 + i * (1.45 / n), .35); c.ig.style.opacity = eo(p(t, 52.3 + i * (1.45 / n), .15)); c.ig.style.transform = `scale(${back(k)}) translateY(${Math.sin(t * 2.5 + i) * 1.5}px)`; });
    slideIn('nadie', 53.95, .6, 60);
  }

  // ===== 6. Later
  if (scene('s6', 55.0, 60.85)) {
    drawG('hg', 55.1, .6, .07);
    const f = eio(p(t, 55.75, 1.8));
    const st = $('sandTop'), sb = $('sandBot');
    st.style.opacity = eo(p(t, 55.5, .3)); sb.style.opacity = eo(p(t, 55.5, .3));
    st.setAttribute('y', -170 + 170 * f * .92); st.setAttribute('height', 170 - 170 * f * .92);
    sb.setAttribute('y', 170 - 170 * f * .9); sb.setAttribute('height', 170 * f * .9 + 1);
    $('stream').style.opacity = (f > .01 && f < .99) ? .9 : 0;
    const kx = eio(p(t, 57.45, .5));
    css('hg', 1 - kx, `translate(540px,${620 - 120 * kx}px) scale(${(1 - .3 * kx) * (1 + .015 * Math.sin(t * 3))}) rotate(${Math.sin(t * 1.7) * 2}deg)`);
    css('tiempo', eo(p(t, 56.6, .5)) * (1 - kx), `translateY(${(1 - eo(p(t, 56.6, .5))) * 50}px)`);
    draw($('ground6'), eo(p(t, 57.6, .7)));
    const kw = eo(p(t, 57.6, 1.1)), walking = 1 - eo(p(t, 58.5, .4));
    $('nico').style.opacity = eo(p(t, 57.6, .3));
    $('nico').style.transform = `translate(${lerp(-150, 520, kw)}px,${790 - Math.abs(Math.sin(t * 8)) * 10 * walking + Math.sin(t * 1.5) * 2}px)`;
    $('nicoIn').style.transform = `rotate(${Math.sin(t * 8) * 2 * walking}deg)`;
    const kc = eo(p(t, 58.2, .65));
    css('card1939', kc, `translateY(${(1 - kc) * 110}px)`);
  }

  // ===== 7. Closing
  if (scene('s7', 60.85, 999)) {
    drawG('logo', 60.95, .9, .22);
    slideIn('lgName', 61.5, .6, 40);
    const kl = eo(p(t, 61.95, .6));
    css('lgSub', kl); $('lgL').style.width = $('lgR').style.width = (100 * kl) + 'px';
    const ku = eio(p(t, 62.85, .6));
    $('logo').style.transformOrigin = '540px 820px';
    $('logo').style.transform = `translateY(${-430 * ku}px) scale(${1 - .35 * ku})`;
    $('ph1').style.top = '780px'; $('ph2').style.top = '1015px';
    slideIn('ph1', 63.0, .55, 70);
    slideIn('ph2', 64.38, .55, 70);
    const km = p(t, 65.14, .45);
    $('media').style.color = mix(NAVY, GOLD, eo(km));
    $('media').style.transform = `scale(${1 + .12 * Math.sin(Math.PI * clamp(km))})`;
    $('s7').style.opacity = endFade;
    $('s7').style.transform = '';
  }
  subs(t);
}

build();
initDraw();
window.READY = document.fonts.ready.then(() => { render(0); return true; });
