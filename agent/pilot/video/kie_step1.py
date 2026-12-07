"""Step 1: character reference sheet (Rahul, Patel ji, IV) -> upload -> ek test still (S1) with nano-banana-2-lite. Credits ka diff print karta hai."""
import base64, json, sys, time
from pathlib import Path
from playwright.sync_api import sync_playwright

import story_build as sb
import kie_lib as K

HERE = Path(__file__).parent
OUT = HERE / "dist" / "kie"
OUT.mkdir(parents=True, exist_ok=True)

# --- 1. character sheet (koi text nahi: AI text copy kar deta hai)
sheet = ('<!doctype html><meta charset="utf-8"><style>body{margin:0;background:#F6F4EF;display:flex;align-items:flex-end;justify-content:space-around;width:1200px;height:520px;padding:0 20px;box-sizing:border-box}</style><body>'
         + sb.rahul("neutral", False, w=330) + sb.patel("neutral", False, w=330) + sb.iv("happy", False, 300) + '</body>')
(OUT / "charsheet.html").write_text(sheet, encoding="utf-8")
with sync_playwright() as p:
    b = p.chromium.launch(channel="chrome")
    pg = b.new_page(viewport={"width": 1200, "height": 520})
    pg.goto((OUT / "charsheet.html").as_uri())
    pg.screenshot(path=str(OUT / "charsheet.png"))
    b.close()
print("charsheet.png ready")


def upload(path, name):
    data = "data:image/png;base64," + base64.b64encode(Path(path).read_bytes()).decode()
    import urllib.request
    req = urllib.request.Request("https://kieai.redpandaai.co/api/file-base64-upload",
                                 data=json.dumps({"base64Data": data, "uploadPath": "images", "fileName": name}).encode(), method="POST",
                                 headers={"Authorization": "Bearer " + K._key(), "Content-Type": "application/json", "User-Agent": "iv-kie/1"})
    with urllib.request.urlopen(req, timeout=120) as r:
        j = json.loads(r.read().decode())
    assert j.get("success") or j.get("code") == 200, K._scrub(json.dumps(j))[:300]
    return j["data"]["downloadUrl"]


b0, _ = K.mark("before step1")
url = upload(OUT / "charsheet.png", "iv_charsheet.png")
(OUT / "charsheet_url.txt").write_text(url)
print("uploaded:", url)
b1, sp = K.mark("after upload")
print("upload cost:", b0 - b1 if b0 is not None and b1 is not None else None)

STYLE = ("Warm modern flat-vector storybook illustration, clean shapes, soft gradients, gentle cinematic lighting, "
         "Indian middle-class urban setting in Surat, Gujarat. Absolutely no text, no letters, no logos, no watermarks anywhere in the image. "
         "Vertical 9:16 composition. Keep the lower 22% of the frame calm and uncluttered (a caption bar will cover it).")
PROMPT = ("Use the attached character sheet for the exact look of the characters: the young man (black hair, blue shirt) is Rahul, a home buyer. "
          "Scene: late at night in a cosy apartment living room in Surat, Rahul sits on a sofa and looks at his smartphone; the phone's green glow lights his face; "
          "through the window behind him are city lights and a crescent moon. Dark navy and teal night palette. Leave the top-right corner area fairly empty. " + STYLE)
tid = K.create("nano-banana-2-lite", {"prompt": PROMPT, "image_urls": [url], "aspect_ratio": "9:16"})
print("task:", tid)
d = K.wait(tid)
print("state:", d.get("state"), "| credits consumed field:", d.get("creditsConsumed"), "| failMsg:", d.get("failMsg"))
us = K.urls(d)
if us:
    K.download(us[0], OUT / "test_s1.jpg")
    print("saved test_s1.jpg")
b2, sp = K.mark("after test still")
print("balance:", b2, "| total spent:", sp)
