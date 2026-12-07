// chars.js - do cartoon characters (Rohan = studio owner, Guide = IV Infotech) pure SVG; har frame par update(state) se hilte hain.
// Reference (feedsavy-intro-lite.mp4) jaisa: moti ink outline + white sticker border + flat colour. Characters hamare apne design hain (copy nahi).
// Mouth awaaz ke asli amplitude (timeline.json -> env) se chalta hai; aankhein blink karti hain; mood se brows/mouth badalte hain; hands gestures aate-jaate hain.
const INK = '#17163A';

// ---------- hands (wrist = (0,0), haath upar (-y) ki taraf, sleeve neeche) ----------
function handShapes(type) {
  // outline + fill dono pass me wahi shapes use hote hain
  if (type === 'open') return `<rect x="-36" y="-76" width="72" height="78" rx="26"/><rect x="-35" y="-128" width="15" height="62" rx="7.5"/><rect x="-17" y="-142" width="17" height="74" rx="8.5"/><rect x="2" y="-134" width="16" height="68" rx="8"/><rect x="20" y="-112" width="14" height="52" rx="7"/><rect x="-62" y="-80" width="20" height="54" rx="10" transform="rotate(-38 -52 -53)"/>`;
  if (type === 'point') return `<rect x="-38" y="-72" width="74" height="74" rx="27"/><rect x="-18" y="-156" width="19" height="92" rx="9.5"/><rect x="-44" y="-62" width="46" height="19" rx="9.5" transform="rotate(28 -21 -52)"/>`;
  return `<rect x="-38" y="-76" width="76" height="78" rx="28"/><rect x="-16" y="-146" width="22" height="78" rx="11" transform="rotate(-8 -5 -100)"/>`; // thumb up
}
function handDetails(type) {
  if (type === 'open') return `<path d="M-19 -68 V-96 M0 -68 V-100 M19 -64 V-90" stroke="${INK}" stroke-width="4" stroke-linecap="round" fill="none"/>`;
  if (type === 'point') return `<path d="M6 -62 Q18 -50 6 -38 M22 -60 Q34 -48 22 -34" stroke="${INK}" stroke-width="4" stroke-linecap="round" fill="none"/>`;
  return `<path d="M4 -52 H30 M4 -34 H30 M4 -16 H28" stroke="${INK}" stroke-width="4" stroke-linecap="round" fill="none"/>`;
}
function handSVG(type, skin, jacket, trim) {
  const shapes = handShapes(type);
  return `<rect x="-46" y="-8" width="92" height="520" rx="40" fill="${jacket}" stroke="${INK}" stroke-width="6"/>
    <path d="M-46 70 H46 M-46 94 H46" stroke="${trim}" stroke-width="9" opacity=".95"/>
    <g fill="${INK}" stroke="${INK}" stroke-width="12" stroke-linejoin="round">${shapes}</g>
    <g fill="${skin}">${shapes}</g>${handDetails(type)}`;
}

// ---------- character ----------
function makeChar(kind) {
  const R = kind === 'rohan', p = kind + '_';
  const C = R
    ? { skin: '#DDA26D', skinSh: '#C48752', hair: '#21150F', jacket: '#2A2F5E', jacket2: '#3B4382', trim: '#FF8A3D', iris: '#6A3B1B', blush: '#E67A58', brow: '#21150F' }
    : { skin: '#F3C09A', skinSh: '#E2A57C', hair: '#2D1B58', jacket: '#2B3BFF', jacket2: '#4B5BFF', trim: '#FFFFFF', iris: '#8C3DFF', blush: '#FF8FA6', brow: '#2D1B58' };
  const eyeRx = R ? 32 : 38, eyeRy = R ? 37 : 45, irisR = R ? 23 : 28, ex = R ? 52 : 57, ey = R ? 244 : 236;
  const headD = 'M140 225 C140 110 205 55 280 55 C355 55 420 110 420 225 C420 320 360 385 280 395 C200 385 140 320 140 225 Z';
  const bodyD = R ? 'M246 432 C190 440 100 452 60 504 C34 542 24 598 22 640 L538 640 C536 598 526 542 500 504 C460 452 370 440 314 432 Z'
                  : 'M246 432 C196 440 118 454 82 504 C58 540 50 598 48 640 L512 640 C510 598 502 540 478 504 C442 454 364 440 314 432 Z';
  const neckD = 'M236 350 L236 452 L324 452 L324 350 Z';
  const hairBackD = 'M128 230 C100 90 196 22 280 22 C364 22 460 90 432 230 C452 340 478 500 446 628 L114 628 C82 500 108 340 128 230 Z';
  const hairFrontD = 'M130 246 C112 110 198 36 280 36 C362 36 448 110 430 246 C414 196 376 156 334 146 C312 141 292 124 280 100 C268 124 248 141 226 146 C184 156 146 196 130 246 Z';
  const capD = 'M134 150 C130 32 196 -34 280 -34 C364 -34 430 32 426 150 C380 136 330 130 280 130 C230 130 180 136 134 150 Z';
  const brimD = 'M122 146 Q280 108 438 146 Q462 176 424 190 Q280 158 136 190 Q98 176 122 146 Z';
  const sideburnL = 'M142 190 C136 220 140 252 150 276 L164 262 C158 238 160 214 164 196 Z';
  const sideburnR = 'M418 190 C424 220 420 252 410 276 L396 262 C402 238 400 214 396 196 Z';
  const earL = '<ellipse cx="140" cy="240" rx="22" ry="32"/>', earR = '<ellipse cx="420" cy="240" rx="22" ry="32"/>';

  const defs = `<defs>
    <path id="${p}head" d="${headD}"/><path id="${p}body" d="${bodyD}"/><path id="${p}neck" d="${neckD}"/>
    <g id="${p}ears">${earL}${earR}</g>
    ${R ? `<path id="${p}cap" d="${capD}"/><path id="${p}brim" d="${brimD}"/>` : `<path id="${p}hairB" d="${hairBackD}"/><path id="${p}hairF" d="${hairFrontD}"/>`}
    <clipPath id="${p}clipL"><ellipse cx="0" cy="0" rx="${eyeRx}" ry="${eyeRy}"/></clipPath>
  </defs>`;

  const outlineStyle = 'fill="#fff" stroke="#fff" stroke-width="30" stroke-linejoin="round"';
  const outl = `<g id="${p}outHairB" class="mv">${R ? '' : `<use href="#${p}hairB" ${outlineStyle}/>`}</g>
    <g id="${p}outBody" class="br"><use href="#${p}body" ${outlineStyle}/><use href="#${p}neck" ${outlineStyle}/></g>
    <g id="${p}outHead" class="mv"><use href="#${p}head" ${outlineStyle}/><use href="#${p}ears" ${outlineStyle}/>${R ? `<use href="#${p}cap" ${outlineStyle}/><use href="#${p}brim" ${outlineStyle}/>` : `<use href="#${p}hairF" ${outlineStyle}/>`}</g>`;

  const hairBackG = R ? '' : `<use href="#${p}hairB" fill="${C.hair}" stroke="${INK}" stroke-width="6" stroke-linejoin="round"/>
    <path d="M150 200 C140 300 150 420 142 600 M410 200 C420 300 410 420 418 600" stroke="#6C47C4" stroke-width="7" fill="none" stroke-linecap="round" opacity=".55"/>`;

  const bodyG = R ? `
    <use href="#${p}body" fill="${C.jacket}" stroke="${INK}" stroke-width="6" stroke-linejoin="round"/>
    <path d="M238 434 Q280 490 322 434 L346 640 L214 640 Z" fill="#fff" stroke="${INK}" stroke-width="6" stroke-linejoin="round"/>
    <path d="M238 434 L206 476 L250 520 L262 452 Z M322 434 L354 476 L310 520 L298 452 Z" fill="${C.jacket2}" stroke="${INK}" stroke-width="6" stroke-linejoin="round"/>
    <path d="M60 520 Q150 508 214 560 M500 520 Q410 508 346 560" stroke="${C.trim}" stroke-width="10" fill="none" stroke-linecap="round" opacity=".95"/>
    <path d="M88 478 Q132 448 202 462 L214 566 Q150 552 94 574 Z" fill="#FFC53D" stroke="${INK}" stroke-width="6" stroke-linejoin="round"/>
    <path d="M110 488 L120 566 M150 478 L158 560" stroke="#F29A00" stroke-width="6" stroke-linecap="round"/>
    <circle cx="372" cy="568" r="26" fill="#fff" stroke="${INK}" stroke-width="5"/><path d="M372 548 L378 564 L394 568 L378 574 L372 590 L366 574 L350 568 L366 564 Z" fill="#FF8A3D" stroke="${INK}" stroke-width="3"/>`
  : `
    <use href="#${p}body" fill="${C.jacket}" stroke="${INK}" stroke-width="6" stroke-linejoin="round"/>
    <path d="M236 434 Q280 500 324 434 L352 640 L208 640 Z" fill="#fff" stroke="${INK}" stroke-width="6" stroke-linejoin="round"/>
    <path d="M236 434 L196 468 L232 526 L254 452 Z M324 434 L364 468 L328 526 L306 452 Z" fill="${C.jacket2}" stroke="${INK}" stroke-width="6" stroke-linejoin="round"/>
    <path d="M84 534 Q150 520 206 574 M476 534 Q410 520 354 574" stroke="#fff" stroke-width="9" fill="none" stroke-linecap="round" opacity=".9"/>
    <g clip-path="url(#${p}patchclip)"><image href="../brand/iv-infotech-logo.png" x="262" y="548" width="300" height="66" preserveAspectRatio="none"/></g>`;
  const bodyDefsExtra = R ? '' : `<defs><clipPath id="${p}patchclip"><rect x="262" y="548" width="76" height="66"/></clipPath></defs>`;

  const neckG = `<use href="#${p}neck" fill="${C.skinSh}" stroke="${INK}" stroke-width="6" stroke-linejoin="round"/>`;

  const eye = (cx, cy, sgn) => `<g id="${p}eye${sgn < 0 ? 'L' : 'R'}" transform="translate(${cx} ${cy})">
      <g class="open"><ellipse rx="${eyeRx}" ry="${eyeRy}" fill="#fff" stroke="${INK}" stroke-width="5"/>
        <g clip-path="url(#${p}clipL)"><g class="iris"><circle r="${irisR}" fill="${C.iris}"/><circle r="${irisR * 0.56}" fill="#1B1020"/><circle cx="${irisR * 0.36}" cy="${-irisR * 0.4}" r="${irisR * 0.3}" fill="#fff"/><circle cx="${-irisR * 0.34}" cy="${irisR * 0.34}" r="${irisR * 0.15}" fill="#fff"/></g></g>
        <path d="M${-eyeRx - 6} ${-eyeRy * 0.2} Q0 ${-eyeRy * 1.32} ${eyeRx + 6} ${-eyeRy * 0.2}" stroke="${INK}" stroke-width="${R ? 9 : 10}" fill="none" stroke-linecap="round"/>
        ${R ? '' : `<path d="M${sgn * (eyeRx + 4)} ${-eyeRy * 0.35} l${sgn * 14} -10 M${sgn * (eyeRx + 2)} ${-eyeRy * 0.05} l${sgn * 15} -2" stroke="${INK}" stroke-width="5" stroke-linecap="round"/>`}</g>
      <g class="shut" display="none"><path d="M${-eyeRx} 4 Q0 ${eyeRy * 0.55} ${eyeRx} 4" stroke="${INK}" stroke-width="8" fill="none" stroke-linecap="round"/></g>
    </g>`;
  const brow = (cx, id) => `<g id="${p}${id}" transform="translate(${cx} ${R ? 200 : 180})"><path d="M-38 6 Q0 -12 38 6" stroke="${C.brow}" stroke-width="${R ? 14 : 10}" fill="none" stroke-linecap="round"/></g>`;
  const mouth = `<g id="${p}mouth" transform="translate(280 340)">
      <path class="m_smileSm" d="M-24 -4 Q0 12 24 -4" stroke="${INK}" stroke-width="6" fill="none" stroke-linecap="round"/>
      <path class="m_smile" d="M-36 -8 Q0 30 36 -8" stroke="${INK}" stroke-width="6" fill="none" stroke-linecap="round"/>
      <path class="m_flat" d="M-24 2 L24 2" stroke="${INK}" stroke-width="6" fill="none" stroke-linecap="round"/>
      <path class="m_frown" d="M-26 10 Q0 -10 26 10" stroke="${INK}" stroke-width="6" fill="none" stroke-linecap="round"/>
      <g class="m_o"><ellipse cx="0" cy="6" rx="15" ry="21" fill="#4A1426" stroke="${INK}" stroke-width="5"/><ellipse cx="0" cy="16" rx="8" ry="6" fill="#FF7A8A"/></g>
      <g class="m_1"><ellipse cx="0" cy="4" rx="19" ry="11" fill="#4A1426" stroke="${INK}" stroke-width="5"/></g>
      <g class="m_2"><ellipse cx="0" cy="6" rx="27" ry="19" fill="#4A1426" stroke="${INK}" stroke-width="5"/><ellipse cx="0" cy="15" rx="14" ry="7" fill="#FF7A8A"/></g>
      <g class="m_3"><path d="M-36 -6 Q0 -10 36 -6 Q34 38 0 40 Q-34 38 -36 -6 Z" fill="#4A1426" stroke="${INK}" stroke-width="5" stroke-linejoin="round"/><path d="M-31 -5 Q0 -8 31 -5 L30 6 Q0 10 -30 6 Z" fill="#fff"/><ellipse cx="0" cy="28" rx="17" ry="9" fill="#FF7A8A"/></g>
    </g>`;
  const stubble = R ? `<path d="M148 268 C158 342 214 392 280 395 C346 392 402 342 412 268 C384 306 342 304 280 304 C218 304 176 306 148 268 Z" fill="${C.hair}" opacity=".17"/>
      <path d="M240 314 Q280 300 320 314 Q302 325 280 320 Q258 325 240 314 Z" fill="${C.hair}"/>` : '';
  const headG = R ? `
    <use href="#${p}ears" fill="${C.skin}" stroke="${INK}" stroke-width="6"/>
    <path d="${sideburnL}" fill="${C.hair}"/><path d="${sideburnR}" fill="${C.hair}"/>
    <use href="#${p}head" fill="${C.skin}" stroke="${INK}" stroke-width="6" stroke-linejoin="round"/>
    ${stubble}
    <ellipse cx="190" cy="296" rx="28" ry="16" fill="${C.blush}" opacity=".42"/><ellipse cx="370" cy="296" rx="28" ry="16" fill="${C.blush}" opacity=".42"/>
    <path d="M277 266 Q268 284 286 286" stroke="${INK}" stroke-width="5" fill="none" stroke-linecap="round" opacity=".8"/>
    ${eye(228, ey, -1)}${eye(332, ey, 1)}${brow(228, 'browL')}${brow(332, 'browR')}${mouth}
    <use href="#${p}cap" fill="#FF7A2F" stroke="${INK}" stroke-width="6" stroke-linejoin="round"/>
    <path d="M160 14 C190 -10 240 -18 280 -18" stroke="#FFA05C" stroke-width="9" fill="none" stroke-linecap="round" opacity=".7"/>
    <use href="#${p}brim" fill="#E2601A" stroke="${INK}" stroke-width="6" stroke-linejoin="round"/>
    <path d="M280 10 L290 36 L316 46 L290 56 L280 82 L270 56 L244 46 L270 36 Z" fill="#fff" stroke="${INK}" stroke-width="4" stroke-linejoin="round"/>
    <g id="${p}sweat" display="none"><path d="M452 150 C436 176 432 196 452 204 C472 196 468 176 452 150 Z" fill="#7FD0FF" stroke="${INK}" stroke-width="5" stroke-linejoin="round"/></g>`
  : `
    <use href="#${p}ears" fill="${C.skin}" stroke="${INK}" stroke-width="6"/>
    <use href="#${p}head" fill="${C.skin}" stroke="${INK}" stroke-width="6" stroke-linejoin="round"/>
    <ellipse cx="186" cy="300" rx="28" ry="16" fill="${C.blush}" opacity=".5"/><ellipse cx="374" cy="300" rx="28" ry="16" fill="${C.blush}" opacity=".5"/>
    <path d="M277 270 Q270 285 285 288" stroke="${INK}" stroke-width="5" fill="none" stroke-linecap="round" opacity=".75"/>
    ${eye(222, ey, -1)}${eye(338, ey, 1)}${brow(222, 'browL')}${brow(338, 'browR')}${mouth}
    <use href="#${p}hairF" fill="${C.hair}" stroke="${INK}" stroke-width="6" stroke-linejoin="round"/>
    <path d="M170 150 C200 100 250 70 280 62 M390 150 C360 100 310 70 280 62" stroke="#6C47C4" stroke-width="7" fill="none" stroke-linecap="round" opacity=".6"/>
    <circle cx="140" cy="306" r="13" fill="none" stroke="#FFB800" stroke-width="7"/><circle cx="420" cy="306" r="13" fill="none" stroke="#FFB800" stroke-width="7"/>
    <path d="M196 122 L204 140 L222 148 L204 156 L196 174 L188 156 L170 148 L188 140 Z" fill="#FFC53D" stroke="${INK}" stroke-width="4" stroke-linejoin="round"/>`;

  const hands = `<g id="${p}handL" display="none"><g class="in" transform="translate(${R ? 96 : 110} 560)"><g class="rot"></g></g></g>
    <g id="${p}handR" display="none"><g class="in" transform="translate(${R ? 464 : 450} 560)"><g class="rot"></g></g></g>`;

  const svg = `<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 560 640" width="560" height="640" style="overflow:visible">${defs}${bodyDefsExtra}
    <g id="${p}outl">${outl}</g>
    <g id="${p}hairBG" class="mv">${hairBackG}</g>
    <g id="${p}bodyG" class="br">${bodyG}</g>
    <g id="${p}neckG" class="br">${neckG}</g>
    <g id="${p}headG" class="mv">${headG}</g>
    ${hands}</svg>`;

  const wrap = document.createElement('div');
  wrap.className = 'char ' + kind;
  wrap.innerHTML = svg;
  const q = s => wrap.querySelector(s);
  const el = {
    wrap, mv: [...wrap.querySelectorAll('.mv')], br: [...wrap.querySelectorAll('.br')],
    eyeL: q('#' + p + 'eyeL'), eyeR: q('#' + p + 'eyeR'), browL: q('#' + p + 'browL'), browR: q('#' + p + 'browR'),
    mouth: q('#' + p + 'mouth'), sweat: q('#' + p + 'sweat'), handL: q('#' + p + 'handL'), handR: q('#' + p + 'handR'),
  };
  el.irisL = el.eyeL.querySelector('.iris'); el.irisR = el.eyeR.querySelector('.iris');
  el.mouthParts = [...el.mouth.children];
  const browPos = { cx: R ? [228, 332] : [222, 338], y: R ? 200 : 180 };
  let lastHand = { L: '', R: '' };

  function setHand(side, g) {
    const h = side === 'L' ? el.handL : el.handR;
    if (!g || g.p <= 0.001) { h.setAttribute('display', 'none'); return; }
    const sig = g.type;
    if (lastHand[side] !== sig) { // sirf gesture badalne par svg dobara banta hai
      h.querySelector('.rot').innerHTML = `<g ${side === 'R' ? 'transform="scale(-1 1)"' : ''}>${handSVG(g.type, C.skin, C.jacket, C.trim)}</g>`;
      lastHand[side] = sig;
    }
    const e = g.p, out = (1 - e) * 260;
    const base = side === 'L' ? (R ? 96 : 110) : (R ? 464 : 450);
    const tilt = (side === 'L' ? -12 : 12) + (g.wave || 0);
    h.setAttribute('display', '');
    h.querySelector('.in').setAttribute('transform', `translate(${base} ${560 + out}) rotate(${tilt})`);
  }

  function update(s) {
    // head + body motion
    const hb = `translate(0 ${s.bob.toFixed(2)}) rotate(${s.tilt.toFixed(2)} 280 430)`;
    el.mv.forEach(g => g.setAttribute('transform', hb));
    const br = `translate(0 ${(-s.breath * 4).toFixed(2)}) scale(1 ${(1 + s.breath * 0.01).toFixed(4)})`;
    el.br.forEach(g => g.setAttribute('transform', br));
    // eyes
    [el.eyeL, el.eyeR].forEach(e => {
      const open = e.querySelector('.open'), shut = e.querySelector('.shut');
      open.setAttribute('display', s.blink ? 'none' : ''); shut.setAttribute('display', s.blink ? '' : 'none');
    });
    const gz = `translate(${(s.look.x * 9).toFixed(1)} ${(s.look.y * 7).toFixed(1)})`;
    el.irisL.setAttribute('transform', gz); el.irisR.setAttribute('transform', gz);
    // brows
    const m = s.m;
    const bl = `translate(${browPos.cx[0]} ${browPos.y + m.bl[0]}) rotate(${m.bl[1]})`, brr = `translate(${browPos.cx[1]} ${browPos.y + m.br[0]}) rotate(${m.br[1]}) scale(-1 1)`;
    el.browL.setAttribute('transform', bl); el.browR.setAttribute('transform', brr);
    // mouth
    let show = m.mouth;
    if (s.level > 0) show = (m.open === 'wide' && s.level >= 2) ? 'm_3' : 'm_' + Math.min(3, s.level);
    el.mouthParts.forEach(n => n.setAttribute('display', n.getAttribute('class') === show ? '' : 'none'));
    if (el.sweat) {
      el.sweat.setAttribute('display', s.sweat ? '' : 'none');
      if (s.sweat) el.sweat.setAttribute('transform', `translate(0 ${(Math.sin(s.t * 6) * 3).toFixed(1)})`);
    }
    setHand('L', s.gL); setHand('R', s.gR);
  }
  return { el, update, kind };
}

// mood table: brows [dy, rot] (L, R), closed-mouth shape, open-mouth style
const MOODS = {
  neutral: { bl: [0, 0], br: [0, 0], mouth: 'm_smileSm' },
  listen: { bl: [-2, 0], br: [-2, 0], mouth: 'm_smileSm' },
  worry: { bl: [-4, -14], br: [-4, 14], mouth: 'm_frown' },
  sad: { bl: [2, -20], br: [2, 20], mouth: 'm_frown' },
  angry: { bl: [6, 13], br: [6, -13], mouth: 'm_flat' },
  wow: { bl: [-18, 0], br: [-18, 0], mouth: 'm_o', open: 'wide' },
  happy: { bl: [-10, -3], br: [-10, 3], mouth: 'm_smile', open: 'wide' },
  doubt: { bl: [-16, -6], br: [3, 9], mouth: 'm_flat' },
  think: { bl: [-8, -8], br: [-2, 6], mouth: 'm_flat' },
};
