# -*- coding: utf-8 -*-
"""PLACEHOLDER awaazein (free edge-tts Hindi neural voices) - sirf layout / timing test ke liye, jab tak owner ke ElevenLabs MP3 nahi aate.
Har phrase alag bolta hai aur 2.0 s chup ke saath ek MP3 me jud jaata hai (bilkul ElevenLabs <break> wale MP3 jaisa), taaki build_audio.py ka asli raasta test ho.
Chalane ka tareeka (edge_tts sirf wire_soldering venv me hai):
  C:/Users/Administrator/Desktop/wire_soldering/venv/Scripts/python.exe make_test_voices.py
Output: test_audio/voice_a_test.mp3 (Madhur, male), test_audio/voice_b_test.mp3 (Swara, female)."""
import asyncio, json, subprocess, sys
from pathlib import Path

HERE = Path(__file__).parent
sys.path.insert(0, str(HERE.parent))
import toolpaths
FF = toolpaths.ffmpeg()
S = json.loads((HERE / "script.json").read_text(encoding="utf-8"))
OUT = HERE / "test_audio"; OUT.mkdir(exist_ok=True)
VOICE = {"A": "hi-IN-MadhurNeural", "B": "hi-IN-SwaraNeural"}
RATE = {"A": "+6%", "B": "+8%"}


async def main():
    import edge_tts
    lines = {"A": [], "B": []}
    for sc in S["scenes"]:
        for ph in sc["phrases"]:
            lines[ph["spk"]].append(ph["hi"])
    for spk, texts in lines.items():
        parts = []
        for i, text in enumerate(texts):
            mp3 = OUT / f"{spk}{i:02d}.mp3"
            await edge_tts.Communicate(text, VOICE[spk], rate=RATE[spk]).save(str(mp3))
            parts.append(mp3)
        ins, fc, labs = [], [], []
        for i, pth in enumerate(parts):
            ins += ["-i", str(pth)]
            fc.append(f"[{i}:a]aresample=44100,aformat=channel_layouts=mono[x{i}]")
            labs.append(f"[x{i}]")
            if i < len(parts) - 1:
                fc.append(f"anullsrc=r=44100:cl=mono,atrim=0:2.0[s{i}]"); labs.append(f"[s{i}]")
        f = ";".join(fc) + ";" + "".join(labs) + f"concat=n={len(labs)}:v=0:a=1[o]"
        out = OUT / f"voice_{spk.lower()}_test.mp3"
        subprocess.run([FF, "-y", "-hide_banner", "-loglevel", "error"] + ins + ["-filter_complex", f, "-map", "[o]", str(out)], check=True)
        print(spk, len(parts), "phrases ->", out)

asyncio.run(main())
