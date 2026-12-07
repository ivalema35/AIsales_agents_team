"""Step 2: ek chhota video test (Seedance 2 Mini, image-to-video, 4 s, 480p, no audio). Asli credit cost nikalne ke liye."""
import base64, json, sys
from pathlib import Path
import urllib.request
import kie_lib as K

HERE = Path(__file__).parent
OUT = HERE / "dist" / "kie"


def upload(path, name, mime="image/jpeg"):
    data = f"data:{mime};base64," + base64.b64encode(Path(path).read_bytes()).decode()
    req = urllib.request.Request("https://kieai.redpandaai.co/api/file-base64-upload",
                                 data=json.dumps({"base64Data": data, "uploadPath": "images", "fileName": name}).encode(), method="POST",
                                 headers={"Authorization": "Bearer " + K._key(), "Content-Type": "application/json", "User-Agent": "iv-kie/1"})
    with urllib.request.urlopen(req, timeout=120) as r:
        j = json.loads(r.read().decode())
    assert j.get("success") or j.get("code") == 200, K._scrub(json.dumps(j))[:300]
    return j["data"]["downloadUrl"]


model, res, dur = sys.argv[1], sys.argv[2], int(sys.argv[3])
src = sys.argv[4]
b0, _ = K.mark("before video test " + model + " " + res + " " + str(dur) + "s")
url = upload(src, Path(src).stem + "_v.jpg")
prompt = ("Subtle cinematic animation of this exact illustration, keep the flat vector storybook style and the same character: "
          "his thumb scrolls the phone, the green phone glow flickers softly on his face, curtains sway slightly, city window lights twinkle, "
          "slow gentle camera push-in. No new objects, no text.")
inp = {"prompt": prompt, "first_frame_url": url, "generate_audio": False, "resolution": res, "aspect_ratio": "9:16", "duration": dur}
tid = K.create(model, inp)
print("task:", tid)
if tid:
    d = K.wait(tid, every=8, max_s=900)
    print("state:", d.get("state"), "| creditsConsumed:", d.get("creditsConsumed"), "| fail:", d.get("failMsg"))
    us = K.urls(d)
    if us:
        K.download(us[0], OUT / ("vtest_" + model.split("/")[-1] + "_" + res + "_" + str(dur) + "s.mp4"))
        print("saved video")
b1, sp = K.mark("after video test")
print("balance:", b1, "| this test cost:", None if (b0 is None or b1 is None) else round(b0 - b1, 2), "| total spent:", sp)
