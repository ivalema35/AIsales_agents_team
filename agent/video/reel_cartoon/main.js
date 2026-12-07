// main.js - seek(t): har frame ke liye sab kuch (dot-grid drift, stage items, characters, bubble). render.py isi ko har frame par chalata hai.
const dotsEl = document.getElementById('dots');
const charsEl = document.getElementById('chars');
const rohan = makeChar('rohan'), guide = makeChar('guide');
rohan.el.wrap.style.cssText = 'position:absolute;left:-56px;bottom:-84px;width:560px;height:640px;transform-origin:50% 100%';
guide.el.wrap.style.cssText = 'position:absolute;left:520px;bottom:-84px;width:560px;height:640px;transform-origin:50% 100%';
charsEl.appendChild(rohan.el.wrap); charsEl.appendChild(guide.el.wrap);

// Har phrase par kiska mood / gesture. A = Rohan, B = guide. gA/gB = [left hand, right hand].
const PLAN = [
  { A: 'worry', B: 'listen', gA: ['open', 'open'], sw: true },        // 0  arre yaar... phir wahi sawal
  { A: 'sad', B: 'listen' },                                          // 1  rate bheja, koi jawab nahi
  { A: 'angry', B: 'worry', gA: ['open', 'open'], sw: true },         // 2  kitne log poochkar chale gaye
  { A: 'wow', B: 'happy', gB: [null, 'point'] },                      // 3  ruko, Rohan! madad
  { A: 'listen', B: 'happy', gB: ['open', null] },                    // 4  hum IV Infotech...
  { A: 'listen', B: 'neutral' },                                      // 5  page par packages
  { A: 'happy', B: 'neutral', gB: [null, 'open'] },                   // 6  before-after, reviews, button
  { A: 'happy', B: 'happy', gA: [null, 'thumb'] },                    // 7  wah! button dabaye to?
  { A: 'listen', B: 'neutral' },                                      // 8  WhatsApp khulta hai
  { A: 'listen', B: 'neutral' },                                      // 9  Google profile
  { A: 'think', B: 'neutral', gB: ['point', null] },                  // 10 hafte me list
  { A: 'doubt', B: 'listen' },                                        // 11 website me time lagega
  { A: 'listen', B: 'happy', gB: [null, 'open'] },                    // 12 website nahi, ek page
  { A: 'happy', B: 'happy', gA: ['thumb', null], gB: [null, 'thumb'] } // 13 chat me 'haan' likhiye
];

function gesture(key, side, t) { // best (sabse zyada dikhta) gesture is haath ke liye
  const idx = side === 'L' ? 0 : 1, c = currentPhrase(t);
  let best = null;
  for (let j = Math.max(0, c - 1); j <= c; j++) {
    const pl = PLAN[j]; if (!pl) continue;
    const g = (key === 'A' ? pl.gA : pl.gB); if (!g || !g[idx]) continue;
    const p = EB(C((t - (P(j) + 0.05)) / 0.36)) * (1 - EO(C((t - (PE(j) + 0.18)) / 0.3)));
    if (p > 0.001 && (!best || p > best.p)) best = { type: g[idx], p, wave: g[idx] === 'open' ? Math.sin((t - P(j)) * 9) * 8 : 0 };
  }
  const endT = PE(TL.phrases.length - 1) + 0.6;
  if (t > endT && side === 'R') { // end card: Rohan thumbs-up, guide hath hilati hai
    const p = EB(C((t - endT) / 0.4));
    return key === 'A' ? { type: 'thumb', p, wave: 0 } : { type: 'open', p, wave: Math.sin((t - endT) * 8) * 9 };
  }
  return best;
}

function stateFor(kind, t) {
  const R = kind === 'rohan', key = R ? 'A' : 'B', seed = R ? 0.3 : 1.7, other = R ? 1 : -1;
  const ci = currentPhrase(t), endT = PE(TL.phrases.length - 1) + 0.6;
  let mood = 'neutral', speaking = false, level = 0, sweat = false, emph = 0;
  if (ci >= 0) {
    const ph = TL.phrases[ci], pl = PLAN[ci] || {};
    mood = pl[key] || 'neutral';
    speaking = ph.spk === key && t < PE(ci) + 0.12;
    if (speaking) { const ch = ph.env[Math.floor((t - ph.start) * FPS)]; level = ch ? +ch : 0; }
    sweat = R && !!pl.sw;
    if (ph.spk === key) emph = speaking ? EO(C((t - (ph.start - 0.03)) / 0.2)) : 1 - C((t - PE(ci) - 0.12) / 0.3);
  }
  if (t > endT) { mood = 'happy'; speaking = false; level = 0; sweat = false; }
  const look = { x: other * (speaking ? 0.25 : 0.7) + Math.sin(t * 0.9 + seed) * 0.18, y: 0.1 + Math.sin(t * 0.6 + seed * 2) * 0.1 };
  const bob = Math.sin(t * 1.9 + seed) * 2.2 + (speaking ? level * 1.4 * Math.sin(t * 17) : 0);
  const tilt = Math.sin(t * 1.3 + seed) * 0.8 + (speaking ? Math.sin(t * 5.2) * 1.1 : 0);
  const m = MOODS[mood] || MOODS.neutral;
  return { t, bob, tilt, breath: Math.sin(t * 1.6 + seed) * 0.5 + 0.5, blink: ((t + seed * 3) % 3.3) < 0.12, look, sweat, level, m, gL: gesture(key, 'L', t), gR: gesture(key, 'R', t), emph };
}

function seek(t) {
  const po = C(1 - (t - 0.1) / 0.18); const pe = document.getElementById('poster'); pe.style.display = po > 0 ? 'block' : 'none'; pe.style.opacity = po.toFixed(3);
  dotsEl.style.transform = `translate(${(t * 5) % 54}px,${(t * 3.5) % 54}px)`;
  items.forEach(it => applyItem(it, t));
  dyn.forEach(f => f(t));
  [rohan, guide].forEach(c => {
    const s = stateFor(c.kind, t);
    c.update(s);
    c.el.wrap.style.transform = `translateY(${(-16 * s.emph).toFixed(1)}px) scale(${(1 + 0.035 * s.emph).toFixed(4)})`;
  });
  updateBubble(t);
}
window.seek = seek;
const imgsReady = Promise.all([...document.images].map(i => (i.complete ? Promise.resolve() : new Promise(r => { i.onload = i.onerror = r; }))));
Promise.all([document.fonts && document.fonts.ready ? document.fonts.ready : Promise.resolve(), imgsReady]).then(() => { seek(0); window.READY = true; });
