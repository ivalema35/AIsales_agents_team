# -*- coding: utf-8 -*-
"""Kisi bhi video par word-by-word captions (same style jo hamare storybook video me hai): words bolne ke saath aate hain,
bola ja raha word peela highlight, chunk-wise (2-5 words), neeche halka gradient scrim.
Input: input.mp4 + words.json  ([[word, start, end], ...] sec me, video ke time par)
Output: captioned.mp4 (original audio ke saath). Playwright venv se chalao.
Usage: python caption_render.py [preview|final] [words.json]
"""
import json, shutil, subprocess, sys
from pathlib import Path
from playwright.sync_api import sync_playwright

HERE = Path(__file__).parent
MODE = sys.argv[1] if len(sys.argv) > 1 else "final"
WORDS = Path(sys.argv[2]) if len(sys.argv) > 2 else HERE / "words.json"
FFMPEG = str(HERE.parent / "tools_venv/Lib/site-packages/imageio_ffmpeg/binaries/ffmpeg-win-x86_64-v7.1.exe")
SRC = HERE / "input.mp4"
FPS = 30
W, H = 576, 1024                      # input ka size (WhatsApp compressed); caption isi par
S = W / 720.0                         # storybook (720 wide) ke sizes ko scale karne ka factor

words = json.loads(WORDS.read_text(encoding="utf-8"))   # [[w, s, e], ...]
DUR = float(subprocess.run([FFMPEG, "-i", str(SRC)], capture_output=True, text=True).stderr.split("Duration: ")[1].split(",")[0].split(":")[0]) * 3600
_d = subprocess.run([FFMPEG, "-i", str(SRC)], capture_output=True, text=True).stderr.split("Duration: ")[1].split(",")[0].split(":")
DUR = int(_d[0]) * 3600 + int(_d[1]) * 60 + float(_d[2])
PUNCT = ",।?!.;:"
LEAD = 0.03


def chunks(ws):
    out, cur = [], []
    nchar = lambda ids: sum(len(ws[x][0]) for x in ids) + len(ids) - 1
    for q, (w, s, e) in enumerate(ws):
        cur.append(q)
        gap = (ws[q + 1][1] - e) if q + 1 < len(ws) else 9
        if w[-1] in PUNCT or nchar(cur) >= 24 or len(cur) >= 5 or gap > 0.55:
            out.append(cur)
            cur = []
    if cur:
        out.append(cur)
    k = 0
    while k < len(out):
        if len(out[k]) == 1 and len(out) > 1:
            if k > 0 and nchar(out[k - 1] + out[k]) <= 34 and ws[out[k][0]][1] - ws[out[k - 1][-1]][2] < 0.8:
                out[k - 1] += out[k]; del out[k]; continue
            if k + 1 < len(out) and nchar(out[k] + out[k + 1]) <= 34 and ws[out[k + 1][0]][1] - ws[out[k][-1]][2] < 0.8:
                out[k + 1] = out[k] + out[k + 1]; del out[k]; continue
        k += 1
    return out


ch = chunks(words)
html_ch = ""
for ci, ids in enumerate(ch):
    t_last = words[ids[-1]][2]
    nxt = words[ch[ci + 1][0]][1] - LEAD if ci + 1 < len(ch) else DUR
    t_out = min(t_last + 0.35, nxt - 0.02, DUR - 0.02)
    spans = ""
    for q in ids:
        w, s, e = words[q]
        spans += f'<span class="w" style="--t:{round(s - LEAD, 2)}s;--d:{round(max(e - s, 0.18), 2)}s">{w}</span> '
    html_ch += f'<div class="capc" style="--h:{round(t_out, 2)}s">{spans}</div>'

CSS = f"""
*{{box-sizing:border-box;margin:0}}
html,body{{background:transparent;font-family:"Nirmala UI","Segoe UI",system-ui,sans-serif}}
#stage{{position:relative;width:{W}px;height:{H}px;overflow:hidden;background:transparent}}
.scrim{{position:absolute;left:0;right:0;bottom:0;height:{int(470*S)}px;background:linear-gradient(to top,rgba(6,10,22,.7) 0%,rgba(6,10,22,.42) 45%,rgba(6,10,22,0) 100%)}}
.capc{{position:absolute;left:{int(34*S)}px;right:{int(34*S)}px;bottom:{int(112*S)}px;text-align:center;font-weight:900;font-size:{int(58*S)}px;line-height:1.28;color:#fff;text-shadow:0 3px 0 rgba(0,0,0,.5),0 0 22px rgba(0,0,0,.65);animation:hide .06s var(--h) both}}
.capc .w{{display:inline-block;opacity:0;animation:wIn .16s var(--t) both,act var(--d) var(--t) both}}
@keyframes wIn{{from{{opacity:0;transform:translateY(10px) scale(.92)}}to{{opacity:1;transform:none}}}}
@keyframes act{{0%{{color:#fff}}12%{{color:#FFD23F}}88%{{color:#FFD23F}}100%{{color:#fff}}}}
@keyframes hide{{to{{opacity:0}}}}
"""
html = f'<!doctype html><html><meta charset="utf-8"><style>{CSS}</style><body><div id="stage"><div class="scrim"></div>{html_ch}</div></body></html>'
page_html = HERE / "caption_overlay.html"
page_html.write_text(html, encoding="utf-8")
print("chunks", len(ch), "| words", len(words), "| duration", round(DUR, 2))

SEEK = "t => { document.getAnimations().forEach(a => { a.pause(); a.currentTime = t; }); }"
FR = HERE / "frames_cap"
with sync_playwright() as p:
    b = p.chromium.launch(channel="chrome")
    pg = b.new_page(viewport={"width": W, "height": H}, device_scale_factor=1)
    pg.goto(page_html.as_uri())
    pg.evaluate("document.fonts.ready")
    if MODE == "preview":
        pv = HERE / "prev"
        pv.mkdir(exist_ok=True)
        picks = [words[q][2] + 0.04 for q in range(0, len(words), max(1, len(words) // 12))][:12]
        for k, tt in enumerate(picks):
            pg.evaluate(SEEK, tt * 1000)
            pg.screenshot(path=str(pv / f"o{k:02d}.png"), omit_background=True)
            subprocess.run([FFMPEG, "-y", "-loglevel", "error", "-ss", f"{tt:.2f}", "-i", str(SRC), "-frames:v", "1", str(pv / f"v{k:02d}.png")])
            subprocess.run([FFMPEG, "-y", "-loglevel", "error", "-i", str(pv / f"v{k:02d}.png"), "-i", str(pv / f"o{k:02d}.png"),
                            "-filter_complex", "overlay=0:0", "-frames:v", "1", str(pv / f"p{k:02d}.png")])
        print("previews ->", pv, picks)
        b.close()
        sys.exit(0)
    if FR.exists():
        shutil.rmtree(FR)
    FR.mkdir()
    n = int(DUR * FPS)
    for k in range(n):
        pg.evaluate(SEEK, (k / FPS) * 1000)
        pg.screenshot(path=str(FR / f"f{k:05d}.png"), omit_background=True)
    b.close()
print("overlay frames", n)

out = HERE / "captioned.mp4"
cmd = [FFMPEG, "-y", "-loglevel", "error", "-i", str(SRC), "-framerate", str(FPS), "-i", str(FR / "f%05d.png"),
       "-filter_complex", "[0:v][1:v]overlay=0:0:shortest=1,format=yuv420p[v]", "-map", "[v]", "-map", "0:a",
       "-c:v", "libx264", "-preset", "slow", "-crf", "20", "-c:a", "copy", "-movflags", "+faststart", str(out)]
r = subprocess.run(cmd, capture_output=True, text=True)
print("ffmpeg rc", r.returncode, r.stderr[-300:] if r.returncode else "", "| size MB", round(out.stat().st_size / 1e6, 2))
shutil.rmtree(FR)
