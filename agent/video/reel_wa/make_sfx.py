# -*- coding: utf-8 -*-
"""Halki UI sound effects (notification ding, bubble pop, scene whoosh, success chime) ffmpeg se banata hai aur sfx.wav likhta hai.
Events timeline.json se: hook notification, har scene ki shuruaat, chat bubbles, check mark. Awaaz ke upar bahut dheemi mix hoti hai (render.py)."""
import json, subprocess, sys
from pathlib import Path
HERE = Path(__file__).parent
sys.path.insert(0, str(HERE.parent))
import toolpaths
FF = toolpaths.ffmpeg()
TL = json.loads((HERE / "timeline.json").read_text(encoding="utf-8"))
P = lambda i: TL["phrases"][i]["start"]
SC = {s["id"]: s for s in TL["scenes"]}
SRC = {
    "ding":   "aevalsrc='0.55*sin(2*PI*1318*t)*exp(-7*t)+0.35*sin(2*PI*1760*t)*exp(-9*t)':d=0.6:s=48000",
    "pop":    "aevalsrc='0.7*sin(2*PI*(480+420*exp(-35*t))*t)*exp(-26*t)':d=0.2:s=48000",
    "whoosh": "anoisesrc=d=0.5:c=pink:a=0.6:r=48000,highpass=f=500,lowpass=f=5000,afade=t=in:d=0.22,afade=t=out:st=0.2:d=0.3",
    "chime":  "aevalsrc='0.5*sin(2*PI*660*t)*exp(-6*t)+0.5*gt(t\,0.09)*sin(2*PI*990*(t-0.09))*exp(-6*(t-0.09))':d=0.6:s=48000",
}
GAIN = {"ding": 0.5, "pop": 0.55, "whoosh": 0.22, "chime": 0.45}
ev = [(P(0) + 1.7, "ding")]
for sid in ["promise", "how", "objection", "board", "cta"]:
    ev.append((SC[sid]["start"] - 0.12, "whoosh"))
ev += [(P(4) + 0.2, "pop"), (P(5) + 0.08, "pop"), (P(6) + 0.15, "pop"), (P(8) + 0.1, "chime"), (P(14) + 1.3, "pop"), (P(15) + 0.25, "pop"), (SC["cta"]["end"] + 0.35, "chime")]
ins, fc, labs = [], [], []
for k, (t, kind) in enumerate(ev):
    ins += ["-f", "lavfi", "-i", SRC[kind]]
    fc.append(f"[{k}:a]volume={GAIN[kind]},adelay={int(max(0, t) * 1000)}:all=1[e{k}]"); labs.append(f"[e{k}]")
f = ";".join(fc) + ";" + "".join(labs) + f"amix=inputs={len(ev)}:normalize=0:duration=longest,apad=whole_dur={TL['total']}[o]"
r = subprocess.run([FF, "-y", "-hide_banner", "-loglevel", "error"] + ins + ["-filter_complex", f, "-map", "[o]", "-t", str(TL["total"]), "-ac", "1", "-ar", "48000", str(HERE / "sfx.wav")], capture_output=True, text=True)
print(r.stderr[-500:] if r.returncode else f"sfx.wav ok ({len(ev)} events)")
