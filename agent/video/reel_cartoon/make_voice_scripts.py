# -*- coding: utf-8 -*-
"""script.json se ElevenLabs me paste karne wali text files banata hai (har phrase ke beech <break>), taaki build_audio.py MP3 ko sahi jagah kaat sake.
  voice_A_male_rohan.txt        -> Rohan (studio owner) ki lines  -> ElevenLabs me ek MP3  -> voice_a.mp3
  voice_B_female_guide.txt      -> guide ki lines                 -> ElevenLabs me ek MP3  -> voice_b.mp3
  voice_ALL_single_voice.txt    -> agar poori video ek hi awaaz me chahiye (sab lines order me) -> voice_all.mp3
  OWNER_SCRIPT.txt              -> upar ke teeno + screen captions + steps, owner ke padhne ke liye
Chalane ka tareeka:  python make_voice_scripts.py   (kisi bhi python se)"""
import json
from pathlib import Path

HERE = Path(__file__).parent
S = json.loads((HERE / "script.json").read_text(encoding="utf-8"))
BR = '<break time="2.0s" />'

flat = []
for sc in S["scenes"]:
    for ph in sc["phrases"]:
        flat.append((sc["id"], ph))


def block(spk=None):
    lines = [ph["hi"] for _, ph in flat if spk is None or ph["spk"] == spk]
    return ("\n" + BR + "\n").join(lines) + "\n"


files = {
    "voice_A_male_rohan.txt": block("A"),
    "voice_B_female_guide.txt": block("B"),
    "voice_ALL_single_voice.txt": block(None),
}
for name, text in files.items():
    (HERE / name).write_text(text, encoding="utf-8")

nA = sum(1 for _, p in flat if p["spk"] == "A")
nB = sum(1 for _, p in flat if p["spk"] == "B")
words = sum(len(p["hi"].split()) for _, p in flat)
cap = "\n".join("%2d. [%s] %s" % (i + 1, p["spk"], p["cap"].replace("**", "")) for i, (_, p) in enumerate(flat))

owner = f"""IV INFOTECH - DETAILING STUDIO VIDEO (2 characters, FeedSavy-style) - VOICE SCRIPT
==========================================================================================
{len(flat)} lines, about {words} words, video about 55-60 seconds.  Rohan = studio owner ({nA} lines, MALE voice).  Guide = IV Infotech ({nB} lines, FEMALE voice).

KYA KARNA HAI (10 minute)
 1. ElevenLabs me model: Multilingual v2 (<break> tags isi me chalte hain). Language Hindi. Pehle jaisa expressive voice (tumne 'Bunty' use kiya tha, speed 1.05).
 2. BLOCK A (neeche) ko MALE voice se generate karo  ->  MP3 ka naam  voice_a.mp3
 3. BLOCK B (neeche) ko FEMALE voice se generate karo ->  MP3 ka naam  voice_b.mp3
 4. Dono MP3 is folder me daal do:  C:\\Users\\Administrator\\Desktop\\AISales_agent_team\\agent\\video\\reel_cartoon\\   (ya bas bata do kahan rakhe hain)
 5. Main khud dono ko order me jod ke video render kar dunga.
 RULES: lines mat badalna / mat jodna / mat hatana, aur <break> tags waise hi rehne dena (wahi lines ko alag karte hain).
        Agar sirf EK hi awaaz chahiye to BLOCK C (poori script, ek hi MP3 -> voice_all.mp3) use karo.
        Delivery: Rohan thoda thaka / jhunjhlaya hua (lines 1-3), baad me khush (wah!) aur shak wala (website...). Guide friendly, saaf, thodi tez.
        Agar 'IV' galat bole to 'आई वी' (jo pehle se likha hai) waise hi rehne do; 'PPF' ko 'पी पी एफ' bhi likh sakte ho.

==========================================================================================
BLOCK A  - ROHAN (MALE) -> voice_a.mp3
==========================================================================================
{files["voice_A_male_rohan.txt"]}
==========================================================================================
BLOCK B  - GUIDE (FEMALE) -> voice_b.mp3
==========================================================================================
{files["voice_B_female_guide.txt"]}
==========================================================================================
BLOCK C  - SIRF AGAR EK HI AWAAZ (sab lines order me) -> voice_all.mp3
==========================================================================================
{files["voice_ALL_single_voice.txt"]}
==========================================================================================
SCREEN PAR BUBBLE CAPTIONS (Roman Hinglish, reference ki tarah; yeh main lagaunga, tumhe kuch nahi karna)
==========================================================================================
{cap}

Copy rules follow hue: koi price, guarantee, free, instant, every/har nahi. Screens par 'Example' chip aur 'AI voice' note lagega. Kuch bhi bheja nahi jaata jab tak tum dekh ke OK na do.
"""
(HERE / "OWNER_SCRIPT.txt").write_text(owner, encoding="utf-8")
print("lines", len(flat), "| A", nA, "| B", nB, "| words", words)
for name in list(files) + ["OWNER_SCRIPT.txt"]:
    print(" ->", name)
