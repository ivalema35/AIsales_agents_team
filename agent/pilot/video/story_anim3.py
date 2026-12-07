# -*- coding: utf-8 -*-
"""Hindi storybook video v3 (kie.ai clips, clean edit): AI clips as-is + minimal English overlays + word-by-word synced Hindi captions.
- On-screen text sirf jahan zaroori: cards / bubbles / board / proof / CTA (sab English). Captions = narration (pure Devanagari), word-by-word.
- Word timing: voice ke detected pauses (scenes.json phrases) + syllable-weight proportional split (koi ASR nahi, isliye estimate).
Usage (Playwright venv): python story_anim3.py preview|final
"""
import json, re, shutil, subprocess, sys
from pathlib import Path
from playwright.sync_api import sync_playwright

HERE = Path(__file__).parent
DIST = HERE / "dist" / "story"
KIE = HERE / "dist" / "kie"
MODE = sys.argv[1]
VDIR = DIST / "audio_ruhaan"
FPS, W, H = 30, 720, 1280
FFMPEG = str(HERE.parent / "tools_venv/Lib/site-packages/imageio_ffmpeg/binaries/ffmpeg-win-x86_64-v7.1.exe")
LEAD, TAIL, TAIL_LAST = 0.35, 0.30, 1.9

meta = json.loads((VDIR / "scenes.json").read_text(encoding="utf-8"))
DUR = [m["dur"] for m in meta]
PH = [m["phrases"] for m in meta]
BUD = [round(DUR[i] + LEAD + (TAIL_LAST if i == 7 else TAIL), 2) for i in range(8)]
START = [round(sum(BUD[:i]), 2) for i in range(8)]
TOTAL = round(sum(BUD), 2)
NF = [len(list((KIE / "frames" / f"s{n}").glob("f*.jpg"))) for n in range(1, 9)]
SFX = []

# narration (voice_script_hi.txt jaisa hi) -> captions
TEXT = [
    "देर रात एक खरीदार ने आपका ऐड देखा, और आपको व्हाट्सऐप कर दिया।",
    "लेकिन आपके व्हाट्सऐप में पहले से दर्जनों चैट्स हैं। उसका मैसेज नीचे दब गया।",
    "जवाब देर से मिला, तो खरीदार अक्सर किसी और के पास चला जाता है।",
    "पर ऐसा होना ज़रूरी नहीं। आई-वी इन्फोटेक के साथ, हर इन्क्वायरी को मिलता है एक ठिकाना।",
    "इन्क्वायरी आते ही, ब्रोशर और विज़िट का लिंक अपने-आप चला जाता है। आमतौर पर, कुछ ही सेकंड में।",
    "हर इन्क्वायरी का स्टेटस और सोर्स, एक ही जगह दिखता है। कौन-सा ऐड चला, पता चलता है।",
    "आपकी टीम का समय बातचीत में लगे, चैट्स ढूँढने में नहीं। तक्षशिला इंस्टिट्यूट में, ऐसे ही फ़ॉलो-अप से एडमिशन कन्वर्ज़न चालीस प्रतिशत बढ़ा। हमारी पब्लिश्ड केस स्टडी के अनुसार।",
    "रिवरव्यू हाइट्स का फ्री सैंपल पेज चाहिए? बिना खर्च, बिना बंधन। बस व्हाट्सऐप पर, येस लिखिए।",
]

CONS = set(chr(c) for c in range(0x0915, 0x093A))
MATRA = set(chr(c) for c in range(0x093E, 0x094D)) | {"ॢ", "ॣ", "ॉ", "ॅ"}
INDEP = set(chr(c) for c in range(0x0904, 0x0915))
VIRAMA, NUKTA = "्", "़"


def syl(word):
    """Devanagari shabd ke syllable-weight ka andaaza (final schwa lagbhag silent)"""
    w = re.sub(r"[^ऀ-ॿ]", "", word)
    n, i, L = 0.0, 0, len(w)
    while i < L:
        c = w[i]
        if c in INDEP:
            n += 1
            i += 1
        elif c in CONS:
            j = i + 1
            if j < L and w[j] == NUKTA:
                j += 1
            if j < L and w[j] == VIRAMA:
                i = j + 1                       # conjunct: agla vyanjan jodta hai
                continue
            if j < L and w[j] in MATRA:
                n += 1
                j += 1
            else:
                last = all(ch not in CONS and ch not in INDEP for ch in w[j:])
                n += 0.35 if last else 1       # shabd ke ant ka 'a' lagbhag nahi bolte
            i = j
        else:
            i += 1
    return max(n, 0.6) + 0.3                   # 0.3: shabd ke shuru ka onset


def word_times(i):
    """scene i ke words ke (start,end) voice-relative seconds"""
    words = TEXT[i].split()
    wt = [syl(w) for w in words]
    cum = [0.0]
    for x in wt:
        cum.append(cum[-1] + x)
    P = PH[i]
    d = [e - s for s, e in P]
    D, Wt = sum(d), cum[-1]
    n, k = len(words), len(P)
    # Words ko phrases me baantna (DP): har phrase ki bolne ki speed (syllable-weight / sec) poore scene ki speed ke
    # aas-paas honi chahiye; bade pause (>=0.3 s) punctuation par girne chahiye (bonus), bina punctuation par penalty.
    rate = Wt / D
    is_p = lambda b: words[b - 1][-1] in ",।?!"
    gaps = [P[j + 1][0] - P[j][1] for j in range(k - 1)]

    def seg(j, a, b):                       # phrase j ko words[a:b] dene ka cost
        return (cum[b] - cum[a] - rate * d[j]) ** 2 / max(d[j], 0.15)

    def cutc(j, b):
        if gaps[j] < 0.3:
            return 0.0
        return (-8 * gaps[j]) if is_p(b) else (6 * gaps[j])

    INF = 1e9
    # best[j][b] = phrases 0..j ko words[0:b] dene ka min cost
    best = [dict() for _ in range(k)]
    for b in range(1, n - (k - 1) + 1):
        best[0][b] = (seg(0, 0, b) + (cutc(0, b) if k > 1 else 0.0), None)
    for j in range(1, k):
        lo, hi = j + 1, n - (k - 1 - j)
        for b in range(lo, hi + 1):
            cands = [(best[j - 1][b0][0] + seg(j, b0, b), b0) for b0 in best[j - 1] if b0 < b]
            c, b0 = min(cands)
            best[j][b] = (c + (cutc(j, b) if j < k - 1 else 0.0), b0)
    cuts = []
    if k > 1:
        bb = n
        # last phrase words[b0:n]: last phrase cost already handled by transition to b=n
        bb = best[k - 1][n][1]
        for j in range(k - 2, -1, -1):
            cuts.append(bb)
            bb = best[j][bb][1]
        cuts.reverse()
    bounds = [0] + cuts + [n]
    out = [None] * n
    for j in range(k):
        a, b = bounds[j], bounds[j + 1]
        s0, e0 = P[j]
        tot = cum[b] - cum[a]
        for q in range(a, b):
            s = s0 + (cum[q] - cum[a]) / tot * (e0 - s0)
            e = s0 + (cum[q + 1] - cum[a]) / tot * (e0 - s0)
            out[q] = (s, e)
    return words, out


def chunks_for(words, tm):
    chunks, cur = [], []
    nchar = lambda ids: sum(len(words[x]) for x in ids) + len(ids) - 1
    for q, w in enumerate(words):
        cur.append(q)
        gap = (tm[q + 1][0] - tm[q][1]) if q + 1 < len(words) else 9
        if w[-1] in ",।?!" or nchar(cur) >= 24 or len(cur) >= 5 or gap > 0.55:
            chunks.append(cur)
            cur = []
    if cur:
        chunks.append(cur)
    k = 0
    while k < len(chunks):                    # akela shabd wala chunk jod do
        if len(chunks[k]) == 1 and len(chunks) > 1:
            if k > 0 and nchar(chunks[k - 1] + chunks[k]) <= 34:
                chunks[k - 1] += chunks[k]
                del chunks[k]
                continue
            if k + 1 < len(chunks) and nchar(chunks[k] + chunks[k + 1]) <= 34:
                chunks[k + 1] = chunks[k] + chunks[k + 1]
                del chunks[k]
                continue
        k += 1
    return chunks


def caption_html(i):
    words, tm = word_times(i)
    ch = chunks_for(words, tm)
    base = START[i] + LEAD
    html = ""
    for ci, ids in enumerate(ch):
        t_in = base + tm[ids[0]][0] - 0.03
        t_last = base + tm[ids[-1]][1]
        nxt = base + tm[ch[ci + 1][0]][0] - 0.03 if ci + 1 < len(ch) else START[i] + BUD[i]
        t_out = min(t_last + 0.35, nxt - 0.02, START[i] + BUD[i] - 0.05)
        spans = ""
        for q in ids:
            s = round(base + tm[q][0] - 0.03, 2)
            dur = round(max(tm[q][1] - tm[q][0], 0.18), 2)
            spans += f'<span class="w" style="--t:{s}s;--d:{dur}s">{words[q]}</span> '
        html += f'<div class="capc" style="--h:{round(t_out,2)}s">{spans}</div>'
    return html


def T(i, x=0.0):
    return round(START[i] + LEAD + x, 2)


def ph(i, k):
    return PH[i][min(k, len(PH[i]) - 1)][0]


def big(i):
    p = PH[i]
    if len(p) < 2:
        return DUR[i] * 0.5
    gaps = [(p[k + 1][0] - p[k][1], k + 1) for k in range(len(p) - 1)]
    return p[max(gaps)[1]][0]


def sfx(kind, t):
    SFX.append((kind, round(max(t, 0), 2)))


def frame_for(i, t):
    u = max(t - START[i], 0.0)
    n = NF[i]
    k = int(u * FPS)
    if k < n:
        return k
    r = k - (n - 1)
    return max((n - 1) - r, 0) if r < n else 0


def sec(i, cls, inner, tag=""):
    first = " first" if i == 0 else ""
    t = f'<div class="tag">{tag}</div>' if tag else ""
    return (f'<section class="sc {cls}{first}" style="--S:{START[i]}s"><img class="bg" id="bg{i}" alt=""><div class="scrim"></div>'
            f'{t}{inner}{caption_html(i)}</section>')


BASE_CSS = """
*{box-sizing:border-box;margin:0}
html,body{background:#000;font-family:"Nirmala UI","Segoe UI",system-ui,sans-serif}
.sc{position:relative;width:720px;height:1280px;overflow:hidden;color:#fff}
.night{background:#0b1020}.day{background:#E7EEFF;color:#0b1020}
.bg{position:absolute;left:0;top:0;width:100%;height:100%;object-fit:cover;z-index:0}
.scrim{position:absolute;left:0;right:0;bottom:0;height:470px;background:linear-gradient(to top,rgba(6,10,22,.78) 0%,rgba(6,10,22,.52) 45%,rgba(6,10,22,0) 100%);z-index:3;pointer-events:none}
.capc{position:absolute;left:34px;right:34px;bottom:112px;text-align:center;font-weight:900;font-size:58px;line-height:1.28;color:#fff;z-index:6;text-shadow:0 3px 0 rgba(0,0,0,.5),0 0 22px rgba(0,0,0,.65);animation:hide .06s var(--h) both}
.capc .w{display:inline-block;opacity:0;animation:wIn .16s var(--t) both,act var(--d) var(--t) both}
@keyframes wIn{from{opacity:0;transform:translateY(10px) scale(.92)}to{opacity:1;transform:none}}
@keyframes act{0%{color:#fff}12%{color:#FFD23F}88%{color:#FFD23F}100%{color:#fff}}
@keyframes hide{to{opacity:0}}
.tag{position:absolute;top:44px;left:36px;font-size:22px;font-weight:800;letter-spacing:.04em;background:rgba(255,255,255,.2);border:1.5px solid rgba(255,255,255,.45);border-radius:999px;padding:8px 20px;z-index:4;backdrop-filter:blur(4px)}
.bub{position:absolute;font-size:30px;font-weight:700;line-height:1.3;padding:16px 22px;border-radius:26px;max-width:380px;color:#0b1020;box-shadow:0 10px 26px rgba(0,0,0,.28);z-index:2}
.bub.out{background:#D9FDD3;border-bottom-right-radius:6px}.bub.in{background:#fff;border-bottom-left-radius:6px}
.bub .lnk{display:block;margin-top:8px;background:#F0F4FF;border-radius:12px;padding:8px 12px;color:#1F3FC4;font-weight:800;font-size:26px}
.phoneUI{position:absolute;width:420px;border-radius:44px;background:#fff;border:12px solid #0b1020;overflow:hidden;box-shadow:0 30px 70px rgba(0,0,0,.45);color:#0b1020}
.phoneUI .hd{background:#0F6B45;color:#fff;font-weight:800;font-size:28px;padding:30px 20px 14px}
.row{display:flex;gap:12px;align-items:center;padding:14px 16px;border-bottom:1px solid #EDF0F7;font-size:25px;font-weight:700}
.row i{width:44px;height:44px;border-radius:50%;background:linear-gradient(135deg,#cfd8ff,#9fb4ff);flex:none}
.row span{flex:1;overflow:hidden;white-space:nowrap;text-overflow:ellipsis}
.row u{text-decoration:none;min-width:34px;height:34px;border-radius:17px;background:#25D366;color:#fff;font-size:20px;font-weight:800;display:grid;place-items:center;padding:0 8px}
.badge99{position:absolute;background:#E5484D;color:#fff;font-weight:900;font-size:56px;border-radius:44px;padding:4px 28px 10px;box-shadow:0 14px 34px rgba(229,72,77,.5)}
.card{position:absolute;background:#fff;border:2px solid #D6DCF0;border-radius:24px;padding:16px 20px;font-size:28px;font-weight:800;color:#0b1020;box-shadow:0 14px 34px rgba(11,16,32,.28);z-index:2}
.card small{display:block;font-size:22px;color:#586079;font-weight:700}
.col{position:absolute;top:0;width:128px;background:#F1F4FF;border-radius:16px;padding:8px}
.col h5{font-size:20px;color:#fff;border-radius:999px;padding:3px 10px;margin-bottom:8px;text-align:center}
.mini{background:#fff;border:1.5px solid #D6DCF0;border-radius:10px;padding:6px 8px;font-size:17px;margin-bottom:6px;font-weight:700;color:#0b1020}
.mini.ok{background:#E8F7EE;border-color:#16A34A}
.btn{position:absolute;background:#0B7F39;color:#fff;font-weight:900;font-size:40px;border-radius:26px;padding:20px 40px;box-shadow:0 20px 40px rgba(11,127,57,.5)}
"""

ANIM_CSS = """
#stage{position:relative;width:720px;height:1280px;overflow:hidden;background:#000}
#stage .sc{position:absolute;left:0;top:0;margin:0;isolation:isolate;animation:slideIn .42s cubic-bezier(.22,.9,.28,1) var(--S) both}
#stage .sc.first{animation:none}
@keyframes slideIn{from{transform:translateX(100%)}to{transform:none}}
.a{animation-delay:var(--t,0s);animation-duration:.55s;animation-fill-mode:both;animation-timing-function:cubic-bezier(.2,.9,.3,1.15)}
.pop{animation-name:pop}.up{animation-name:up}.dn{animation-name:dn}.lf{animation-name:lf}.rt{animation-name:rt}.slam{animation-name:slam;animation-duration:.5s}
@keyframes pop{0%{opacity:0;transform:scale(.4)}60%{opacity:1;transform:scale(1.1)}100%{opacity:1;transform:scale(1)}}
@keyframes up{from{opacity:0;transform:translateY(70px)}to{opacity:1;transform:none}}
@keyframes dn{from{opacity:0;transform:translateY(-70px)}to{opacity:1;transform:none}}
@keyframes lf{from{opacity:0;transform:translateX(-160px)}to{opacity:1;transform:none}}
@keyframes rt{from{opacity:0;transform:translateX(160px)}to{opacity:1;transform:none}}
@keyframes slam{0%{opacity:0;transform:scale(1.7)}70%{opacity:1;transform:scale(.96)}100%{opacity:1;transform:scale(1)}}
.pls{display:inline-block;animation:pls 1.3s ease-in-out infinite}
@keyframes pls{0%,100%{transform:scale(1)}50%{transform:scale(1.12)}}
.pulse{animation:pulse 1.15s ease-in-out infinite}
@keyframes pulse{0%,100%{transform:scale(1);box-shadow:0 20px 40px rgba(11,127,57,.5)}50%{transform:scale(1.06);box-shadow:0 0 0 14px rgba(34,197,94,.25),0 20px 40px rgba(11,127,57,.5)}}
.hideat{animation:hide .05s var(--h) both}
.mk{background:linear-gradient(transparent 52%,#FFE066 52%) no-repeat 0 0/0% 100%;animation:mk .6s var(--t) both}
@keyframes mk{to{background-size:100% 100%}}
.flash{animation:flash .9s var(--t) both}
@keyframes flash{0%{filter:none;transform:scale(1)}40%{filter:brightness(1.3);transform:scale(1.14)}100%{filter:none;transform:scale(1)}}
.dots span{display:inline-block;width:14px;height:14px;border-radius:50%;background:#7A8399;margin:0 4px;animation:dot .9s infinite}
.dots span:nth-child(2){animation-delay:.15s}.dots span:nth-child(3){animation-delay:.3s}
@keyframes dot{0%,100%{transform:translateY(0);opacity:.5}50%{transform:translateY(-8px);opacity:1}}
@property --n{syntax:'<integer>';inherits:false;initial-value:0}
.cnt{counter-reset:n var(--n);animation:cnt 1.1s ease-out var(--t) both}
.cnt::after{content:counter(n)}
@keyframes cnt{from{--n:0}to{--n:40}}
.rowhl{animation:rt .55s cubic-bezier(.2,.9,.3,1.15) var(--t) both,hlon .35s ease-out var(--t2) both}
@keyframes hlon{to{background:#FFF4D6;outline:3px solid #FFB020}}
"""

scenes = []

# 1. buyer ne ad dekhkar WhatsApp kiya
i = 0
bt = T(i, max(ph(i, 4) - 0.3, 0.5))
sfx("pop", bt); sfx("ding", bt)
scenes.append(sec(i, "night",
    '<div class="a dn" style="position:absolute;top:130px;right:30px;width:280px;--t:-1s;z-index:2"><div class="card" style="position:relative;width:280px;transform:rotate(5deg)"><small>Sponsored</small>Riverview Heights<small>Mota Varachha, Surat</small></div></div>'
    f'<div class="bub out a pop" style="left:310px;top:350px;max-width:370px;--t:{bt}s">Need 3 BHK details 🙏 <small style="font-size:20px;color:#3B8F47">✓✓</small></div>',
    "Example"))

# 2. enquiry builder ke WhatsApp me dab gayi
i = 1
rows = "".join(f'<div class="row"><i></i><span>{n}</span><u>{c}</u></div>' for n, c in
               [("Family Group", 24), ("Society Group", 58), ("Supplier – cement", 9), ("Sales team", 31)])
hl_t = T(i, min(big(i), 1.1))
hl2 = T(i, ph(i, 3))
sfx("thud", T(i, 0.25)); sfx("pop", hl_t); sfx("pop", hl2)
scenes.append(sec(i, "night",
    f'<div class="a up" style="position:absolute;right:22px;top:92px;width:420px;height:10px;--t:{T(i,0.0)}s;z-index:2"><div style="position:absolute;right:0;top:0;width:420px;transform:scale(.66);transform-origin:top right">'
    f'<div class="phoneUI" style="position:relative"><div class="hd">WhatsApp</div>{rows}'
    f'<div class="row rowhl" style="--t:{hl_t}s;--t2:{hl2}s"><i></i><span>New: 3 BHK enquiry…</span><u>1</u></div>'
    '<div class="row"><i></i><span>Brokers Group</span><u>41</u></div><div class="row"><i></i><span>Site engineer</span><u>12</u></div></div>'
    '<div class="badge99" style="right:-34px;top:-52px"><span class="pls">99+</span></div></div></div>'))

# 3. jawab nahi, khareedaar gaya
i = 2
cd_t = T(i, big(i) + 0.9)
sfx("pop", cd_t)
scenes.append(sec(i, "day",
    f'<div class="card a lf" style="left:24px;top:230px;width:300px;font-size:26px;--t:{cd_t}s"><small>Another builder</small>✔ Brochure sent</div>'))

# 4. IV aata hai (sirf clip + caption)
i = 3
sfx("ding", T(i, 0.15))
scenes.append(sec(i, "day", ""))

# 5. auto-reply
i = 4
R = T(i, ph(i, 1))
sfx("pop", T(i, 0.3)); sfx("ding", R)
scenes.append(sec(i, "day",
    f'<div class="bub out a pop" style="left:330px;top:620px;--t:{T(i,0.3)}s">Need 3 BHK details 🙏 <small style="font-size:20px;color:#3B8F47">✓✓</small></div>'
    f'<div class="a up" style="position:absolute;left:36px;top:760px;--t:{round(R-0.8,2)}s;z-index:2"><div class="hideat" style="--h:{R}s"><div class="bub in dots" style="position:relative;padding:20px 24px"><span></span><span></span><span></span></div></div></div>'
    f'<div class="bub in a pop" style="left:36px;top:750px;max-width:440px;--t:{R}s">Thank you! 🙏 Here is the brochure. Pick a visit time:<span class="lnk">📅 Choose visit time</span></div>'))

# 6. lead board
i = 5
st_t, so_t = T(i, ph(i, 0) + 0.15), T(i, ph(i, 1))
for k in range(4):
    sfx("pop", T(i, 0.5 + 0.4 * k))
mini = lambda body, t, ok="": f'<div class="mini a up {ok}" style="font-size:21px;--t:{t}s">{body}</div>'
src = lambda txt, c="#586079": f'<span class="mk" style="color:{c};--t:{so_t}s">{txt}</span>'
scenes.append(sec(i, "day",
    f'<div class="a up" style="position:absolute;left:0;right:0;top:575px;display:flex;justify-content:center;--t:{T(i,0.0)}s;z-index:2"><div style="position:relative;width:640px;height:480px;background:#fff;border:12px solid #0b1020;border-radius:36px;padding:18px;overflow:hidden;color:#0b1020;transform:scale(.8);transform-origin:top center;box-shadow:0 24px 60px rgba(11,16,32,.4)">'
    '<div style="display:flex;justify-content:space-between;align-items:baseline;margin-bottom:12px"><div style="font-size:30px;font-weight:900">Riverview Heights · Enquiries</div><div style="font-size:20px;font-weight:800;color:#8A93AD">Sample data</div></div>'
    '<div style="position:relative;height:380px">'
    f'<div class="col" style="left:0;top:0;width:190px;height:370px"><h5 class="flash" style="background:#2F55F4;font-size:24px;--t:{st_t}s">New (2)</h5>'
    + mini("Rahul · 3 BHK<br>" + src("Instagram ad"), T(i, 0.5)) + mini("Neha · 2 BHK<br>" + src("WhatsApp"), T(i, 0.9)) + '</div>'
    f'<div class="col" style="left:206px;top:0;width:190px;height:370px"><h5 class="flash" style="background:#E08A00;font-size:24px;--t:{st_t+0.25}s">Called (1)</h5>'
    + mini("Amit · 3 BHK<br>" + src("Facebook ad") + "<br>Call back: tomorrow", T(i, 1.3)) + '</div>'
    f'<div class="col" style="left:412px;top:0;width:190px;height:370px"><h5 class="flash" style="background:#16A34A;font-size:24px;--t:{st_t+0.5}s">Visit set (1)</h5>'
    + mini("Sejal · 3 BHK<br>" + src("Website") + "<br><span style='color:#0B6A30'>Visit: 5 pm ✔</span>", T(i, 1.7), "ok") + '</div></div></div></div>'))

# 7. fayde + proof
i = 6
NUM = T(i, ph(i, 5) - 0.35)
sfx("pop", NUM); sfx("ding", NUM)
scenes.append(sec(i, "day",
    f'<div class="card a pop" style="left:60px;top:690px;width:600px;--t:{NUM}s">'
    '<div style="display:flex;align-items:center;gap:24px"><div style="font-size:96px;font-weight:900;color:#0B7F39;line-height:1">+<span class="cnt" style="--t:' + str(NUM + 0.2) + 's"></span>%</div>'
    '<div style="font-size:30px;line-height:1.25">Admission conversion<small style="font-size:24px">Takshashila Institute · published case study</small></div></div></div>'))

# 8. CTA
i = 7
bt8 = T(i, ph(i, 3))
sfx("thud", T(i, 0.1)); sfx("ding", bt8)
scenes.append(sec(i, "night",
    f'<div class="a slam" style="position:absolute;left:36px;right:36px;top:110px;text-align:center;font-size:60px;font-weight:900;line-height:1.2;text-shadow:0 4px 24px rgba(0,0,0,.6);z-index:2;--t:{T(i,0.1)}s">Riverview Heights<br><span style="color:#22D3EE">FREE</span> sample page</div>'
    f'<div class="a pop" style="position:absolute;left:0;right:0;top:330px;display:flex;justify-content:center;--t:{bt8}s;z-index:2"><div class="btn pulse" style="position:relative">Reply YES on WhatsApp</div></div>'))

for k in range(1, 8):
    sfx("whoosh", START[k] - 0.02)

html = (f'<!doctype html><html lang="hi"><meta charset="utf-8"><title>story3</title><style>{BASE_CSS}{ANIM_CSS}</style>'
        f'<body><div id="stage">{"".join(scenes)}</div></body></html>')
out_html = DIST / "story_anim3.html"
out_html.write_text(html, encoding="utf-8")
# word timing dump (review ke liye)
dump = []
for i in range(8):
    w, tm = word_times(i)
    dump.append([[w[q], round(START[i] + LEAD + tm[q][0], 2), round(START[i] + LEAD + tm[q][1], 2)] for q in range(len(w))])
(DIST / "word_timing.json").write_text(json.dumps(dump, ensure_ascii=False, indent=1), encoding="utf-8")
print("budgets", BUD, "total", TOTAL, "| sfx", len(SFX))

SEEK = "t => { document.getAnimations().forEach(a => { a.pause(); a.currentTime = t; }); }"
SETF = """async (items) => { await Promise.all(items.map(async ([id, url]) => { const im = document.getElementById(id); if (im.dataset.u !== url) { im.src = url; im.dataset.u = url; try { await im.decode(); } catch (e) {} } }));
  await new Promise(r => requestAnimationFrame(() => requestAnimationFrame(r))); }"""


def bg_items(t):
    items = []
    for i in range(8):
        if START[i] - 0.5 <= t < START[i] + BUD[i] + 0.6:
            k = frame_for(i, t) + 1
            items.append([f"bg{i}", (KIE / "frames" / f"s{i+1}" / f"f{k:04d}.jpg").as_uri()])
    return items


FRAMES = HERE / "frames_story3"
with sync_playwright() as p:
    b = p.chromium.launch(channel="chrome", args=["--allow-file-access-from-files"])
    page = b.new_page(viewport={"width": W, "height": H}, device_scale_factor=1)
    page.goto(out_html.as_uri())
    page.evaluate("document.fonts.ready")
    if MODE == "preview":
        pv = DIST / "prev3"
        pv.mkdir(exist_ok=True)
        for k in range(8):
            wt = json.loads((DIST / "word_timing.json").read_text(encoding="utf-8"))[k]
            mid = wt[len(wt) // 2][1] + 0.05            # beech ke shabd ke turant baad
            late = wt[-2][1] + 0.05
            for tag, tt in (("a", wt[1][1] + 0.05), ("b", mid), ("c", late)):
                page.evaluate(SETF, bg_items(tt))
                page.evaluate(SEEK, tt * 1000)
                page.screenshot(path=str(pv / f"s{k+1}{tag}.png"))
        print("previews ->", pv)
        b.close()
        sys.exit(0)
    if FRAMES.exists():
        shutil.rmtree(FRAMES)
    FRAMES.mkdir()
    n = int(TOTAL * FPS)
    for k in range(n):
        tt = k / FPS
        page.evaluate(SETF, bg_items(tt))
        page.evaluate(SEEK, tt * 1000)
        page.screenshot(path=str(FRAMES / f"f{k:05d}.jpg"), type="jpeg", quality=92)
    b.close()
print("frames", n)

out = DIST / "riverview_hi_kie_v3_final.mp4"
cmd = [FFMPEG, "-y", "-loglevel", "error", "-framerate", str(FPS), "-i", str(FRAMES / "f%05d.jpg")]
vf = ["-vf", "scale=in_range=pc:out_range=tv:flags=bicubic,format=yuv420p", "-color_range", "tv",
      "-c:v", "libx264", "-preset", "slow", "-crf", "25", "-maxrate", "2000k", "-bufsize", "4000k", "-r", str(FPS)]
for k in range(8):
    cmd += ["-i", str(VDIR / f"s{k+1}.wav")]
fc = []
for k in range(8):
    d = int((START[k] + LEAD) * 1000)
    fc.append(f"[{k+1}:a]afade=t=in:d=0.02,adelay={d}|{d}[v{k}]")
fc.append("".join(f"[v{k}]" for k in range(8)) + "amix=inputs=8:normalize=0,aformat=sample_rates=44100:channel_layouts=stereo[voice]")
labels = []
rec = {
    "whoosh": "anoisesrc=d=0.5:c=pink:r=44100,highpass=f=350,lowpass=f=7000,afade=t=in:d=0.16,afade=t=out:st=0.2:d=0.3,volume=0.5,aformat=channel_layouts=stereo",
    "pop": "sine=f=820:d=0.09:r=44100,afade=t=out:st=0.02:d=0.07,volume=0.55,aformat=channel_layouts=stereo",
    "ding": "sine=f=1320:d=0.5:r=44100,afade=t=out:st=0.03:d=0.47,volume=0.4,aformat=channel_layouts=stereo",
    "thud": "sine=f=110:d=0.4:r=44100,afade=t=out:st=0.04:d=0.36,volume=0.9,aformat=channel_layouts=stereo",
}
for k, (kind, t) in enumerate(SFX):
    d = int(t * 1000)
    fc.append(f"{rec[kind]},adelay={d}|{d}[x{k}]")
    labels.append(f"[x{k}]")
fc.append("".join(labels) + f"amix=inputs={len(labels)}:normalize=0,volume=0.5[sfx]")
fc.append("[voice][sfx]amix=inputs=2:normalize=0,loudnorm=I=-16:TP=-1.5:LRA=9,apad=whole_dur=" + str(TOTAL) + "[aout]")
cmd += ["-filter_complex", ";".join(fc), "-map", "0:v", "-map", "[aout]"] + vf + ["-c:a", "aac", "-b:a", "128k", "-ar", "44100", "-t", str(TOTAL), "-movflags", "+faststart", str(out)]
r = subprocess.run(cmd, capture_output=True, text=True)
print("ffmpeg rc", r.returncode, r.stderr[-400:] if r.returncode else "", "| size MB", round(out.stat().st_size / 1e6, 2))
shutil.rmtree(FRAMES)
