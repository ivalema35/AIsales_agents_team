"""Hindi storybook video ki ek lambi ElevenLabs voice file ko 8 scene-clips me kaatta hai.
Scenes ke beech ke <break 1.2s> pauses (>=1.1s silence) se boundary nikalta hai; scene ke andar ke chhote pauses
'phrases' ki tarah save hote hain (animation beats / caption timing ke liye).
Usage: python slice_voice_hi.py <full.mp3> <outdir>
Output: <outdir>/s1.wav .. s8.wav, scenes.json (per-scene start/end/dur + phrase times)
"""
import json, re, subprocess, sys
from pathlib import Path

HERE = Path(__file__).parent
FFMPEG = str(HERE.parent / "tools_venv/Lib/site-packages/imageio_ffmpeg/binaries/ffmpeg-win-x86_64-v7.1.exe")
src, out = Path(sys.argv[1]), Path(sys.argv[2])
out.mkdir(parents=True, exist_ok=True)
N_SCENES = 8
BREAK_MIN = 1.1     # itne lambe silence = scene boundary

r = subprocess.run([FFMPEG, "-i", str(src), "-af", "silencedetect=noise=-34dB:d=0.10", "-f", "null", "-"], capture_output=True, text=True).stderr
m = re.search(r"Duration: (\d+):(\d+):([\d.]+)", r)
total = int(m.group(1)) * 3600 + int(m.group(2)) * 60 + float(m.group(3))
starts = [float(x) for x in re.findall(r"silence_start: ([\d.]+)", r)]
ends = [float(x) for x in re.findall(r"silence_end: ([\d.]+)", r)]
if len(ends) < len(starts):          # file silence par khatam ho to last end = total
    ends.append(total)
sil = [[s, e] for s, e in zip(starts, ends)]

# speech segments = silences ke beech ke hisse
segs, cur = [], 0.0
for s, e in sil:
    if s - cur > 0.12:
        segs.append([cur, s])
    cur = e
if total - cur > 0.12:
    segs.append([cur, total])

# scene groups: do segments ke beech ka gap >= BREAK_MIN ho to naya scene
scenes = [[segs[0]]]
for prev, seg in zip(segs, segs[1:]):
    if seg[0] - prev[1] >= BREAK_MIN:
        scenes.append([seg])
    else:
        scenes[-1].append(seg)
print("total %.2fs | speech segments %d | scenes %d" % (total, len(segs), len(scenes)))
if len(scenes) != N_SCENES:
    sys.exit("ERROR: expected %d scenes, got %d" % (N_SCENES, len(scenes)))

meta = []
for i, grp in enumerate(scenes, 1):
    a = max(0.0, grp[0][0] - 0.06)
    b = min(total, grp[-1][1] + 0.14)
    f = out / ("s%d.wav" % i)
    subprocess.run([FFMPEG, "-y", "-loglevel", "error", "-ss", "%.3f" % a, "-to", "%.3f" % b, "-i", str(src),
                    "-ac", "1", "-ar", "44100", "-c:a", "pcm_s16le", str(f)], check=True)
    phrases = [[round(x[0] - a, 2), round(x[1] - a, 2)] for x in grp]
    meta.append({"scene": i, "start": round(a, 2), "end": round(b, 2), "dur": round(b - a, 2), "phrases": phrases})
    print("S%d: %.2f-%.2f  dur %.2fs  phrases %d  gaps-inside %s" % (
        i, a, b, b - a, len(grp), [round(grp[k + 1][0] - grp[k][1], 2) for k in range(len(grp) - 1)]))
(out / "scenes.json").write_text(json.dumps(meta, ensure_ascii=False, indent=1), encoding="utf-8")
print("total speech dur: %.1fs" % sum(x["dur"] for x in meta))
