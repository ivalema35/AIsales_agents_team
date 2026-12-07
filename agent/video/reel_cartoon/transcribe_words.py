# -*- coding: utf-8 -*-
"""Owner ke ElevenLabs MP3 ka word-level Hindi transcript (faster-whisper medium, C:/ivtools/asr_models) -> JSON.
Jab MP3 me <break> chup nahi hai (poori script ek saath bol di gayi), tab align_voice.py is transcript se har phrase ki shuruaat dhundta hai.
  C:/ivtools/venv/Scripts/python.exe -u transcribe_words.py incoming_voice/monika_v4.mp3 incoming_voice/words.json"""
import json, os, sys
from pathlib import Path

HERE = Path(__file__).parent
sys.path.insert(0, str(HERE.parent))
import toolpaths
HF = toolpaths.hf_home()
os.environ["HF_HOME"] = HF; os.environ["HF_HUB_OFFLINE"] = "1"
from faster_whisper import WhisperModel

audio, out = sys.argv[1], sys.argv[2]
prompt = "रोहन, Coating, PPF, rate, photos, WhatsApp, Google, profile, reviews, booking, package, enquiry, website, setup, page, chat, IV Infotech."
model = WhisperModel("medium", device="cpu", compute_type="int8", download_root=HF)
segments, info = model.transcribe(audio, language="hi", word_timestamps=True, vad_filter=False, beam_size=5, condition_on_previous_text=False, initial_prompt=prompt)
words, text = [], []
for seg in segments:
    text.append(seg.text.strip())
    print("[%5.1f-%5.1f] %s" % (seg.start, seg.end, seg.text.strip()), flush=True)
    for w in seg.words:
        words.append({"w": w.word.strip(), "s": round(w.start, 3), "e": round(w.end, 3)})
Path(out).write_text(json.dumps({"duration": round(info.duration, 2), "text": " ".join(text), "words": words}, ensure_ascii=False, indent=1), encoding="utf-8")
print("DONE", len(words), "words,", round(info.duration, 1), "s")
