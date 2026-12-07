# -*- coding: utf-8 -*-
"""Halki UI sound effects (pop, ding, whoosh, chime, tick). Events HTML page se aate hain (window.SFX_EVENTS = [[time, kind], ...]),
render.py unhe sfx_events.json me likhta hai; yeh file un kinds ko ffmpeg se banati hai aur numpy se sahi waqt par mix karke sfx.wav likhti hai.
Awaaz ke upar bahut dheemi mix hoti hai (render.py me weight 0.45)."""
import json, subprocess, sys, wave
from pathlib import Path

import numpy as np

HERE = Path(__file__).parent
sys.path.insert(0, str(HERE.parent))
import toolpaths
FF = toolpaths.ffmpeg()
SR = 48000
SRC = {
    "ding":   "aevalsrc='0.55*sin(2*PI*1318*t)*exp(-7*t)+0.35*sin(2*PI*1760*t)*exp(-9*t)':d=0.6:s=48000",
    "pop":    "aevalsrc='0.7*sin(2*PI*(480+420*exp(-35*t))*t)*exp(-26*t)':d=0.2:s=48000",
    "whoosh": "anoisesrc=d=0.5:c=pink:a=0.6:r=48000,highpass=f=500,lowpass=f=5000,afade=t=in:d=0.22,afade=t=out:st=0.2:d=0.3",
    "chime":  "aevalsrc='0.5*sin(2*PI*660*t)*exp(-6*t)+0.5*gt(t\\,0.09)*sin(2*PI*990*(t-0.09))*exp(-6*(t-0.09))':d=0.6:s=48000",
    "tick":   "aevalsrc='0.6*sin(2*PI*2100*t)*exp(-110*t)':d=0.06:s=48000",
}
GAIN = {"ding": 0.5, "pop": 0.5, "whoosh": 0.22, "chime": 0.42, "tick": 0.35}


def load_kind(kind, tmp):
    out = tmp / f"{kind}.wav"
    subprocess.run([FF, "-y", "-hide_banner", "-loglevel", "error", "-f", "lavfi", "-i", SRC[kind], "-ac", "1", "-ar", str(SR), str(out)], check=True)
    w = wave.open(str(out))
    return np.frombuffer(w.readframes(w.getnframes()), dtype=np.int16).astype(np.float32) / 32768


def build(events, total, out_path):
    tmp = HERE / "clips"; tmp.mkdir(exist_ok=True)
    kinds = {k: load_kind(k, tmp) for k in SRC}
    buf = np.zeros(int(total * SR) + SR, dtype=np.float32)
    last = {}
    n = 0
    for t, kind in events:
        if kind not in kinds:
            continue
        if kind in last and t - last[kind] < 0.06:   # ek hi waqt par bahut saare pop ek saath na bajein
            continue
        last[kind] = t
        s = kinds[kind] * GAIN[kind]; i = int(t * SR)
        if i >= len(buf):
            continue
        buf[i:i + len(s)] += s[: len(buf) - i]; n += 1
    buf = np.clip(buf[: int(total * SR)], -1, 1)
    w = wave.open(str(out_path), "wb"); w.setnchannels(1); w.setsampwidth(2); w.setframerate(SR)
    w.writeframes((buf * 32767).astype(np.int16).tobytes()); w.close()
    return n


if __name__ == "__main__":
    ev = json.loads((HERE / "sfx_events.json").read_text(encoding="utf-8"))
    TL = json.loads((HERE / "timeline.json").read_text(encoding="utf-8"))
    print("sfx.wav ok,", build(ev, TL["total"], HERE / "sfx.wav"), "events")
