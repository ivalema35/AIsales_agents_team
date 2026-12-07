# -*- coding: utf-8 -*-
"""Jab owner ka ElevenLabs MP3 bina <break> chup ke ek hi take me aata hai, tab har script line kahan shuru hoti hai yeh Whisper ke word-times se nikalta hai.
Kaise: (1) script ke tokens aur Whisper ke tokens ko ek 'consonant skeleton' me badalte hain (Devanagari / Latin dono ek jaise: Coating = कोटिंग = ktng),
(2) Needleman-Wunsch alignment se har script word ko Whisper ke word se jodte hain, (3) har line ke pehle aur aakhri jude word se line ka (start, end) milta hai,
(4) do lines ke beech ki sabse shaant jagah (RMS minimum) par MP3 kaatne ka point chunte hain.
build_audio.py isse use karta hai; akele chalane par alignment report print karta hai:
  C:/ivtools/venv/Scripts/python.exe align_voice.py incoming_voice/words.json incoming_voice/monika_v4.mp3 [0,1,2,...]  (line indices; default sab)"""
import json, re, subprocess, sys, wave
from difflib import SequenceMatcher
from pathlib import Path

import numpy as np

HERE = Path(__file__).parent
sys.path.insert(0, str(HERE.parent))
import toolpaths

CONS = {'क': 'k', 'ख': 'kh', 'ग': 'g', 'घ': 'gh', 'ङ': 'n', 'च': 'ch', 'छ': 'chh', 'ज': 'j', 'झ': 'jh', 'ञ': 'n', 'ट': 't', 'ठ': 'th', 'ड': 'd', 'ढ': 'dh', 'ण': 'n',
        'त': 't', 'थ': 'th', 'द': 'd', 'ध': 'dh', 'न': 'n', 'प': 'p', 'फ': 'f', 'ब': 'b', 'भ': 'bh', 'म': 'm', 'य': 'y', 'र': 'r', 'ल': 'l', 'व': 'v', 'श': 'sh', 'ष': 'sh',
        'स': 's', 'ह': 'h', 'ळ': 'l', 'ं': 'n', 'ँ': 'n', 'ः': 'h'}
VOWELS_DEV = set('अआइईउऊएऐओऔऋऑािीुूेैोौृॉॅ़्')


def skeleton(tok):
    """Token ka consonant skeleton (Devanagari aur Latin dono ke liye same alphabet)."""
    s = ''.join(CONS.get(ch, ' ' if ch in VOWELS_DEV else ch) for ch in tok.lower())
    s = re.sub(r'[^a-z ]', '', s).replace(' ', '')
    for a, b in (('chh', 'c'), ('ch', 'c'), ('ph', 'f'), ('kh', 'k'), ('gh', 'g'), ('sh', 's'), ('th', 't'), ('dh', 'd'), ('bh', 'b'), ('jh', 'j')):
        s = s.replace(a, b)
    s = s.replace('w', 'v').replace('q', 'k').replace('c', 'k').replace('x', 'ks').replace('z', 'j')
    s = re.sub(r'[aeiouy]', '', s)
    return re.sub(r'(.)\1+', r'\1', s)


def norm_tokens(text):
    toks = []
    for t in re.split(r'\s+', text.strip()):
        t = re.sub(r'[\s"“”‘’\'.,?!—–…:;()\[\]-]+', '', t)
        if t:
            toks.append(t)
    return toks


def sim(a, b):
    if not a or not b:
        return 0.3
    return SequenceMatcher(None, a, b).ratio()


def nw_align(S, R):
    """S, R = skeleton lists. Return map_s[i] = j ya None."""
    n, m = len(S), len(R); GAP = -0.7
    sc = np.zeros((n + 1, m + 1)); bt = np.zeros((n + 1, m + 1), dtype=np.int8)
    sc[:, 0] = np.arange(n + 1) * GAP; sc[0, :] = np.arange(m + 1) * GAP; bt[1:, 0] = 1; bt[0, 1:] = 2
    simm = np.array([[3 * (sim(S[i], R[j]) - 0.5) for j in range(m)] for i in range(n)])
    for i in range(1, n + 1):
        for j in range(1, m + 1):
            d = sc[i - 1, j - 1] + simm[i - 1, j - 1]; u = sc[i - 1, j] + GAP; l = sc[i, j - 1] + GAP
            best = max(d, u, l); sc[i, j] = best; bt[i, j] = 0 if best == d else (1 if best == u else 2)
    out = [None] * n; i, j = n, m
    while i > 0 or j > 0:
        if i > 0 and j > 0 and bt[i, j] == 0:
            out[i - 1] = j - 1 if simm[i - 1, j - 1] > 0 else None; i -= 1; j -= 1
        elif i > 0 and (j == 0 or bt[i, j] == 1):
            i -= 1
        else:
            j -= 1
    return out, simm


def rms_curve(mp3, ff, hop=0.01):
    tmp = HERE / "clips" / "_align_tmp.wav"; tmp.parent.mkdir(exist_ok=True)
    subprocess.run([ff, "-y", "-hide_banner", "-loglevel", "error", "-i", str(mp3), "-ac", "1", "-ar", "16000", str(tmp)], check=True)
    w = wave.open(str(tmp)); sr = w.getframerate()
    x = np.frombuffer(w.readframes(w.getnframes()), dtype=np.int16).astype(np.float32) / 32768
    h = int(sr * hop); n = len(x) // h
    return np.sqrt((x[: n * h].reshape(n, h) ** 2).mean(axis=1)), hop


def align_lines(words_json, lines, mp3, ff):
    """lines = script text (har phrase ka 'hi'). Return: cuts (len(lines)-1 seconds), report."""
    W = json.loads(Path(words_json).read_text(encoding="utf-8"))["words"]
    R_tok = [re.sub(r'[\s"“”‘’\'.,?!—–…:;()\[\]-]+', '', w["w"]) for w in W]
    keep = [k for k, t in enumerate(R_tok) if t]
    R = [skeleton(R_tok[k]) for k in keep]
    S, line_of = [], []
    for li, line in enumerate(lines):
        for t in norm_tokens(line):
            S.append(skeleton(t)); line_of.append(li)
    mp, simm = nw_align(S, R)
    starts, ends, good = [None] * len(lines), [None] * len(lines), [0] * len(lines)
    cnt = [0] * len(lines)
    for i, j in enumerate(mp):
        li = line_of[i]; cnt[li] += 1
        if j is None or simm[i, j] < 0.15:
            continue
        w = W[keep[j]]; good[li] += 1
        starts[li] = w["s"] if starts[li] is None else min(starts[li], w["s"]); ends[li] = w["e"] if ends[li] is None else max(ends[li], w["e"])
    rep = []
    for li in range(len(lines)):
        rep.append({"line": li, "tokens": cnt[li], "aligned": good[li], "start": starts[li], "end": ends[li]})
    for li in range(len(lines)):          # jis line ka koi word nahi mila, use padosi lines ke beech me rakho
        if starts[li] is None:
            prev = next((ends[k] for k in range(li - 1, -1, -1) if ends[k] is not None), 0.0)
            nxt = next((starts[k] for k in range(li + 1, len(lines)) if starts[k] is not None), prev + 1.0)
            starts[li] = prev + 0.05; ends[li] = max(starts[li] + 0.3, (prev + nxt) / 2)
    env, hop = rms_curve(mp3, ff)
    cuts = []
    for li in range(len(lines) - 1):
        lo, hi = ends[li], starts[li + 1]
        c = (lo + hi) / 2 if hi >= lo else (lo + hi) / 2
        a, b = int(max(0, (min(lo, hi) - 0.35)) / hop), int((max(lo, hi) + 0.35) / hop)
        seg = env[a:b]
        if len(seg) > 12:
            k = np.convolve(seg, np.ones(8) / 8, mode="same"); k[:4] = k[-4:] = 9
            c = (a + int(np.argmin(k))) * hop
        cuts.append(round(float(c), 3))
    # har cut ki jagah awaaz kitni dheemi hai (speech ke 75th percentile ke mukable): > 0.2 matlab cut bolte hue shabd par ho sakta hai
    ref = float(np.percentile(env, 75)) + 1e-9
    for li, c in enumerate(cuts):
        k = int(c / hop); rep[li]["cut"] = c; rep[li]["cut_level"] = round(float(env[max(0, k - 3): k + 4].mean() / ref), 3)
    return cuts, rep


if __name__ == "__main__":
    words_json, mp3 = sys.argv[1], sys.argv[2]
    S = json.loads((HERE / "script.json").read_text(encoding="utf-8"))
    all_lines = [ph["hi"] for sc in S["scenes"] for ph in sc["phrases"]]
    idx = [int(x) for x in sys.argv[3].split(",")] if len(sys.argv) > 3 else list(range(len(all_lines)))
    cuts, rep = align_lines(words_json, [all_lines[i] for i in idx], mp3, toolpaths.ffmpeg())
    print("cuts:", cuts)
    for r in rep:
        print(r)
