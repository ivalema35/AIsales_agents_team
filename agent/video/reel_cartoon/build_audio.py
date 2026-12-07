# -*- coding: utf-8 -*-
"""2-character video ki awaaz jodta hai. ElevenLabs ke MP3 se phrase clips banata hai, script.json ke order me jodta hai, aur likhta hai:
  timeline.json  (har phrase ka start/dur/speaker + mouth envelope: 30 fps par 0-3 level, asli awaaz ke amplitude se)
  narration.wav  (clips apne start time par)
MP3 kaatne ke 2 tareeke (apne aap chunta hai):
  1. <break> wali lambi chup (>= 1.2 s) agar line-ginti jitni mili  -> chup par kaatta hai.
  2. warna (owner ne poori script ek take me bol di) -> Whisper word-times se line ki shuruaat dhundta hai (align_voice.py), sabse shaant point par kaatta hai.
Chalane ka tareeka (media venv):
  build_audio.py --all voice_all.mp3                    (sab lines ek awaaz / ek MP3)
  build_audio.py --a voice_a.mp3 --b voice_b.mp3        (Rohan alag, guide alag)
  build_audio.py --ab voice_ab.mp3                      (ek MP3: pehle Block A ki lines, phir Block B ki lines, ek hi awaaz)
  build_audio.py --ab monika.mp3 --a rohan_male.mp3     (sab lines monika; Rohan ki lines male MP3 se badal do)"""
import argparse, json, re, subprocess, sys, wave
from pathlib import Path

import numpy as np

HERE = Path(__file__).parent
sys.path.insert(0, str(HERE.parent)); sys.path.insert(0, str(HERE))
import toolpaths, align_voice
FF = toolpaths.ffmpeg()
FPS = 30

ap = argparse.ArgumentParser()
ap.add_argument("--a", default=""); ap.add_argument("--b", default=""); ap.add_argument("--all", default=""); ap.add_argument("--ab", default="")
ARGS = ap.parse_args()
S = json.loads((HERE / "script.json").read_text(encoding="utf-8"))
CL = HERE / "clips"; CL.mkdir(exist_ok=True)
TRIM = "silenceremove=start_periods=1:start_threshold=-45dB:start_silence=0.02,areverse,silenceremove=start_periods=1:start_threshold=-45dB:start_silence=0.02,areverse"


def dur(path):
    r = subprocess.run([FF, "-hide_banner", "-i", str(path)], capture_output=True, text=True)
    m = re.search(r"Duration: (\d+):(\d+):([\d.]+)", r.stderr)
    return int(m.group(1)) * 3600 + int(m.group(2)) * 60 + float(m.group(3))


def silence_edges(mp3, n):
    """n-1 lambi chup (>= 1.2 s) mile to unke beech ke edges, warna None."""
    r = subprocess.run([FF, "-hide_banner", "-i", str(mp3), "-af", "silencedetect=noise=-42dB:d=0.3", "-f", "null", "-"], capture_output=True, text=True)
    total = dur(mp3)
    st = [float(x) for x in re.findall(r"silence_start: ([\d.]+)", r.stderr)]
    en = [float(x) for x in re.findall(r"silence_end: ([\d.]+)", r.stderr)]
    sil = [(a, b) for a, b in zip(st, en) if a > 0.2 and b < total - 0.15 and b - a >= 1.2]
    if len(sil) < n - 1:
        return None, total
    ranked = sorted(sil, key=lambda x: x[1] - x[0], reverse=True)
    cuts = sorted(ranked[: n - 1])
    print(f"  {Path(mp3).name}: {n} phrases, <break> chup se kaata (sabse chhota break {min(b - a for a, b in cuts):.2f}s)")
    return [0.0] + [(a + b) / 2 for a, b in cuts] + [total], total


def align_edges(mp3, idxs, lines):
    words = Path(mp3).with_suffix(".words.json")
    if not words.exists():
        print(f"  {Path(mp3).name}: chup nahi mili, Whisper se lines dhoondh raha hu (3-6 min)...", flush=True)
        subprocess.run([toolpaths.python(), "-u", str(HERE / "transcribe_words.py"), str(mp3), str(words)], check=True, env={**__import__("os").environ, "PYTHONIOENCODING": "utf-8", "PYTHONUTF8": "1"})
    cuts, rep = align_voice.align_lines(words, [lines[i] for i in idxs], mp3, FF)
    bad = [r for r in rep if r["tokens"] and r["aligned"] / r["tokens"] < 0.5]
    print(f"  {Path(mp3).name}: {len(idxs)} lines Whisper-alignment se kati; kam-match lines: {[r['line'] for r in bad] or 'koi nahi'}")
    for r in rep:
        cut = f", cut {r['cut']} s (level {r['cut_level']}{' <-- WARNING bolte hue shabd par' if r['cut_level'] > 0.2 else ''})" if "cut" in r else ""
        print(f"    line {r['line']:2d}: {r['aligned']}/{r['tokens']} words matched, {r['start']}-{r['end']} s{cut}")
    return [0.0] + cuts + [dur(mp3)], None


def make_clips(mp3, idxs, tag, lines):
    mp3 = Path(mp3)
    edges, _ = silence_edges(mp3, len(idxs))
    if edges is None:
        edges, _ = align_edges(mp3, idxs, lines)
    out = {}
    for k, gi in enumerate(idxs):
        wav = CL / f"{tag}{gi:02d}.wav"
        subprocess.run([FF, "-y", "-hide_banner", "-loglevel", "error", "-ss", f"{edges[k]:.3f}", "-t", f"{edges[k + 1] - edges[k]:.3f}", "-i", str(mp3), "-ar", "48000", "-ac", "1", "-af", TRIM, str(wav)], check=True)
        out[gi] = wav
    return out


def envelope(wav):
    """Clip ka mouth-level string: har 1/30 s ke liye '0'-'3' (RMS, phrase ke 90th percentile ke hisaab se)."""
    w = wave.open(str(wav)); sr = w.getframerate()
    x = np.frombuffer(w.readframes(w.getnframes()), dtype=np.int16).astype(np.float32) / 32768
    hop = sr // FPS; win = int(sr * 0.045)
    n = len(x) // hop + 1
    rms = np.array([np.sqrt((x[i * hop: i * hop + win] ** 2).mean()) if i * hop < len(x) else 0.0 for i in range(n)])
    r = rms / (np.percentile(rms, 90) + 1e-9)
    lv = np.where(r < 0.10, 0, np.where(r < 0.34, 1, np.where(r < 0.68, 2, 3)))
    sm = lv.copy()
    for i in range(1, len(lv) - 1):
        sm[i] = int(np.median(lv[i - 1: i + 2]))
    return "".join(str(int(v)) for v in sm)


flat = []
for sc in S["scenes"]:
    for ph in sc["phrases"]:
        flat.append({"scene": sc["id"], "spk": ph["spk"], "cap": ph["cap"], "hi": ph["hi"]})
lines = [f["hi"] for f in flat]
idxA = [i for i, f in enumerate(flat) if f["spk"] == "A"]; idxB = [i for i, f in enumerate(flat) if f["spk"] == "B"]

clips = {}
if ARGS.all:
    clips.update(make_clips(ARGS.all, list(range(len(flat))), "all", lines))
if ARGS.ab:   # ek MP3 me pehle Rohan ki sab lines (Block A), phir guide ki sab lines (Block B) - ek hi awaaz
    clips.update(make_clips(ARGS.ab, idxA + idxB, "ab", lines))
if ARGS.a:
    clips.update(make_clips(ARGS.a, idxA, "a", lines))
if ARGS.b:
    clips.update(make_clips(ARGS.b, idxB, "b", lines))
missing = [i for i in range(len(flat)) if i not in clips]
if missing:
    sys.exit(f"in lines ki awaaz nahi mili: {missing}. --all / --ab ya (--a aur --b) do")

t = 0.35
phrases, scenes = [], []
k = 0
for sc in S["scenes"]:
    first = None
    for ph in sc["phrases"]:
        d = dur(clips[k])
        if first is None:
            first = t
        phrases.append({"i": k, "scene": sc["id"], "spk": flat[k]["spk"], "cap": flat[k]["cap"], "start": round(t, 3), "dur": round(d, 3), "env": envelope(clips[k])})
        t += d + S["gap_in_scene"]
        k += 1
    end = t - S["gap_in_scene"]
    scenes.append({"id": sc["id"], "start": round(first, 3), "end": round(end, 3), "first_phrase": k - len(sc["phrases"]), "n": len(sc["phrases"])})
    t = end + S["gap_between_scenes"]
total = round(scenes[-1]["end"] + S["tail"], 3)
(HERE / "timeline.json").write_text(json.dumps({"phrases": phrases, "scenes": scenes, "total": total}, ensure_ascii=False), encoding="utf-8")

ins, filt, labs = [], [], []
for k, p in enumerate(phrases):
    ins += ["-i", str(clips[k])]
    filt.append(f"[{k}:a]adelay={int(p['start'] * 1000)}:all=1[a{k}]"); labs.append(f"[a{k}]")
fc = ";".join(filt) + ";" + "".join(labs) + f"amix=inputs={len(phrases)}:normalize=0:duration=longest,apad=whole_dur={total}[o]"
subprocess.run([FF, "-y", "-hide_banner", "-loglevel", "error"] + ins + ["-filter_complex", fc, "-map", "[o]", "-t", str(total), "-ar", "48000", "-ac", "1", str(HERE / "narration.wav")], check=True)
words = sum(len(f["hi"].split()) for f in flat)
print(f"phrases {len(phrases)}, words {words}, total {total} s, speech pace {round(words / sum(p['dur'] for p in phrases) * 60)} wpm")
for p in phrases:
    print(f"  {p['start']:6.2f}  {p['dur']:4.2f}s  [{p['spk']}] {p['cap'].replace('**', '')}")
