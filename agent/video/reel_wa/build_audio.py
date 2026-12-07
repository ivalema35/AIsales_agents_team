# -*- coding: utf-8 -*-
"""Reel ki awaaz banata hai: har phrase ka alag neural-voice clip (edge-tts, free), end ki silence kaatta hai, har clip ki asli length naapta hai,
aur timeline.json + narration.wav likhta hai. Isi timeline se HTML ki animations awaaz ke saath sync hoti hain.
Chalane ka tareeka (edge_tts sirf wire_soldering venv me hai):  C:/Users/Administrator/Desktop/wire_soldering/venv/Scripts/python.exe build_audio.py
Voice badalni ho to script.json ka 'voice' badlo (hi-IN-SwaraNeural, gu-IN-NiranjanNeural, ...).
ElevenLabs / real voice: owner ek hi MP3 banata hai (elevenlabs_script_hi.txt, har phrase ke beech <break>); phir  python build_audio.py --mp3 voice.mp3  (kisi bhi python se)
ye MP3 ko sabse lambi chup (N-1) par kaatta hai, har phrase ki asli length se timeline.json + narration.wav banata hai. Phrase ginti script.json se match honi chahiye."""
import argparse, asyncio, json, re, subprocess, sys
from pathlib import Path

HERE = Path(__file__).parent
sys.path.insert(0, str(HERE.parent))
import toolpaths
FF = toolpaths.ffmpeg()

ap = argparse.ArgumentParser(); ap.add_argument("--mp3", default="")
ARGS = ap.parse_args()
S = json.loads((HERE / "script.json").read_text(encoding="utf-8"))
CL = HERE / "clips"; CL.mkdir(exist_ok=True)


def dur(path):
    r = subprocess.run([FF, "-hide_banner", "-i", str(path)], capture_output=True, text=True)
    m = re.search(r"Duration: (\d+):(\d+):([\d.]+)", r.stderr)
    return int(m.group(1)) * 3600 + int(m.group(2)) * 60 + float(m.group(3))


def slice_mp3(mp3, n):
    """Ek lambi voice MP3 ko n phrase-clips me kaatta hai: n-1 sabse lambi chup = phrase breaks (jaise build_timeline.py)."""
    r = subprocess.run([FF, "-hide_banner", "-i", mp3, "-af", "silencedetect=noise=-42dB:d=0.3", "-f", "null", "-"], capture_output=True, text=True)
    total = dur(mp3)
    st = [float(x) for x in re.findall(r"silence_start: ([\d.]+)", r.stderr)]
    en = [float(x) for x in re.findall(r"silence_end: ([\d.]+)", r.stderr)]
    sil = [(a, b) for a, b in zip(st, en) if a > 0.2 and b < total - 0.15]
    if len(sil) < n - 1:
        sys.exit(f"MP3 me sirf {len(sil)} lambi chup mili, {n - 1} chahiye (phrase ginti {n}). elevenlabs_script_hi.txt ke <break> tags check karo: {sil}")
    cuts = sorted(sorted(sil, key=lambda x: x[1] - x[0], reverse=True)[: n - 1])
    edges = [0.0] + [(a + b) / 2 for a, b in cuts] + [total]
    for k in range(n):
        subprocess.run([FF, "-y", "-hide_banner", "-loglevel", "error", "-ss", f"{edges[k]:.3f}", "-t", f"{edges[k + 1] - edges[k]:.3f}", "-i", mp3, "-ar", "48000", "-ac", "1",
                        "-af", "silenceremove=start_periods=1:start_threshold=-45dB:start_silence=0.02,areverse,silenceremove=start_periods=1:start_threshold=-45dB:start_silence=0.02,areverse",
                        str(CL / f"p{k:02d}.wav")], check=True)
    print("MP3 se", n, "phrase kate; sabse chhoti chup bachi hui (break) =", round(min(b - a for a, b in cuts), 2), "s")


async def tts(text, out):
    import edge_tts
    await edge_tts.Communicate(text, S["voice"], rate=S["rate"]).save(str(out))


async def main():
    flat = []
    for si, sc in enumerate(S["scenes"]):
        for pi, text in enumerate(sc["phrases"]):
            flat.append((si, pi, text))
    if ARGS.mp3:
        slice_mp3(ARGS.mp3, len(flat))
    for k, (si, pi, text) in enumerate([] if ARGS.mp3 else flat):
        mp3 = CL / f"p{k:02d}.mp3"
        await tts(text, mp3)
        wav = CL / f"p{k:02d}.wav"
        # shuru aur ant ki chup kaato (TTS 0.1-0.3 s extra chhodta hai), 48 kHz mono
        subprocess.run([FF, "-y", "-hide_banner", "-loglevel", "error", "-i", str(mp3), "-ar", "48000", "-ac", "1",
                        "-af", "silenceremove=start_periods=1:start_threshold=-45dB:start_silence=0.02,areverse,silenceremove=start_periods=1:start_threshold=-45dB:start_silence=0.02,areverse",
                        str(wav)], check=True)
    # timeline: phrase starts
    t = 0.25
    phrases, scenes = [], []
    k = 0
    for si, sc in enumerate(S["scenes"]):
        first = None
        for pi, text in enumerate(sc["phrases"]):
            d = dur(CL / f"p{k:02d}.wav")
            if first is None:
                first = t
            phrases.append({"i": k, "scene": sc["id"], "text": text, "start": round(t, 3), "dur": round(d, 3)})
            t += d + S["gap_in_scene"]
            k += 1
        end = t - S["gap_in_scene"]
        scenes.append({"id": sc["id"], "start": round(first, 3), "end": round(end, 3), "first_phrase": phrases[-len(sc["phrases"])]["i"], "n": len(sc["phrases"])})
        t = end + S["gap_between_scenes"]
    total = round(scenes[-1]["end"] + S["tail"], 3)
    (HERE / "timeline.json").write_text(json.dumps({"phrases": phrases, "scenes": scenes, "total": total}, ensure_ascii=False, indent=1), encoding="utf-8")
    # narration.wav: har phrase apne start time par (adelay), baaki chup
    ins, filt, labs = [], [], []
    for k, p in enumerate(phrases):
        ins += ["-i", str(CL / f"p{k:02d}.wav")]
        ms = int(p["start"] * 1000)
        filt.append(f"[{k}:a]adelay={ms}:all=1[a{k}]"); labs.append(f"[a{k}]")
    fc = ";".join(filt) + ";" + "".join(labs) + f"amix=inputs={len(phrases)}:normalize=0:duration=longest,apad=whole_dur={total}[o]"
    subprocess.run([FF, "-y", "-hide_banner", "-loglevel", "error"] + ins + ["-filter_complex", fc, "-map", "[o]", "-t", str(total), "-ar", "48000", "-ac", "1", str(HERE / "narration.wav")], check=True)
    words = sum(len(p["text"].split()) for p in phrases)
    print(f"phrases {len(phrases)}, words {words}, total {total} s, speech pace {round(words / sum(p['dur'] for p in phrases) * 60)} wpm")
    for p in phrases:
        print(f"  {p['start']:6.2f}  {p['dur']:4.2f}s  {p['text']}")

asyncio.run(main())
