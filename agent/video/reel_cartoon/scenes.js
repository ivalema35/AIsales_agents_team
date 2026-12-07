// scenes.js - stage ki scenes (bubble ke upar ka hissa, y = 130..880). Har item ka time phrase / word se aata hai: P(i), PE(i), W(i,'keyword').
// Sab screens 'Example' hain (asli studio nahi); koi price / free / instant / every nahi.
const ICO = {
  chat: s => `<svg width="${s}" height="${s}" viewBox="0 0 48 48"><circle cx="24" cy="24" r="22" fill="#25D366" stroke="#17163A" stroke-width="3.5"/><path d="M24 11a13 13 0 0 0-11 19.600L11 37l6.600-2A13 13 0 1 0 24 11z" fill="#fff"/></svg>`,
  star4: (c, s = 40) => `<svg width="${s}" height="${s}" viewBox="0 0 24 24"><path d="M12 1 L14.800 9.200 L23 12 L14.800 14.800 L12 23 L9.200 14.800 L1 12 L9.200 9.200 Z" fill="${c}" stroke="#17163A" stroke-width="1.6" stroke-linejoin="round"/></svg>`,
  check: (s = 34, c = '#1FB35C') => `<svg width="${s}" height="${s}" viewBox="0 0 40 40"><circle cx="20" cy="20" r="18" fill="${c}" stroke="#17163A" stroke-width="3.5"/><path d="M11 21 L18 28 L30 13" fill="none" stroke="#fff" stroke-width="5" stroke-linecap="round" stroke-linejoin="round"/></svg>`,
  pin: (s = 46) => `<svg width="${s}" height="${s}" viewBox="0 0 40 48"><path d="M20 3 C10 3 4 10 4 18 C4 29 20 45 20 45 C20 45 36 29 36 18 C36 10 30 3 20 3 Z" fill="#FF5C7A" stroke="#17163A" stroke-width="3.5" stroke-linejoin="round"/><circle cx="20" cy="18" r="6.500" fill="#fff" stroke="#17163A" stroke-width="3"/></svg>`,
  clock: (s = 120) => `<svg width="${s}" height="${s}" viewBox="0 0 120 120"><circle cx="60" cy="60" r="52" fill="#FFC53D" stroke="#17163A" stroke-width="7"/><circle cx="60" cy="60" r="38" fill="#fff" stroke="#17163A" stroke-width="5"/><path d="M60 60 V34 M60 60 L78 70" stroke="#17163A" stroke-width="7" stroke-linecap="round" fill="none"/></svg>`,
  cam: (s = 40) => `<svg width="${s}" height="${s}" viewBox="0 0 48 40"><rect x="3" y="9" width="42" height="28" rx="7" fill="#fff" stroke="#17163A" stroke-width="3.5"/><circle cx="24" cy="23" r="8" fill="#59B4FF" stroke="#17163A" stroke-width="3.5"/><rect x="14" y="3" width="12" height="8" rx="3" fill="#fff" stroke="#17163A" stroke-width="3"/></svg>`,
  cal: (s = 40) => `<svg width="${s}" height="${s}" viewBox="0 0 44 44"><rect x="4" y="8" width="36" height="32" rx="7" fill="#fff" stroke="#17163A" stroke-width="3.5"/><rect x="4" y="8" width="36" height="11" rx="5" fill="#FF5C7A" stroke="#17163A" stroke-width="3.5"/><path d="M14 27 L20 33 L31 22" fill="none" stroke="#1FB35C" stroke-width="4.500" stroke-linecap="round" stroke-linejoin="round"/></svg>`,
  send: (s = 40) => `<svg width="${s}" height="${s}" viewBox="0 0 40 40"><path d="M6 20 L34 7 L27 34 L20 24 Z" fill="#fff" stroke="#17163A" stroke-width="3" stroke-linejoin="round"/></svg>`,
  gear: (s = 40) => `<svg width="${s}" height="${s}" viewBox="0 0 48 48"><path d="M24 4 L28 9 L34 7 L35 14 L42 15 L39 21 L44 26 L38 30 L40 37 L33 37 L30 43 L24 40 L18 43 L15 37 L8 37 L10 30 L4 26 L9 21 L6 15 L13 14 L14 7 L20 9 Z" fill="#FFC53D" stroke="#17163A" stroke-width="3" stroke-linejoin="round"/><circle cx="24" cy="24" r="7" fill="#fff" stroke="#17163A" stroke-width="3"/></svg>`,
};
function car(kind, fill, w) {
  const body = { hatch: 'M8 62 L8 46 Q8 38 18 36 L40 31 Q54 12 74 11 L108 11 Q124 12 132 30 L150 38 Q158 41 158 50 L158 62 Z', sedan: 'M6 62 L6 48 Q6 42 16 40 L44 33 Q58 13 78 12 L106 12 Q116 12 124 26 L134 34 L156 40 Q162 43 162 50 L162 62 Z', suv: 'M6 64 L6 42 Q6 34 16 32 L34 28 L48 8 L128 8 Q138 8 142 16 L152 30 Q160 33 160 42 L160 64 Z' }[kind];
  const win = { hatch: 'M46 32 Q58 16 74 16 L104 16 Q116 17 122 30 Z', sedan: 'M50 33 Q62 17 80 17 L104 17 Q112 17 118 28 L124 33 Z', suv: 'M54 28 L62 13 L124 13 L134 28 Z' }[kind];
  const wy = kind === 'suv' ? 64 : 62, wr = kind === 'suv' ? 15 : 13;
  return `<svg width="${w}" viewBox="0 0 168 82" style="display:block"><path d="${body}" fill="${fill}" stroke="#17163A" stroke-width="5" stroke-linejoin="round"/><path d="${win}" fill="#E4F4FF" stroke="#17163A" stroke-width="4" stroke-linejoin="round"/><circle cx="42" cy="${wy}" r="${wr}" fill="#17163A"/><circle cx="42" cy="${wy}" r="5.500" fill="#DDD"/><circle cx="126" cy="${wy}" r="${wr}" fill="#17163A"/><circle cx="126" cy="${wy}" r="5.500" fill="#DDD"/></svg>`;
}
const SPARK_COL = ['#FFC53D', '#6B3DF5', '#FF5C7A', '#FF8A3D', '#59B4FF', '#1FB35C'];
function sparkles(sc, list, a, b) { // list = [[x, y, size, colourIndex]]
  list.forEach((s, k) => add(sc, ICO.star4(SPARK_COL[s[3] % SPARK_COL.length], s[2]), { a: a + k * 0.07, b, css: `left:${s[0]}px;top:${s[1]}px`, rot: (k * 37) % 50 - 20, fl: 6, ph: k, sfx: k === 0 ? 'pop' : false }));
}
const EXAMPLE = '<div class="ex">Example</div>';

// ======================= HOOK: Rohan ki pareshaani (phrases 0,1,2) =======================
(function () {
  const sc = scene('hook'), a0 = P(0), a2 = P(2);
  add(sc, `<div class="pill pink">${ICO.chat(54)}WhatsApp enquiry</div>`, { a: a0 + 0.05, b: a2 - 0.05, rot: -3, css: 'left:90px;top:170px' });
  add(sc, `<div style="position:relative;width:130px;height:130px"><svg width="130" height="130" viewBox="0 0 120 120"><circle cx="60" cy="60" r="52" fill="#FFC53D" stroke="#17163A" stroke-width="7"/><path d="M60 28 C46 28 38 38 38 52 V68 L30 80 H90 L82 68 V52 C82 38 74 28 60 28 Z" fill="#fff" stroke="#17163A" stroke-width="5" stroke-linejoin="round"/><circle cx="60" cy="90" r="8" fill="#17163A"/></svg><div style="position:absolute;right:-6px;top:-6px;width:48px;height:48px;border-radius:50%;background:#FF3B5C;border:5px solid #17163A;color:#fff;font:800 28px/38px Poppins;text-align:center">1</div></div>`, { a: a0 + 0.2, b: a2 - 0.05, css: 'left:800px;top:176px', rot: 8, fl: 6, sfx: 'ding', to: 'right' });
  add(sc, `<div class="card msg"><div class="av" style="background:#6B3DF5">A</div>Ceramic coating ka rate?</div>`, { a: W(0, 'Coating') - 0.1, b: a2 - 0.05, rot: -2, css: 'left:70px;top:300px', sfx: 'ding', to: 'left' });
  add(sc, `<div class="card msg"><div class="av" style="background:#FF5C7A">B</div>PPF kitne ka?</div>`, { a: W(0, 'PPF') - 0.1, b: a2 - 0.05, rot: 2, css: 'left:250px;top:440px', sfx: 'ding', to: 'left' });
  add(sc, `<div class="card msg" style="background:#C9F5D9">Rate bheja<span class="tick">&#10003;&#10003;</span></div>`, { a: W(1, 'rate'), b: a2 - 0.05, rot: 2, css: 'right:70px;top:590px', to: 'right' });
  add(sc, `<div class="card msg" style="background:#C9F5D9">Photos bheje<span class="tick">&#10003;&#10003;</span></div>`, { a: W(1, 'photos'), b: a2 - 0.05, rot: -1.5, css: 'right:110px;top:714px', to: 'right' });
  const dots = add(sc, `<div class="card msg" style="background:#EDEBFA;padding:26px 36px"><span class="td" style="font:800 56px/0.6 Poppins;letter-spacing:6px">...</span></div>`, { a: W(1, 'koi'), b: a2 - 0.05, css: 'left:70px;top:838px', to: 'left' });
  add(sc, `<div class="chip red" style="font-size:34px">koi jawab nahi</div>`, { a: W(1, 'nahi'), b: a2 - 0.05, rot: -4, css: 'left:360px;top:850px', to: 'left' });
  // A3: board of 5 enquiries, 4 gayab
  const bd = add(sc, `<div class="card" style="width:900px;padding:34px 40px 40px"><div style="display:flex;justify-content:space-between;align-items:center"><div class="lab">Enquiries this week</div>${EXAMPLE}</div>
      <div id="avrow" style="display:flex;gap:28px;margin-top:30px">${['#6B3DF5', '#FF5C7A', '#FF8A3D', '#59B4FF', '#1FB35C'].map((c, k) => `<div style="position:relative;width:130px;height:130px"><div class="av" style="width:130px;height:130px;font-size:56px;background:${c}">${'ABCDE'[k]}</div><div class="gy" style="position:absolute;left:0;top:0;width:130px;height:130px;border-radius:50%;background:#B9B6D3;border:4px solid #17163A;opacity:0;display:flex;align-items:center;justify-content:center;font:800 64px Poppins;color:#fff">?</div></div>`).join('')}</div></div>`,
    { a: a2 + 0.05, b: PE(2) + 0.3, css: 'left:90px;top:300px', rot: -1, sfx: 'whoosh', kind: 'rise' });
  add(sc, `<div class="card" style="padding:18px 38px;display:flex;align-items:center;gap:22px;background:#FFF3B8"><div class="lab" style="color:var(--ink)">Booked</div><div class="big" style="font-size:84px">?</div></div>`, { a: W(2, 'kitne') + 0.05, b: PE(2) + 0.3, rot: 4, css: 'left:560px;top:600px' });
  dyn.push(t => {
    const g = scenesEl.querySelectorAll('#avrow .gy'), t0 = W(2, 'chale');
    g.forEach((n, k) => { n.style.opacity = k === 0 ? 0 : C((t - (t0 + (k - 1) * 0.14)) / 0.22).toFixed(2); });
    const d = scenesEl.querySelector('.td'); if (d) d.style.opacity = (0.45 + 0.55 * Math.abs(Math.sin(t * 5))).toFixed(2);
  });
  sparkles(sc, [[900, 190, 44, 0], [820, 250, 28, 2]], W(1, 'koi'), a2 - 0.05);
})();

// ======================= TURN: guide aati hai, logo (phrases 3,4) =======================
(function () {
  const sc = scene('turn'), a3 = P(3), a4 = P(4), end = PE(4) + 0.1;
  sparkles(sc, [[120, 200, 56, 0], [300, 420, 34, 2], [880, 190, 62, 1], [960, 420, 36, 3], [210, 640, 44, 4], [780, 640, 40, 5], [560, 150, 40, 2], [60, 420, 30, 1]], a3 + 0.05, end);
  add(sc, `<div class="pill green" style="font-size:60px;padding:22px 50px">+ madad</div>`, { a: W(3, 'madad') - 0.1, b: end, rot: 4, css: 'left:560px;top:176px', sfx: 'chime' });
  const glow = add(sc, `<div style="width:1100px;height:700px;background:radial-gradient(closest-side,rgba(107,61,245,.40),rgba(89,180,255,.22) 58%,rgba(255,255,255,0))"></div>`, { a: a4, b: end, kind: 'fade', din: 0.5, css: 'left:-10px;top:150px', sfx: false });
  add(sc, `<div class="card" style="width:800px;height:240px;display:flex;align-items:center;justify-content:center;background:#fff"><img src="../brand/iv-infotech-logo.png" style="width:660px;height:auto"></div>`, { a: a4 + 0.05, b: end, css: 'left:140px;top:330px', rot: -2, sfx: 'whoosh', fl: 5 });
  add(sc, `<div class="pill white" style="font-size:44px">${ICO.cam(46)}kaam dikhaye</div>`, { a: W(4, 'kaam') - 0.05, b: end, rot: -3, css: 'left:110px;top:620px' });
  add(sc, `<div class="pill purple" style="font-size:44px">${ICO.cal(46)}booking aasan</div>`, { a: W(4, 'booking') - 0.05, b: end, rot: 3, css: 'left:520px;top:700px' });
})();

// ======================= PAGE: phone mock (phrases 5,6) =======================
const PH = { x: 56, y: 100, w: 406, h: 735 };
(function () {
  const sc = scene('page'), a5 = P(5), end = PE(8) + 0.0; // phone path scene tak rehta hai
  const phoneEnd = P(9) - 0.08;
  const screen = `
    <div style="position:absolute;left:0;top:0;width:100%;height:70px;display:flex;align-items:center;justify-content:space-between;padding:0 22px;border-bottom:3px solid #EEEAFB"><b style="font:800 27px Poppins">Example Studio</b><span style="font:700 18px Poppins;background:#EEEAFB;border-radius:10px;padding:5px 10px">GU | EN</span></div>
    <div style="position:absolute;left:16px;top:82px;width:366px;height:112px;border-radius:22px;background:linear-gradient(120deg,#2B3BFF,#8C3DFF);border:4px solid #17163A;overflow:hidden"><div style="position:absolute;left:18px;top:18px;color:#fff;font:800 25px/1.15 Poppins">Coating<br>PPF &middot; Detailing</div><div style="position:absolute;right:6px;bottom:6px">${car('suv', '#fff', 150)}</div></div>
    <div style="position:absolute;left:18px;top:204px;font:800 22px Poppins">Packages by car size</div>
    <div style="position:absolute;left:14px;top:240px;width:372px;display:flex;gap:10px">${[['hatch', '#FFC53D', 'Hatchback'], ['sedan', '#FF8A3D', 'Sedan'], ['suv', '#59B4FF', 'SUV']].map(c => `<div style="flex:1;border:4px solid #17163A;border-radius:18px;padding:10px 6px 8px;text-align:center;background:#fff">${car(c[0], c[1], 92)}<div style="font:700 17px Poppins;margin-top:8px">${c[2]}</div></div>`).join('')}</div>
    <div style="position:absolute;left:18px;top:384px;font:800 22px Poppins">Before &amp; after</div>
    <div id="baBox" style="position:absolute;left:16px;top:418px;width:366px;height:132px;border-radius:18px;border:4px solid #17163A;overflow:hidden;background:#D8DAE8"><div style="position:absolute;left:0;top:0;width:100%;height:100%;display:flex;align-items:center;justify-content:center;background:linear-gradient(#F3F1FF,#E1DFF2)">${car('sedan', '#E8F1FF', 170)}</div>
      <div id="baDull" style="position:absolute;left:0;top:0;width:50%;height:100%;overflow:hidden;background:#B8BAC9"><div style="position:absolute;left:0;top:0;width:366px;height:100%;display:flex;align-items:center;justify-content:center">${car('sedan', '#8D90A6', 170)}</div></div>
      <div id="baBar" style="position:absolute;left:49%;top:0;width:6px;height:100%;background:#17163A"><div style="position:absolute;left:-17px;top:46px;width:40px;height:40px;border-radius:50%;background:#FFC53D;border:4px solid #17163A"></div></div>
      <div style="position:absolute;left:8px;top:8px;font:800 14px Poppins;background:#17163A;color:#fff;padding:3px 8px;border-radius:8px">BEFORE</div><div style="position:absolute;right:8px;top:8px;font:800 14px Poppins;background:#1FB35C;color:#fff;padding:3px 8px;border-radius:8px">AFTER</div></div>
    <div style="position:absolute;left:18px;top:564px;width:362px;height:66px;border:4px solid #17163A;border-radius:16px;display:flex;align-items:center;gap:12px;padding:0 14px"><span style="font:800 26px Poppins;color:#FFB800;letter-spacing:2px">&#9733;&#9733;&#9733;&#9733;&#9733;</span><span style="font:700 18px Poppins;color:#5A5880">Google reviews</span></div>
    <div id="bookBtn" style="position:absolute;left:14px;top:644px;width:370px;height:84px;border-radius:24px;background:#25D366;border:4px solid #17163A;box-shadow:0 5px 0 #17163A;display:flex;align-items:center;justify-content:center;gap:14px;color:#fff;font:800 26px Poppins">${ICO.chat(44)}Book on WhatsApp</div>
    <div id="ring" style="position:absolute;left:6px;top:200px;width:386px;height:180px;border:7px solid #FF8A3D;border-radius:26px;opacity:0"></div>`;
  add(sc, `<div class="phone" style="width:${PH.w}px;height:${PH.h}px"><div class="scr"><div style="position:absolute;left:0;top:0;width:398px;height:748px;transform:scale(.94);transform-origin:0 0">${screen}</div></div></div>`, { a: a5, b: phoneEnd, css: `left:${PH.x}px;top:${PH.y}px`, rot: -1.5, sfx: 'whoosh', to: 'left', kind: 'rise', din: 0.5 });
  add(sc, EXAMPLE, { a: a5 + 0.4, b: phoneEnd, css: 'left:560px;top:140px', rot: 3, sfx: false });
  // callouts
  const call = (n, t1, t2, y, a) => add(sc, `<div style="display:flex;align-items:center;gap:18px"><div class="num">${n}</div><div class="card" style="padding:16px 28px;font:800 40px/1.12 Poppins">${t1}<div style="font:600 28px Poppins;color:#5A5880">${t2}</div></div></div>`, { a, b: P(7) - 0.05, css: `left:530px;top:${y}px`, to: 'right', sfx: 'pop', rot: n % 2 ? -1.5 : 1.5 });
  call(1, 'Packages', 'by car size', 250, W(5, 'packages') - 0.1);
  call(2, 'Before-After', 'kaam ka proof', 410, W(6, 'before') - 0.1);
  call(3, 'Google reviews', 'dikhte hain', 570, W(6, 'reviews') - 0.1);
  call(4, 'Book button', 'WhatsApp par', 730, W(6, 'button') - 0.1);
  // ring + before/after slider
  const tgt = [[a5 + 0.35, 196, 184], [W(6, 'before') - 0.1, 376, 182], [W(6, 'reviews') - 0.1, 556, 84], [W(6, 'button') - 0.1, 636, 100]];
  dyn.push(t => {
    const r = scenesEl.querySelector('#ring'); if (!r) return;
    if (t < tgt[0][0] || t > phoneEnd) { r.style.opacity = 0; return; }
    let k = 0; for (let i = 0; i < tgt.length; i++) if (t >= tgt[i][0]) k = i;
    const p = k > 0 ? EO(C((t - tgt[k][0]) / 0.3)) : 1, from = k > 0 ? tgt[k - 1] : tgt[k];
    r.style.top = (from[1] + (tgt[k][1] - from[1]) * p) + 'px'; r.style.height = (from[2] + (tgt[k][2] - from[2]) * p) + 'px';
    r.style.opacity = (t > P(8) + 0.2 ? 0 : 1);
    const x = 0.5 + 0.28 * Math.sin((t - a5) * 1.4); // before-after slider chalta hai
    const bar = scenesEl.querySelector('#baBar'), dull = scenesEl.querySelector('#baDull');
    if (bar) { bar.style.left = (x * 100) + '%'; dull.style.width = (x * 100) + '%'; }
  });
})();

// ======================= PATH: button dabaya, WhatsApp khula (phrases 7,8) =======================
(function () {
  const sc = scene('path'), a7 = P(7), a8 = P(8), end = P(9) - 0.08;
  const bx = PH.x + 16 + 187, by = PH.y + 16 + 645;
  const rip = (t0) => add(sc, `<div style="width:120px;height:120px;border-radius:50%;border:8px solid #FF8A3D;background:rgba(255,138,61,.18)"></div>`, { a: t0, b: t0 + 0.55, css: `left:${bx - 60}px;top:${by - 60}px`, kind: 'stamp', din: 0.4, dout: 0.2, sfx: 'pop' });
  rip(W(7, 'button')); rip(W(7, 'button') + 0.7);
  add(sc, `<div style="width:60px;height:60px;border-radius:50%;background:#fff;border:6px solid #17163A;box-shadow:5px 5px 0 #17163A"></div>`, { a: W(7, 'button') - 0.15, b: a8 + 0.2, css: `left:${bx - 24}px;top:${by - 20}px`, sfx: false });
  // arrow: phone ke button se WhatsApp chat ki taraf
  add(sc, `<svg width="300" height="300" viewBox="0 0 300 300"><path d="M16 286 C70 300 210 270 244 60" fill="none" stroke="#17163A" stroke-width="10" stroke-linecap="round" stroke-dasharray="16 18"/><path d="M214 84 L246 44 L276 90" fill="none" stroke="#17163A" stroke-width="10" stroke-linecap="round" stroke-linejoin="round"/></svg>`, { a: a8 + 0.05, b: end, css: 'left:300px;top:560px', kind: 'fade', sfx: false });
  const msgTxt = 'Hi! SUV ke liye ceramic coating book karna hai';
  add(sc, `<div class="card" style="width:512px;overflow:hidden;padding:0"><div style="background:#1FB35C;border-bottom:5px solid #17163A;padding:18px 24px;display:flex;align-items:center;gap:16px"><div class="av" style="background:#fff;color:#17163A;width:62px;height:62px">E</div><div><div style="font:800 32px Poppins;color:#fff">Example Studio</div><div style="font:600 22px Poppins;color:#DFFBEA">WhatsApp</div></div></div>
      <div style="padding:26px 22px 30px;background:#F3F0FF;min-height:330px;position:relative"><div style="margin-left:auto;width:400px;background:#CFF7DD;border:4px solid #17163A;border-radius:24px 24px 6px 24px;padding:18px 22px;font:700 33px/1.25 Poppins" id="prefill"></div>
      <div style="position:absolute;left:22px;bottom:30px;display:flex;gap:12px"><span class="chip grn" id="chip1" style="opacity:0">car: SUV</span><span class="chip amber" id="chip2" style="opacity:0">package: coating</span></div></div></div>`,
    { a: a8 + 0.1, b: end, css: 'left:512px;top:250px', rot: 1.5, sfx: 'whoosh', to: 'right', kind: 'right' });
  dyn.push(t => {
    const pf = scenesEl.querySelector('#prefill'); if (!pf) return;
    const t0 = W(8, 'message'), t1 = W(8, 'package') + 0.2, k = Math.round(msgTxt.length * C((t - t0) / Math.max(0.5, t1 - t0)));
    let s = msgTxt.slice(0, k).replace('SUV', '<mark style="background:#FFE08A;border-radius:8px;padding:0 6px">SUV</mark>').replace('ceramic coating', '<mark style="background:#FFE08A;border-radius:8px;padding:0 6px">ceramic coating</mark>');
    if (k < 10) s = msgTxt.slice(0, k);
    pf.innerHTML = s + (k < msgTxt.length ? '<span style="opacity:.5">|</span>' : '');
    const c1 = scenesEl.querySelector('#chip1'), c2 = scenesEl.querySelector('#chip2');
    c1.style.opacity = C((t - W(8, 'car')) / 0.2).toFixed(2); c2.style.opacity = C((t - W(8, 'package')) / 0.2).toFixed(2);
  });
})();

// ======================= GOOGLE: profile card (phrase 9) =======================
(function () {
  const sc = scene('google'), a9 = P(9), end = P(10) - 0.06;
  const tile = (c1, c2, k) => `<div style="width:196px;height:186px;border-radius:22px;border:5px solid #17163A;background:linear-gradient(135deg,${c1},${c2});position:relative;overflow:hidden"><div style="position:absolute;left:${28 + k * 18}px;bottom:0">${car(['suv', 'sedan', 'hatch', 'suv'][k], '#fff', 140)}</div><div style="position:absolute;right:14px;top:10px">${ICO.star4('#FFC53D', 40)}</div></div>`;
  add(sc, `<div class="card" style="width:900px;padding:32px 38px 38px"><div style="display:flex;align-items:center;gap:20px">${ICO.pin(60)}<div><div style="font:800 50px/1 Poppins">Example Studio</div><div style="font:600 29px Poppins;color:#5A5880;margin-top:6px">Car detailing studio &middot; <span style="color:#FFB800;letter-spacing:2px">&#9733;&#9733;&#9733;&#9733;&#9733;</span></div></div><div style="margin-left:auto">${EXAMPLE}</div></div>
    <div style="display:flex;gap:30px;margin-top:30px"><div style="display:grid;grid-template-columns:196px 196px;gap:16px;flex:none">${tile('#8C3DFF', '#2B3BFF', 0)}${tile('#FF8A3D', '#FFC53D', 1)}${tile('#1FB35C', '#59B4FF', 2)}${tile('#FF5C7A', '#FF8A3D', 3)}</div>
    <div style="display:flex;flex-direction:column;gap:18px;flex:1;justify-content:center">
      ${[['Photos', 'ph', 'saaf-suthra'], ['Posts', 'po', 'taiyaar'], ['Review replies', 'rv', 'draft, aapke OK ke baad']].map(r => `<div class="chk" data-k="${r[1]}" style="display:flex;align-items:center;gap:16px;opacity:0"><span class="cb"></span><div style="font:800 38px/1 Poppins">${r[0]}<div style="font:600 24px Poppins;color:#5A5880;margin-top:4px">${r[2]}</div></div></div>`).join('')}</div></div></div>`,
    { a: a9 - 0.05, b: end, css: 'left:90px;top:180px', rot: -1, sfx: 'whoosh', kind: 'right', to: 'left' });
  const times = [W(9, 'photos'), W(9, 'posts'), W(9, 'jawab')];
  dyn.push(t => {
    scenesEl.querySelectorAll('.chk').forEach((n, k) => { const p = C((t - times[k]) / 0.3); n.style.opacity = p.toFixed(2); n.style.transform = `translateX(${(1 - EO(p)) * 40}px)`; n.querySelector('.cb').innerHTML = p > 0.5 ? ICO.check(46) : ICO.check(46, '#CFCDE6'); });
  });
  times.forEach(tm => sfx(tm, 'chime'));
})();

// ======================= LIST: hafte ki 'abhi book nahi hui' list (phrase 10) =======================
(function () {
  const sc = scene('list'), a10 = P(10), end = P(11) - 0.06;
  const row = (c, l, t1, t2, k) => `<div style="display:flex;align-items:center;gap:20px;padding:18px 0;border-top:${k ? 4 : 0}px dashed #CFCDE6"><div class="av" style="background:${c};width:84px;height:84px;font-size:38px">${l}</div><div style="flex:1"><div style="font:800 36px/1.1 Poppins">${t1}</div><div style="font:600 25px Poppins;color:#5A5880">${t2}</div></div><span class="chip amber" style="font-size:28px">Not booked yet</span></div>`;
  add(sc, `<div class="card" style="width:900px;padding:32px 40px 34px"><div style="display:flex;justify-content:space-between;align-items:center;margin-bottom:6px"><div style="display:flex;align-items:center;gap:16px">${ICO.cal(54)}<div class="lab" style="font-size:32px">This week</div></div>${EXAMPLE}</div>
    ${row('#6B3DF5', 'A', 'SUV &middot; ceramic coating', 'asked on Monday', 0)}${row('#FF5C7A', 'B', 'Sedan &middot; PPF', 'asked on Tuesday', 1)}${row('#FF8A3D', 'C', 'Hatchback &middot; polish', 'asked on Thursday', 2)}</div>`,
    { a: a10 - 0.05, b: end, css: 'left:90px;top:190px', rot: 1, sfx: 'whoosh', kind: 'right', to: 'left' });
  add(sc, `<div class="pill green" style="font-size:40px">${ICO.send(46)}WhatsApp text ready</div>`, { a: W(10, 'abhi'), b: end, css: 'left:250px;top:700px', rot: -2, sfx: 'chime' });
})();

// ======================= OBJECTION: website? (phrases 11,12) =======================
(function () {
  const sc = scene('objection'), a11 = P(11), a12 = P(12), end = P(13) - 0.05;
  const browser = `<div class="card" style="width:640px;padding:0;overflow:hidden"><div style="background:#EEEAFB;border-bottom:5px solid #17163A;padding:16px 22px;display:flex;align-items:center;gap:12px"><i style="width:18px;height:18px;border-radius:50%;background:#FF5C7A;border:3px solid #17163A"></i><i style="width:18px;height:18px;border-radius:50%;background:#FFC53D;border:3px solid #17163A"></i><i style="width:18px;height:18px;border-radius:50%;background:#1FB35C;border:3px solid #17163A"></i><div style="margin-left:14px;flex:1;background:#fff;border:3px solid #17163A;border-radius:20px;padding:6px 16px;font:600 24px Poppins;color:#5A5880">www.studio.com</div></div>
    <div style="padding:26px 28px 30px"><div style="height:120px;border-radius:16px;background:linear-gradient(120deg,#CFCDE6,#E7E5F5);border:4px solid #17163A"></div><div style="display:flex;gap:16px;margin-top:20px"><div style="flex:1;height:70px;border-radius:14px;background:#E7E5F5;border:4px solid #17163A"></div><div style="flex:1;height:70px;border-radius:14px;background:#E7E5F5;border:4px solid #17163A"></div><div style="flex:1;height:70px;border-radius:14px;background:#E7E5F5;border:4px solid #17163A"></div></div><div style="height:16px;border-radius:8px;background:#D9D7EC;margin-top:22px;width:86%"></div><div style="height:16px;border-radius:8px;background:#D9D7EC;margin-top:12px;width:62%"></div></div></div>`;
  add(sc, browser, { a: a11 + 0.05, b: end, css: 'left:70px;top:230px', rot: -2, sfx: 'whoosh', kind: 'right', to: 'left', id: 'browser' });
  add(sc, ICO.clock(150), { a: W(11, 'time') - 0.1, b: a12 + 0.4, css: 'left:640px;top:170px', rot: 8, fl: 5, sfx: 'pop', to: 'right' });
  add(sc, `<div class="pill pink" style="font-size:44px">time lagega...</div>`, { a: W(11, 'lagega') - 0.05, b: a12 + 0.3, css: 'left:560px;top:420px', rot: -4, to: 'right' });
  // strike (red cross) website par
  add(sc, `<svg width="700" height="480" viewBox="0 0 700 480"><path id="x1" d="M40 40 L660 440" stroke="#FF3B5C" stroke-width="22" stroke-linecap="round" fill="none" stroke-dasharray="760" stroke-dashoffset="760"/><path id="x2" d="M660 40 L40 440" stroke="#FF3B5C" stroke-width="22" stroke-linecap="round" fill="none" stroke-dasharray="760" stroke-dashoffset="760"/></svg>`, { a: W(12, 'website') - 0.1, b: end, css: 'left:40px;top:215px', kind: 'fade', din: 0.1, sfx: 'pop' });
  add(sc, `<div class="card" style="width:560px;padding:26px 34px;display:flex;align-items:center;gap:24px;background:#DDF8E8"><div style="flex:none">${ICO.check(84)}</div><div><div style="font:800 54px/1 Poppins">Sirf ek page</div><div style="font:600 28px Poppins;color:#33555A;margin-top:6px">kaam + booking button</div></div></div>`, { a: W(12, 'page') - 0.05, b: end, css: 'left:440px;top:640px', rot: 2, sfx: 'chime', to: 'right' });
  add(sc, `<div class="pill yellow" style="font-size:42px">${ICO.gear(48)}setup: IV Infotech</div>`, { a: W(12, 'setup') - 0.05, b: end, css: 'left:100px;top:790px', rot: -2 });
  dyn.push(t => {
    const x1 = scenesEl.querySelector('#x1'), x2 = scenesEl.querySelector('#x2'), t0 = W(12, 'website') - 0.05;
    if (x1) { x1.style.strokeDashoffset = (760 * (1 - C((t - t0) / 0.28))).toFixed(1); x2.style.strokeDashoffset = (760 * (1 - C((t - t0 - 0.22) / 0.28))).toFixed(1); }
  });
})();

// ======================= CTA: chat me 'haan' (phrase 13) =======================
(function () {
  const sc = scene('cta'), a13 = P(13), E0 = PE(13) + 1.05, end = E0;
  add(sc, `<div class="card" style="width:880px;padding:0;overflow:hidden"><div style="background:#fff;border-bottom:5px solid #17163A;padding:18px 26px;display:flex;align-items:center;gap:18px"><div style="width:70px;height:70px;border-radius:50%;border:4px solid #17163A;overflow:hidden;background:#fff;position:relative"><img src="../brand/iv-infotech-logo.png" style="position:absolute;left:6px;top:14px;height:44px;width:auto;max-width:none;clip-path:inset(0 76% 0 0)"></div><div><div style="font:800 36px Poppins">IV Infotech</div><div style="font:600 24px Poppins;color:#1FB35C">online</div></div></div>
    <div style="padding:26px 28px 24px;background:#F3F0FF;min-height:380px;position:relative;display:flex;flex-direction:column;gap:20px">
      <div id="m1" style="width:560px;background:#fff;border:4px solid #17163A;border-radius:24px 24px 24px 6px;padding:16px 22px;font:700 33px/1.25 Poppins;opacity:0">Ek chhota sample dekhna chahenge?</div>
      <div id="m2" style="margin-left:auto;background:#CFF7DD;border:4px solid #17163A;border-radius:24px 24px 6px 24px;padding:14px 30px;font:800 40px Poppins;opacity:0">haan<span class="tick">&#10003;&#10003;</span></div>
      <div id="m3" style="width:620px;background:#fff;border:4px solid #17163A;border-radius:24px 24px 24px 6px;padding:16px 22px;font:700 33px/1.25 Poppins;opacity:0">Details isi chat me bhej dete hain.</div></div>
    <div style="background:#fff;border-top:5px solid #17163A;padding:16px 22px;display:flex;align-items:center;gap:16px"><div id="inp" style="flex:1;border:4px solid #17163A;border-radius:44px;padding:14px 28px;font:700 40px Poppins;min-height:74px;background:#fff"></div><div style="width:76px;height:76px;border-radius:50%;background:#25D366;border:4px solid #17163A;display:flex;align-items:center;justify-content:center">${ICO.send(40)}</div></div></div>`,
    { a: a13 - 0.05, b: end, css: 'left:100px;top:180px', rot: -1, sfx: 'whoosh', kind: 'right', to: 'left' });
  add(sc, `<div class="pill orange" style="font-size:44px">likhna hai: haan</div>`, { a: W(13, 'chat') + 0.05, b: end, css: 'left:560px;top:130px', rot: 4, sfx: 'pop' });
  const tTyp = W(13, 'haan') - 0.05, tSend = tTyp + 0.75, tRep = tSend + 0.75;
  sfx(P(13) + 0.3, 'ding'); sfx(tSend, 'pop'); sfx(tRep, 'ding');
  for (let k = 0; k < 4; k++) sfx(tTyp + k * 0.16, 'tick');
  dyn.push(t => {
    const q = id => scenesEl.querySelector(id); if (!q('#inp')) return;
    q('#m1').style.opacity = C((t - (a13 + 0.25)) / 0.2).toFixed(2);
    const n = Math.round(4 * C((t - tTyp) / 0.6)); q('#inp').textContent = t < tSend ? 'haan'.slice(0, n) : '';
    q('#m2').style.opacity = C((t - tSend) / 0.18).toFixed(2);
    q('#m3').style.opacity = C((t - tRep) / 0.2).toFixed(2);
  });
})();

// ======================= END CARD =======================
(function () {
  const sc = scene('end'), E0 = PE(TL.phrases.length - 1) + 1.05;
  sparkles(sc, [[110, 260, 60, 0], [900, 230, 70, 1], [190, 560, 38, 2], [880, 600, 44, 3], [520, 200, 40, 4], [60, 820, 36, 5], [980, 820, 40, 0]], E0 + 0.05, 9999);
  add(sc, `<div style="width:1100px;height:760px;background:radial-gradient(closest-side,rgba(107,61,245,.42),rgba(89,180,255,.24) 58%,rgba(255,255,255,0))"></div>`, { a: E0, kind: 'fade', din: 0.5, css: 'left:-10px;top:170px', sfx: false });
  add(sc, `<div class="card" style="width:840px;height:270px;display:flex;align-items:center;justify-content:center"><img src="../brand/iv-infotech-logo.png" style="width:700px;height:auto"></div>`, { a: E0 + 0.05, css: 'left:120px;top:300px', rot: -2, sfx: 'whoosh', fl: 5 });
  add(sc, `<div class="pill purple" style="font-size:52px">ivinfotech.com</div>`, { a: E0 + 0.35, css: 'left:290px;top:640px', rot: 2, sfx: 'pop' });
  add(sc, `<div class="pill green" style="font-size:44px">${ICO.chat(50)}is chat me 'haan' likhiye</div>`, { a: E0 + 0.7, css: 'left:150px;top:790px', rot: -2, sfx: 'chime' });
  add(sc, `<div style="display:flex;gap:14px"><div class="ex">Example screens</div><div class="ex" style="background:#E3DAFF">AI voice</div></div>`, { a: E0 + 1.0, css: 'left:290px;top:900px', kind: 'fade', sfx: false });
})();
