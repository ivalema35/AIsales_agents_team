"""Step 4: scene stills -> short animated clips (seedance-2-mini, image-to-video, 480p, no audio), parallel.
Usage: python kie_videos.py 2:6 3:5 4:6 ...   (scene:seconds)
Pehle estimate (3.8 credits/sec) + CAP check; phir tasks; phir actual balance diff.
"""
import base64, json, sys
from pathlib import Path
import urllib.request
import kie_lib as K

HERE = Path(__file__).parent
OUT = HERE / "dist" / "kie"
RATE = 3.8   # test se nikla: 15.2 credits / 4 s @480p

STYLE_TAIL = " Keep the exact flat-vector storybook illustration style and the same characters and objects. Smooth natural motion. No new objects, no text, no letters."
MOTION = {
    1: "His thumb scrolls the phone, the green phone glow flickers softly on his face, curtains sway slightly, city window lights twinkle, slow gentle camera push-in.",
    2: "Patel ji nervously scrolls his phone, sighs and rubs his forehead, the desk lamp glows softly, dusk light in the window shifts slightly, slow gentle camera push-in.",
    3: "Rahul sighs and shakes his head slowly while looking at the phone, steam rises from the tea, soft morning light shifts across the wall, slow gentle camera push-in.",
    4: "IV the robot floats up and down and waves its arm cheerfully with small sparkles of light around it, Patel ji and Rahul smile and nod, slow gentle camera push-in.",
    5: "Rahul smiles widely and gives a small happy nod while looking at the phone, sunlight flickers through the curtains, slow gentle camera push-in.",
    6: "Patel ji types briefly on the laptop, then looks up smiling confidently and nods, daylight drifts softly, slow gentle camera push-in.",
    7: "Patel ji, IV and Rahul cheer happily and clap, IV bobs up and down, slow gentle camera push-in towards the building model.",
    8: "IV waves and bobs gently, Patel ji smiles warmly and gives a small thumbs-up, the apartment windows twinkle, slow gentle camera push-in.",
}


def upload(path, name):
    data = "data:image/jpeg;base64," + base64.b64encode(Path(path).read_bytes()).decode()
    req = urllib.request.Request("https://kieai.redpandaai.co/api/file-base64-upload",
                                 data=json.dumps({"base64Data": data, "uploadPath": "images", "fileName": name}).encode(), method="POST",
                                 headers={"Authorization": "Bearer " + K._key(), "Content-Type": "application/json", "User-Agent": "iv-kie/1"})
    with urllib.request.urlopen(req, timeout=120) as r:
        j = json.loads(r.read().decode())
    assert j.get("success") or j.get("code") == 200, K._scrub(json.dumps(j))[:300]
    return j["data"]["downloadUrl"]


jobs = [(int(a.split(":")[0]), int(a.split(":")[1])) for a in sys.argv[1:]]
est = sum(d for _, d in jobs) * RATE
b0, sp = K.mark("before videos " + str(jobs))
print("balance", b0, "| spent so far", sp, "| estimate for this batch", round(est, 1))
if (sp or 0) + est > K.CAP:
    sys.exit("ABORT: estimate would exceed CAP %s" % K.CAP)

tasks = {}
for n, d in jobs:
    url = upload(OUT / f"s{n}.jpg", f"s{n}_{b0}.jpg")
    inp = {"prompt": MOTION[n] + STYLE_TAIL, "first_frame_url": url, "generate_audio": False,
           "resolution": "480p", "aspect_ratio": "9:16", "duration": d}
    tasks[n] = K.create("bytedance/seedance-2-mini", inp)
    print("scene", n, d, "s task", tasks[n])
for n, tid in tasks.items():
    if not tid:
        continue
    r = K.wait(tid, every=8, max_s=1200)
    us = K.urls(r)
    print("scene", n, r.get("state"), "credits", r.get("creditsConsumed"), r.get("failMsg") or "")
    if us:
        K.download(us[0], OUT / f"v{n}.mp4")
b1, sp = K.mark("after videos")
print("balance:", b1, "| total spent:", sp)
