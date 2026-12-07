// engine.js - timeline helpers, stage items (pop/rise/...), bubble (word-by-word caption), sound-effect events.
// Sab kuch seek(t) se chalta hai (stateless): kisi bhi t par frame wahi banta hai, isliye render frame-accurate hai.
const TL = window.TL || { phrases: [], scenes: [], total: 60 };
const FPS = 30;
const C = (x, a = 0, b = 1) => Math.max(a, Math.min(b, x));
const EO = x => 1 - Math.pow(1 - x, 3);
const EB = x => { const c1 = 1.9, c3 = c1 + 1; return 1 + c3 * Math.pow(x - 1, 3) + c1 * Math.pow(x - 1, 2); };
const P = i => TL.phrases[i].start;
const PE = i => TL.phrases[i].start + TL.phrases[i].dur;
const SCN = id => TL.scenes.find(s => s.id === id);
window.SFX_EVENTS = [];
const sfx = (t, kind) => window.SFX_EVENTS.push([Math.max(0, t), kind]);

// ---------- word timing: caption ke words awaaz ke asli amplitude ke hisaab se (pauses par words nahi bhagte) ----------
function tokens(i) {
  const ph = TL.phrases[i];
  if (ph._tok) return ph._tok;
  const out = [];
  ph.cap.split('**').forEach((seg, k) => seg.split(/\s+/).filter(Boolean).forEach(w => out.push({ w, hl: k % 2 === 1 })));
  const wts = [...ph.env].map(ch => +ch);
  const cum = [0]; wts.forEach(v => cum.push(cum[cum.length - 1] + v));
  const tot = cum[cum.length - 1] || 1;
  const chars = out.reduce((a, o) => a + o.w.length + 1, 0);
  let acc = 0;
  out.forEach(o => {
    const target = (acc / chars) * tot; acc += o.w.length + 1;
    let lo = 0, hi = cum.length - 1;
    while (lo < hi) { const mid = (lo + hi) >> 1; if (cum[mid] < target) lo = mid + 1; else hi = mid; }
    o.t = ph.start + Math.max(0, lo / FPS - 0.04);
  });
  ph._tok = out;
  return out;
}
// W(i, 'keyword' | index): phrase i ke us word ka time
function W(i, key) {
  const tk = tokens(i);
  if (typeof key === 'number') return tk[Math.min(key, tk.length - 1)].t;
  const norm = s => s.toLowerCase().replace(/[^a-z0-9]/g, '');
  const k = norm(key);
  const hit = tk.find(o => norm(o.w).includes(k));
  return hit ? hit.t : P(i);
}

// ---------- stage items ----------
const items = [], dyn = [];
const scenesEl = document.getElementById('scenes');
function scene(id) { const el = document.createElement('div'); el.className = 'sc'; el.id = 'sc_' + id; scenesEl.appendChild(el); return el; }
function add(parent, html, o) {
  const el = document.createElement('div');
  el.className = 'it ' + (o.cls || '');
  if (o.css) el.style.cssText = o.css;
  el.innerHTML = html;
  parent.appendChild(el);
  const kind = o.kind || 'pop';
  const it = { el, a: o.a, b: o.b === undefined ? 9999 : o.b, kind, din: o.din || 0.42, dout: o.dout || 0.22, rot: o.rot || 0, fl: o.fl || 0, ph: o.ph || 0, to: o.to || '' };
  if (o.sfx !== false && (o.sfx || kind === 'pop')) sfx(o.a, o.sfx || 'pop');
  items.push(it);
  return it;
}
function applyItem(it, t) {
  if (t < it.a || t > it.b + it.dout) { it.el.style.visibility = 'hidden'; return; }
  const pin = C((t - it.a) / it.din), pout = C((t - it.b) / it.dout);
  let s = 1, tx = 0, ty = 0, op = 1;
  if (it.kind === 'pop') { s = 0.55 + 0.45 * EB(pin); op = C(pin * 4); }
  else if (it.kind === 'rise') { ty = (1 - EO(pin)) * 80; op = EO(pin); }
  else if (it.kind === 'left') { tx = -(1 - EO(pin)) * 220; op = EO(pin); }
  else if (it.kind === 'right') { tx = (1 - EO(pin)) * 220; op = EO(pin); }
  else if (it.kind === 'drop') { ty = -(1 - EB(pin)) * 160; op = C(pin * 4); }
  else if (it.kind === 'stamp') { s = 2 - EO(pin); op = C(pin * 3); }
  else if (it.kind === 'fade') { op = pin; }
  if (pout > 0) {
    op *= 1 - pout;
    if (it.to === 'left') tx -= EO(pout) * 260; else if (it.to === 'right') tx += EO(pout) * 260; else if (it.to === 'down') ty += EO(pout) * 120; else s *= 1 - 0.14 * pout;
  }
  const fy = it.fl ? Math.sin(t * 2.3 + it.ph) * it.fl : 0;
  it.el.style.visibility = 'visible';
  it.el.style.opacity = op.toFixed(3);
  it.el.style.transform = `translate(${tx.toFixed(1)}px,${(ty + fy).toFixed(1)}px) rotate(${it.rot}deg) scale(${s.toFixed(3)})`;
}

// ---------- bubble (speech / thought) ----------
const bub = document.getElementById('bub');
const BUB_BOTTOM = 1186, BUB_LEFT = 60;
const TAIL_X = { A: 250, B: 800 }, TAIL_LEN = { A: 72, B: 124 };
let bubIdx = -2;
function currentPhrase(t) {
  let idx = -1;
  for (let i = 0; i < TL.phrases.length; i++) if (TL.phrases[i].start - 0.03 <= t) idx = i;
  return idx;
}
function buildBubble(i) {
  const ph = TL.phrases[i], thought = ph.scene === 'hook';
  const tag = bub.querySelector('.tag'), txt = bub.querySelector('.txt');
  tag.style.display = thought ? 'flex' : 'none';
  tag.innerHTML = thought ? `<svg width="40" height="30" viewBox="0 0 40 30" fill="none" stroke="#6B3DF5" stroke-width="3.4" stroke-linejoin="round"><path d="M10 25 Q2 25 2 18 Q2 12 9 12 Q9 4 18 4 Q26 4 28 10 Q38 9 38 18 Q38 25 30 25 Z"/></svg>Rohan soch raha hai...` : '';
  txt.innerHTML = '';
  tokens(i).forEach(o => {
    const w = document.createElement('span'); w.className = 'w' + (o.hl ? ' hl' : ''); w.textContent = o.w; o.el = w;
    txt.appendChild(w); txt.appendChild(document.createTextNode(' '));
  });
  // tail: speech = triangle (speaker ke sir tak), thought = 3 dots
  bub.querySelectorAll('svg.tail,.dots').forEach(n => n.remove());
  const x = TAIL_X[ph.spk] - BUB_LEFT - 42, len = TAIL_LEN[ph.spk];
  if (thought) {
    const d = document.createElement('div'); d.className = 'dots'; d.style.left = (x + 40) + 'px'; d.style.bottom = '-6px';
    d.innerHTML = '<i style="left:0;top:14px;width:36px;height:36px"></i><i style="left:-24px;top:62px;width:26px;height:26px"></i><i style="left:-42px;top:98px;width:17px;height:17px"></i>';
    bub.appendChild(d);
  } else {
    const s = document.createElementNS('http://www.w3.org/2000/svg', 'svg'); s.setAttribute('class', 'tail'); s.setAttribute('viewBox', `0 0 84 ${len}`); s.setAttribute('height', len);
    s.style.left = x + 'px'; s.style.bottom = (-len + 6) + 'px';
    s.innerHTML = `<path d="M8 0 L42 ${len - 4} L76 0" fill="#fff" stroke="#17163A" stroke-width="6" stroke-linejoin="round"/><rect x="11" y="-9" width="62" height="11" fill="#fff"/>`;
    bub.appendChild(s);
  }
  bub.style.display = 'block';
  bub.style.top = (BUB_BOTTOM - bub.offsetHeight) + 'px';
  bub.style.transformOrigin = (TAIL_X[ph.spk] - BUB_LEFT) + 'px 100%';
}
function updateBubble(t) {
  const i = currentPhrase(t), endHide = PE(TL.phrases.length - 1) + 0.9;
  if (i < 0 || t > endHide) { bub.style.display = 'none'; bubIdx = -2; return; }
  if (i !== bubIdx) { buildBubble(i); bubIdx = i; }
  const ph = TL.phrases[i];
  const pin = C((t - (ph.start - 0.03)) / 0.2);
  bub.style.transform = `scale(${(0.9 + 0.1 * EB(pin)).toFixed(3)})`;
  bub.style.opacity = C(pin * 3).toFixed(2);
  tokens(i).forEach(o => {
    const age = t - o.t;
    o.el.style.visibility = age >= 0 ? 'visible' : 'hidden';
    o.el.style.color = (age >= 0 && age < 0.13 && !o.hl) ? '#8E8CB4' : '';
  });
}
