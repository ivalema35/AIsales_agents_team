# -*- coding: utf-8 -*-
"""WhatsApp reel render: reel_wa.html ko headless Chromium me kholta hai, har frame ke liye seek(t) chalake screenshot leta hai, phir ffmpeg se awaaz ke saath mp4 banata hai.
Chalane ka tareeka (media venv ki python): C:/ivtools/venv/Scripts/python.exe render.py --stills 1,5,10 | --out renders/whatsapp_automation_hi_v1.mp4
Pehle build_audio.py chalana hai (timeline.json + narration.wav). 1080x1920 master; --small bhi 720x1280 WhatsApp copy banata hai."""
import argparse, asyncio, json, shutil, subprocess, sys
from pathlib import Path
from playwright.async_api import async_playwright

HERE = Path(__file__).parent
sys.path.insert(0, str(HERE.parent))
import toolpaths
FF = toolpaths.ffmpeg()
FPS = 30
ap = argparse.ArgumentParser()
ap.add_argument("--page", default="reel_wa.html"); ap.add_argument("--stills", default=""); ap.add_argument("--out", default=""); ap.add_argument("--small", action="store_true")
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
        n = int(round(TL["total"] * FPS))
        for i in range(n):
            await pg.evaluate(f"seek({i / FPS})")
            await pg.screenshot(path=str(frames / f"f{i:05d}.jpg"), type="jpeg", quality=92)
        await b.close()
        vf = "scale=in_range=pc:out_range=tv:flags=bicubic,format=yuv420p"
        sfx = HERE / "sfx.wav"                      # make_sfx.py ki halki UI awaazein (ho to awaaz ke neeche mix hoti hain)
        ains = ["-i", str(HERE / "narration.wav")] + (["-i", str(sfx)] if sfx.exists() else [])
        afc = "[1:a][2:a]amix=inputs=2:weights=1 0.5:normalize=0,loudnorm=I=-14:TP=-1.5:LRA=7[am]" if sfx.exists() else "[1:a]loudnorm=I=-14:TP=-1.5:LRA=7[am]"
        cmd = [FF, "-y", "-hide_banner", "-loglevel", "error", "-framerate", str(FPS), "-i", str(frames / "f%05d.jpg")] + ains + [
               "-filter_complex", afc, "-map", "0:v", "-map", "[am]", "-vf", vf, "-color_range", "tv", "-colorspace", "bt709", "-color_primaries", "bt709", "-color_trc", "bt709",
               "-c:v", "libx264", "-pix_fmt", "yuv420p", "-crf", "21", "-preset", "medium", "-r", str(FPS), "-c:a", "aac", "-b:a", "128k", "-ar", "48000", "-t", str(TL["total"]), "-movflags", "+faststart", str(outp)]
        r = subprocess.run(cmd, capture_output=True, text=True)
        shutil.rmtree(frames, ignore_errors=True)
        print("page errors:", errs[:5]); print(r.stderr[-700:] if r.returncode else f"OK -> {outp} ({outp.stat().st_size/1e6:.1f} MB)")
        if a.small and not r.returncode:
            sm = outp.with_name(outp.stem + "_720.mp4")
            r2 = subprocess.run([FF, "-y", "-hide_banner", "-loglevel", "error", "-i", str(outp), "-vf", "scale=720:1280:flags=lanczos", "-c:v", "libx264", "-crf", "24", "-preset", "medium", "-c:a", "copy", "-movflags", "+faststart", str(sm)], capture_output=True, text=True)
            print(r2.stderr[-400:] if r2.returncode else f"OK small -> {sm} ({sm.stat().st_size/1e6:.1f} MB)")

asyncio.run(main())
