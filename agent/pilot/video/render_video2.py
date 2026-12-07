"""v2 kinetic video: text JSON (ek bhasha) + beat timings -> HTML -> deterministic frames -> MP4.
Usage (Playwright wala venv se):
  python render_video2.py <lang> preview          # sirf 7 still frames
  python render_video2.py <lang> silent           # poori video, bina audio (visual review)
  python render_video2.py <lang> final            # audio/<lang>_b1..b7.mp3 ke saath, timing audio ke hisaab se
"""
import json, re, subprocess, sys, shutil
from pathlib import Path
from playwright.sync_api import sync_playwright

HERE = Path(__file__).parent
LANG, MODE = sys.argv[1], sys.argv[2]
DIST = HERE / "dist" / "rh-7k3q9x"
AUDIO = DIST / "audio2"
FRAMES = HERE / "frames2"
FPS = 30
W, H = 1080, 1920
FFMPEG = str(HERE.parent / "tools_venv/Lib/site-packages/imageio_ffmpeg/binaries/ffmpeg-win-x86_64-v7.1.exe")

texts = json.loads((HERE / "texts" / f"{LANG}.json").read_text(encoding="utf-8"))
DEFAULT = [2.6, 3.0, 2.4, 2.8, 5.4, 3.6, 3.8]          # silent preview ke liye beat durations (sec)
MIN_VIS = [2.4, 2.6, 2.2, 2.6, 5.0, 3.4, 3.4]
LEAD, TAIL = 0.25, 0.35
if MODE == "final":
    durs = json.loads((AUDIO / f"durations_{LANG}.json").read_text())
    budgets = [round(max(MIN_VIS[i], durs[i] + LEAD + TAIL), 2) for i in range(7)]
else:
    budgets = DEFAULT
starts = [round(sum(budgets[:i]), 2) for i in range(7)]
def clip(n):
    w = AUDIO / f"{LANG}_b{n}.wav"
    return w if w.exists() else AUDIO / f"{LANG}_b{n}.mp3"


def seg_starts(n):
    """Clip ke andar har bole gaye hisse ka start (sec). Pauses silencedetect se; beech ke chhote blips (saans/click) ignore."""
    sd = subprocess.run([FFMPEG, "-i", str(clip(n)), "-af", "silencedetect=noise=-34dB:d=0.10", "-f", "null", "-"], capture_output=True, text=True).stderr
    ss = [float(x) for x in re.findall(r"silence_start: ([\d.]+)", sd)]
    ee = [float(x) for x in re.findall(r"silence_end: ([\d.]+)", sd)]
    sil = []
    for a, b in zip(ss, ee):
        if sil and a - sil[-1][1] < 0.09:      # dono silences ke beech sirf blip -> jod do
            sil[-1][1] = b
        else:
            sil.append([a, b])
    return [0.06] + [b for a, b in sil if a > 0.2 and (b - a) > 0.2]


ROWS = [0.6, 1.55, 2.5, 3.45]                       # B5 rows ke default timings (silent preview)
T3, T7 = 1.0, 1.6                                   # B3/B7 ki doosri line ke default timings
WT = [0.05, 0.2, 0.35, 0.5, 0.75]                   # B4 words ke default timings
if MODE == "final":
    s5 = seg_starts(5)
    if len(s5) >= 4:
        ROWS = [round(LEAD + x - 0.08, 2) for x in s5[:4]]            # row voice se thoda pehle aaye
    s3, s7 = seg_starts(3), seg_starts(7)
    if len(s3) >= 2:
        T3 = round(LEAD + s3[1] - 0.08, 2)
    if len(s7) >= 2:
        T7 = round(LEAD + s7[1] - 0.08, 2)
    d4 = durs[3]                                                       # B4 ke 5 words poori line par failao
    WT = [round(LEAD + f * d4 - 0.05, 2) for f in (0.0, 0.2, 0.32, 0.55, 0.72)]
    print("rows", ROWS, "T3", T3, "T7", T7, "WT", WT)
TOTAL = round(sum(budgets), 2)
print("budgets", budgets, "total", TOTAL)

# B2 ke bubbles: fixed positions (deterministic), tezi se pop-in
BUB = [(0, 520, 560, 0), (300, 640, 640, 1), (40, 770, 520, 0), (380, 890, 600, 1), (0, 1010, 640, 0), (260, 1130, 700, 1),
       (60, 1250, 540, 0), (420, 1370, 560, 1), (0, 1490, 620, 0), (300, 1610, 640, 1), (80, 1730, 500, 0), (440, 1840, 520, 1)]
bubbles = []
for k, (x, y, w, g) in enumerate(BUB):
    t = round(0.45 + k * 0.11, 2)
    bubbles.append(f'<div class="bub{" g" if g else ""}" style="left:{84 + x}px;top:{y - 60}px;width:{w}px;--t:{t}s;--o:{"right" if g else "left"}"><i></i><i></i></div>')

html = (HERE / "video2.template.html").read_text(encoding="utf-8")
html = html.replace("@@BUBBLES@@", "\n  ".join(bubbles))
for i in range(7):
    html = html.replace(f"@@S{i+1}@@", str(starts[i])).replace(f"@@D{i+1}@@", str(budgets[i]))
for i, v in enumerate(ROWS):
    html = html.replace(f"@@R{i+1}@@", str(v))
html = html.replace("@@T3@@", str(T3)).replace("@@T7@@", str(T7))
for i, v in enumerate(WT):
    html = html.replace(f"@@W{i+1}@@", str(v))
for k, v in texts.items():
    html = html.replace("{{" + k + "}}", v)
assert "{{" not in html, "text token missing in " + LANG
html = html.replace('lang="en"', f'lang="{LANG}"', 1)
out_html = DIST / f"video2_{LANG}.html"
out_html.write_text(html, encoding="utf-8")

SEEK = "t => { document.getAnimations().forEach(a => { a.pause(); a.currentTime = t; }); }"
if FRAMES.exists():
    shutil.rmtree(FRAMES)
FRAMES.mkdir()
with sync_playwright() as p:
    b = p.chromium.launch(channel="chrome")
    page = b.new_page(viewport={"width": W, "height": H}, device_scale_factor=1)
    page.goto(out_html.as_uri())
    page.evaluate("document.fonts.ready")
    if MODE == "preview":
        shots = DIST / f"shots2_{LANG}"; shots.mkdir(exist_ok=True)
        for i in range(7):
            page.evaluate(SEEK, (starts[i] + min(budgets[i] - 0.5, 2.4)) * 1000)
            page.screenshot(path=str(shots / f"b{i+1}.png"))
        print("shots ->", shots); b.close(); sys.exit(0)
    n = int(TOTAL * FPS)
    for k in range(n):
        page.evaluate(SEEK, (k / FPS) * 1000)
        page.screenshot(path=str(FRAMES / f"f{k:05d}.jpg"), type="jpeg", quality=92)
    b.close()
print("frames", n)

out = DIST / f"kinetic_{LANG}_{MODE}.mp4"
cmd = [FFMPEG, "-y", "-loglevel", "error", "-framerate", str(FPS), "-i", str(FRAMES / "f%05d.jpg")]
vf = ["-vf", "scale=in_range=pc:out_range=tv:flags=bicubic,format=yuv420p", "-color_range", "tv",
      "-c:v", "libx264", "-preset", "medium", "-crf", "21", "-r", str(FPS)]
if MODE == "final":
    for i in range(7):
        cmd += ["-i", str(clip(i + 1))]
    fc = []
    for i in range(7):
        d = int((starts[i] + LEAD) * 1000)
        fc.append(f"[{i+1}:a]adelay={d}|{d}[v{i}]")
    fc.append("".join(f"[v{i}]" for i in range(7)) + "amix=inputs=7:normalize=0,aformat=sample_rates=44100:channel_layouts=stereo[voice]")
    sf = []
    for i in range(1, 7):                              # whoosh: har beat transition par
        d = int(max(0, (starts[i] - 0.28) * 1000))
        fc.append(f"anoisesrc=d=0.5:c=pink:r=44100,highpass=f=350,lowpass=f=7000,afade=t=in:d=0.18,afade=t=out:st=0.22:d=0.28,volume=0.55,aformat=channel_layouts=stereo,adelay={d}|{d}[w{i}]")
        sf.append(f"[w{i}]")
    for i in (0, 3, 6):                                # slam hit: B1, B4, B7 ke shuru me
        d = int((starts[i] + 0.12) * 1000)
        fc.append(f"sine=f=62:d=0.4:r=44100,afade=t=out:st=0.04:d=0.36,volume=0.9,aformat=channel_layouts=stereo,adelay={d}|{d}[h{i}]")
        sf.append(f"[h{i}]")
    fc.append("".join(sf) + f"amix=inputs={len(sf)}:normalize=0,volume=0.22[sfx]")
    fc.append("[voice][sfx]amix=inputs=2:normalize=0,loudnorm=I=-16:TP=-1.5:LRA=9[aout]")
    cmd += ["-filter_complex", ";".join(fc), "-map", "0:v", "-map", "[aout]"] + vf + ["-c:a", "aac", "-b:a", "128k", "-ar", "44100", "-t", str(TOTAL), "-movflags", "+faststart", str(out)]
else:
    cmd += vf + ["-an", "-t", str(TOTAL), "-movflags", "+faststart", str(out)]
r = subprocess.run(cmd, capture_output=True, text=True)
print("ffmpeg rc", r.returncode, r.stderr[-300:] if r.returncode else "", "| size MB", round(out.stat().st_size / 1e6, 2))
shutil.rmtree(FRAMES)
