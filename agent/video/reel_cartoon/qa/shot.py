# -*- coding: utf-8 -*-
"""Kisi bhi local HTML ka screenshot (Playwright, media venv): shot.py <html> <out.png> [w] [h] [seek_t ...]
Agar page me seek(t) hai to har t par ek PNG (out-<t>.png) banta hai. Page errors print hote hain."""
import asyncio, json, sys
from pathlib import Path
from playwright.async_api import async_playwright

html, out = Path(sys.argv[1]).resolve(), Path(sys.argv[2])
w = int(sys.argv[3]) if len(sys.argv) > 3 else 1400
h = int(sys.argv[4]) if len(sys.argv) > 4 else 1000
ts = [float(x) for x in sys.argv[5:]]
TLP = Path(__file__).resolve().parent.parent / "timeline.json"


async def main():
    async with async_playwright() as p:
        b = await p.chromium.launch(args=["--allow-file-access-from-files"])
        pg = await b.new_page(viewport={"width": w, "height": h}, device_scale_factor=1)
        errs = []
        pg.on("pageerror", lambda e: errs.append(str(e)))
        pg.on("console", lambda m: errs.append("console:" + m.text) if m.type in ("error", "warning") else None)
        if TLP.exists():
            await pg.add_init_script("window.TL = " + TLP.read_text(encoding="utf-8"))
        await pg.goto(html.as_uri(), wait_until="networkidle")
        try:
            await pg.wait_for_function("window.READY === true", timeout=15000)
        except Exception:
            print("READY timeout; page errors:", errs[:8])
            await pg.screenshot(path=str(out))
            await b.close()
            return
        await pg.wait_for_timeout(300)
        if not ts:
            await pg.screenshot(path=str(out))
            print("shot ->", out)
        for t in ts:
            await pg.evaluate(f"seek({t})")
            await pg.wait_for_timeout(60)
            o = out.with_name(f"{out.stem}-{t:05.2f}{out.suffix}")
            await pg.screenshot(path=str(o))
            print("shot ->", o)
        print("errors:", errs[:8])
        await b.close()

asyncio.run(main())
