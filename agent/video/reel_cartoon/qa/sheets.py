# -*- coding: utf-8 -*-
"""Final MP4 se barabar doori ke frames nikaal ke contact sheets banata hai (4x3 = 12 frames har sheet) + loudness / duration print karta hai.
  C:/ivtools/venv/Scripts/python.exe sheets.py ../renders/detailing_hi_v1_720.mp4 24   -> qa/final_sheet_1.png, final_sheet_2.png"""
import re, subprocess, sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent.parent))
import toolpaths
FF = toolpaths.ffmpeg()
mp4 = Path(sys.argv[1]).resolve(); n = int(sys.argv[2]) if len(sys.argv) > 2 else 24
r = subprocess.run([FF, "-hide_banner", "-i", str(mp4)], capture_output=True, text=True)
m = re.search(r"Duration: (\d+):(\d+):([\d.]+)", r.stderr); dur = int(m.group(1)) * 3600 + int(m.group(2)) * 60 + float(m.group(3))
print("duration", round(dur, 2), "s |", re.search(r"Video: [^\n]+", r.stderr).group(0)[:110])
lu = subprocess.run([FF, "-hide_banner", "-i", str(mp4), "-af", "ebur128=peak=true", "-f", "null", "-"], capture_output=True, text=True).stderr
print("loudness:", " | ".join(re.findall(r"^\s+(I:\s+[-\d.]+ LUFS|LRA:\s+[\d.]+ LU|Peak:\s+[-\d.]+ dBFS)", lu, re.M)[-3:]))
per = max(1, n // 12 + (1 if n % 12 else 0))
for k in range(per):
    t0 = dur * k * 12 / n
    out = HERE / f"final_sheet_{k + 1}.png"
    subprocess.run([FF, "-y", "-hide_banner", "-loglevel", "error", "-ss", f"{t0:.2f}", "-i", str(mp4), "-vf", f"fps={n / dur:.5f},scale=270:480,tile=4x3", "-frames:v", "1", str(out)], check=True)
    print("->", out)
