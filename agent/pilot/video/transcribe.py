# -*- coding: utf-8 -*-
"""input.mp4 ki speech ko faster-whisper se transcribe karo (word timestamps). Output: transcript.json
Usage: asr_venv python -I transcribe.py <model> [language]
"""
import json, sys, time
from pathlib import Path

HERE = Path(__file__).parent
MODEL = sys.argv[1] if len(sys.argv) > 1 else "medium"
LANG = sys.argv[2] if len(sys.argv) > 2 else None
ROOT = HERE.parent / "asr_models"
ROOT.mkdir(exist_ok=True)

sys.stdout.reconfigure(encoding='utf-8')
from faster_whisper import WhisperModel

t0 = time.time()
m = WhisperModel(MODEL, device="cpu", compute_type="int8", download_root=str(ROOT))
print("model loaded in %.0fs" % (time.time() - t0), flush=True)
segs, info = m.transcribe(str(HERE / "input.mp4"), language=LANG, beam_size=5, word_timestamps=True,
                          vad_filter=False, condition_on_previous_text=False)
print("language:", info.language, round(info.language_probability, 3), "| duration", round(info.duration, 2), flush=True)
out = []
for s in segs:
    words = [{"w": w.word.strip(), "s": round(w.start, 2), "e": round(w.end, 2), "p": round(w.probability, 2)} for w in (s.words or [])]
    out.append({"s": round(s.start, 2), "e": round(s.end, 2), "text": s.text.strip(), "words": words})
    print("[%5.1f-%5.1f] %s" % (s.start, s.end, s.text.strip()), flush=True)
(HERE / f"transcript_{MODEL}.json").write_text(json.dumps({"lang": info.language, "p": info.language_probability, "segments": out}, ensure_ascii=False, indent=1), encoding="utf-8")
print("done in %.0fs" % (time.time() - t0))
