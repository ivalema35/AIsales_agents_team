# -*- coding: utf-8 -*-
"""2-character video render: reel_cartoon.html ko headless Chromium me kholta hai, har frame ke liye seek(t) chalake screenshot leta hai,
page ke SFX events se sfx.wav banata hai, phir ffmpeg se narration.wav + sfx.wav ke saath mp4 banata hai (-14 LUFS).
Pehle build_audio.py chalana hai (timeline.json + narration.wav).
  C:/ivtools/venv/Scripts/python.exe render.py --stills 3,12,40         -> stills/tNN.NN.png
  C:/ivtools/venv/Scripts/python.exe render.py --out renders/detailing_hi_v1.mp4 --small   (1080x1920 master + 720x1280 WhatsApp copy)"""
import argparse, asyncio, json, re, shutil, subprocess, sys
from pathlib import Path
from playwright.async_api import async_playwright

HERE = Path(__file__).parent
sys.path.insert(0, str(HERE.parent)); sys.path.insert(0, str(HERE))
import toolpaths, make_sfx
FF = toolpaths.ffmpeg()
FPS = 30
ap = argparse.ArgumentParser()
ap.add_argument("--page", default="reel_cartoon.html"); ap.add_argument("--stills", default=""); ap.add_argument("--out", default=""); ap.add_argument("--small", action="store_true")
ap.add_argument("--only", default="", help="sirf t0:t1 seconds ke frames (test ke liye)")
a = ap.parse_args()
TL = json.loads((HERE / "timeline.json").read_text(encoding="utf-8"))
URL = (HERE / a.page).resolve().as_uri()


async def open_page(p):
    b = await p.chromium.launch(args=["--allow-file-access-from-files"])
    pg = await b.new_page(viewport={"width": 1080, "height": 1920}, device_scale_factor=1)
    errs = []
    pg.on("pageerror", lambda e: errs.append(str(e)))
    pg.on("console", lambda m: errs.append("console:" + m.text) if m.type == "error" else None)
    await pg.add_init_script("window.TL = " + json.dumps(TL))
    await pg.goto(URL, wait_until="networkidle")
    await pg.wait_for_function("window.READY === true", timeout=30000)
    fonts = await pg.evaluate("[...document.fonts].filter(f=>f.status==='loaded').map(f=>f.family+' '+f.weight).join(', ')")
    await pg.wait_for_timeout(300)
    return b, pg, errs, fonts


async def main():
    async with async_playwright() as p:
        if a.stills:
            out = HERE / "stills"; out.mkdir(exist_ok=True)
            b, pg, errs, fonts = await open_page(p)
            for t in [float(x) for x in a.stills.split(",")]:
                await pg.evaluate(f"seek({t})"); await pg.wait_for_timeout(50)
                await pg.screenshot(path=str(out / f"t{t:05.2f}.png"))
            await b.close(); print("fonts loaded:", fonts or "(none: fallback fonts)"); print("stills ->", out, "| page errors:", errs[:5]); return
        if not a.out:
            sys.exit("give --stills or --out")
        outp = (HERE / a.out).resolve(); outp.parent.mkdir(parents=True, exist_ok=True)
        frames = HERE / "frames_tmp"; shutil.rmtree(frames, ignore_errors=True); frames.mkdir()
        b, pg, errs, fonts = await open_page(p)
        print("fonts loaded:", fonts or "(none: fallback fonts)")
        events = await pg.evaluate("window.SFX_EVENTS")
        (HERE / "sfx_events.json").write_text(json.dumps(events), encoding="utf-8")
        print("sfx.wav:", make_sfx.build(events, TL["total"], HERE / "sfx.wav"), "events")
        n = int(round(TL["total"] * FPS))
        i0, i1 = 0, n
        if a.only:
            s0, s1 = [float(x) for x in a.only.split(":")]; i0, i1 = int(s0 * FPS), min(n, int(s1 * FPS))
        for k, i in enumerate(range(i0, i1)):
            await pg.evaluate(f"seek({i / FPS})")
            await pg.screenshot(path=str(frames / f"f{k:05d}.jpg"), type="jpeg", quality=92)
            if k % 300 == 0:
                print(f"frame {k}/{i1 - i0}", flush=True)
        await b.close()
        vf = "scale=in_range=pc:out_range=tv:flags=bicubic,format=yuv420p"
        # awaaz = narration + halki sfx; do-pass loudnorm (-14 LUFS, linear) taaki guide ka target sach me mile
        mix = HERE / "mix.wav"
        subprocess.run([FF, "-y", "-hide_banner", "-loglevel", "error", "-i", str(HERE / "narration.wav"), "-i", str(HERE / "sfx.wav"),
                        "-filter_complex", "[0:a][1:a]amix=inputs=2:weights=1 0.45:normalize=0,aresample=48000", "-ac", "1", str(mix)], check=True)
        meas = subprocess.run([FF, "-hide_banner", "-i", str(mix), "-af", "loudnorm=I=-14:TP=-1.5:LRA=7:print_format=json", "-f", "null", "-"], capture_output=True, text=True).stderr
        j = json.loads(re.search(r'\{\s*"input_i".*?\}', meas, re.S).group(0))
        ln = (f"loudnorm=I=-14:TP=-1.5:LRA=7:measured_I={j['input_i']}:measured_TP={j['input_tp']}:measured_LRA={j['input_lra']}:"
              f"measured_thresh={j['input_thresh']}:offset={j['target_offset']}:linear=true")
        print("loudness before:", j["input_i"], "LUFS ->", ln.split(":")[0])
        # --only (test clip) me audio input ko -ss dena padta hai taaki frames ke saath sync rahe
        if a.only:
            cmd = [FF, "-y", "-hide_banner", "-loglevel", "error", "-framerate", str(FPS), "-i", str(frames / "f%05d.jpg"), "-ss", str(i0 / FPS), "-i", str(mix),
                   "-af", ln, "-map", "0:v", "-map", "1:a", "-vf", vf, "-c:v", "libx264", "-pix_fmt", "yuv420p", "-crf", "23", "-preset", "veryfast", "-r", str(FPS), "-c:a", "aac", "-b:a", "128k", "-shortest", str(outp)]
        else:
            cmd = [FF, "-y", "-hide_banner", "-loglevel", "error", "-framerate", str(FPS), "-i", str(frames / "f%05d.jpg"), "-i", str(mix),
                   "-af", ln, "-map", "0:v", "-map", "1:a", "-vf", vf, "-color_range", "tv", "-colorspace", "bt709", "-color_primaries", "bt709", "-color_trc", "bt709",
                   "-c:v", "libx264", "-pix_fmt", "yuv420p", "-crf", "21", "-preset", "medium", "-r", str(FPS), "-c:a", "aac", "-b:a", "128k", "-ar", "48000", "-t", str(TL["total"]), "-movflags", "+faststart", str(outp)]
        r = subprocess.run(cmd, capture_output=True, text=True)
        shutil.rmtree(frames, ignore_errors=True)
        print("page errors:", errs[:5]); print(r.stderr[-700:] if r.returncode else f"OK -> {outp} ({outp.stat().st_size/1e6:.1f} MB)")
        if a.small and not r.returncode:
            sm = outp.with_name(outp.stem + "_720.mp4")
            r2 = subprocess.run([FF, "-y", "-hide_banner", "-loglevel", "error", "-i", str(outp), "-vf", "scale=720:1280:flags=lanczos", "-c:v", "libx264", "-crf", "24", "-preset", "medium", "-c:a", "copy", "-movflags", "+faststart", str(sm)], capture_output=True, text=True)
            print(r2.stderr[-400:] if r2.returncode else f"OK small -> {sm} ({sm.stat().st_size/1e6:.1f} MB)")

asyncio.run(main())
