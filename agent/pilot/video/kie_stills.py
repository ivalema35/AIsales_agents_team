"""Step 3: scenes ki stills (nano-banana-2-lite, ~4 credits each) charsheet reference ke saath, parallel tasks.
Usage: python kie_stills.py 2 3 4 ...   (scene numbers)
"""
import sys
from pathlib import Path
import kie_lib as K

HERE = Path(__file__).parent
OUT = HERE / "dist" / "kie"
SHEET = (OUT / "charsheet_url.txt").read_text().strip()

CHARS = ("Use the attached character sheet for the exact look of the recurring characters and keep their faces, hair and outfits consistent: "
         "the young man with black hair and blue shirt is Rahul (a home buyer); the older man with grey hair, round glasses, grey moustache, cream shirt and navy vest is Patel ji (a builder); "
         "the rounded blue robot with a dark visor face, cyan smiling eyes, an orange antenna ball and a white 'iv' badge on its chest is IV (a friendly helper mascot). "
         "Only include the characters named in the scene, no extra people. ")
STYLE = ("Warm modern flat-vector storybook illustration, clean shapes, soft gradients, gentle cinematic lighting, Indian middle-class urban setting in Surat, Gujarat. "
         "Absolutely no text, no letters, no numbers, no logos, no watermarks anywhere in the image. Vertical 9:16 composition. "
         "The illustration is full-bleed and fills the entire frame edge to edge: no borders, no frames, no inset pictures, no blank bars, no empty white panels, no letterboxing; the floor, furniture and background continue naturally to the bottom edge. ")

SCENES = {
    2: "Scene: evening in a builder's site office. Patel ji sits at his desk holding a smartphone and looks stressed and overwhelmed. Papers pile on the desk and a small architectural model of a residential tower stands on it. "
       "Only Patel ji is in the picture, no robot and no other person. Patel ji sits in the lower-middle of the frame; above him is a softly blurred office wall with a window. Warm dusk palette with navy and teal.",
    3: "Scene: early morning, bright but cold light. Rahul sits at a small table by a window at home and looks disappointed and let-down while looking at his smartphone; an untouched cup of tea beside him. "
       "The scene fills the whole frame edge to edge as a full-bleed interior: Rahul in the left-centre, a large window with soft morning light, plain calm wall on the right side. Only Rahul, no other person. Cool grey-blue palette.",
    4: "Scene: bright, hopeful moment in a modern sunlit office lobby with pastel colours. IV the robot mascot floats in the upper part of the frame (between 8% and 33% of the height) waving cheerfully. "
       "Patel ji and Rahul stand side by side below, smiling, in the lower-middle part (between 52% and 78% of the height). The background is one continuous bright glass-and-pastel lobby with no blank bands.",
    5: "Scene: the same apartment living room as a cosy night-time scene but now bright morning daylight. Rahul sits on the sofa looking at his smartphone and smiling happily, delighted. "
       "Only Rahul is in the picture, alone in the room, no robot and no other person. Rahul sits in the left-centre; the upper-right area is a calm sunlit window. Fresh warm, sunny palette.",
    6: "Scene: bright daytime in Patel ji's site office. Patel ji sits at a tidy desk smiling confidently and happily at an open laptop whose screen faces away from the viewer, a large window with soft daylight behind him. Only Patel ji, no other person and no robot. Fresh light palette.",
    7: "Scene: celebratory moment in a bright showroom. Patel ji, IV the robot mascot and Rahul stand side by side in front of a table holding a small architectural model of a residential tower, all three clearly visible from head to waist and smiling happily. Bright airy showroom background filling the whole frame. Fresh light palette.",
    8: "Scene: dusk, drawn entirely in the same flat 2D vector storybook illustration style as the characters (NOT photorealistic, no 3D, no photo textures): simple stylised shapes for the buildings, trees and garden with soft gradients. A modern residential apartment tower with softly glowing yellow windows rises behind. IV the robot mascot and Patel ji stand side by side in the foreground facing the viewer, both visible from head to waist, smiling warmly, Patel ji raising one hand in a friendly wave. Deep navy and teal dusk sky above, a simple garden path below, everything filling the whole frame edge to edge.",
}

nums = [int(x) for x in sys.argv[1:]]
b0, _ = K.mark("before stills " + str(nums))
tasks = {}
for n in nums:
    tid = K.create("nano-banana-2-lite", {"prompt": CHARS + SCENES[n] + " " + STYLE, "image_urls": [SHEET], "aspect_ratio": "9:16"})
    tasks[n] = tid
    print("scene", n, "task", tid)
for n, tid in tasks.items():
    if not tid:
        continue
    d = K.wait(tid)
    us = K.urls(d)
    print("scene", n, d.get("state"), "credits", d.get("creditsConsumed"), d.get("failMsg") or "")
    if us:
        K.download(us[0], OUT / f"s{n}.jpg")
b1, sp = K.mark("after stills")
print("balance:", b1, "| total spent:", sp)
