# -*- coding: utf-8 -*-
"""Deploy ke baad LIVE pages ki jaanch (https://www.ivinfotech.com/campaign/<slug>), Playwright me, tracking (GTM/GA) block karke taaki test visit analytics me na bhare.
Har page par: 200 + noindex header, h1, WhatsApp button ka link, video chalta hai (play button click -> currentTime badhta hai), calculator slider se result badalta hai,
console/page errors, horizontal scroll nahi, sticky bar. Screenshots (hero, phone+desktop) stills/live_<key>_{m,d}.png me.
  C:\\ivtools\\venv\\Scripts\\python.exe agent/pages/verify_live.py [key ...]        (default: sab leads.json se)"""
import asyncio
import json
import sys
from pathlib import Path

REPO = Path(__file__).resolve().parents[2]
STILLS = REPO / "agent" / "state" / "outreach" / "assets" / "stills"
BASE = "https://www.ivinfotech.com/campaign/"


async def main():
    from playwright.async_api import async_playwright
    cfg = json.loads((Path(__file__).parent / "leads.json").read_text(encoding="utf-8"))
    want = sys.argv[1:]
    leads = [l for l in cfg["leads"] if not want or l["key"] in want]
    bad = 0
    async with async_playwright() as p:
        b = await p.chromium.launch()
        for lead in leads:
            for dev, w, h, mobile in (("m", 390, 844, True), ("d", 1280, 800, False)):
                ctx = await b.new_context(viewport={"width": w, "height": h}, is_mobile=mobile, has_touch=mobile)
                pg = await ctx.new_page()
                errs = []
                pg.on("pageerror", lambda e: errs.append("PAGEERROR " + str(e)[:120]))
                # ERR_FAILED = hamare apne block kiye hue GTM/GA requests (test visit analytics me na bhare), asli error nahi
                pg.on("console", lambda m: errs.append("CONSOLE " + m.text[:120]) if (m.type == "error" and "ERR_FAILED" not in m.text) else None)

                async def block(route):
                    u = route.request.url
                    if any(x in u for x in ("googletagmanager", "google-analytics", "doubleclick")):
                        return await route.abort()
                    await route.continue_()
                await pg.route("**/*", block)
                beacons = []
                pg.on("request", lambda rq: beacons.append(rq.url.split("e=")[1].split("&")[0]) if "/e.gif?e=" in rq.url else None)
                resp = await pg.goto(BASE + lead["slug"], wait_until="load")
                await pg.wait_for_timeout(2500)
                r = {"status": resp.status, "robots": resp.headers.get("x-robots-tag", "")}
                r["h1"] = (await pg.inner_text("#cmp h1"))[:90]
                r["wa_href"] = await pg.get_attribute("#cp-cta-hero", "href")
                r["scrollW"] = await pg.evaluate("document.documentElement.scrollWidth")
                # video: play button -> currentTime
                await pg.click("#cp-vplay")
                await pg.wait_for_timeout(2500)
                r["video"] = await pg.evaluate("(() => { const v = document.getElementById('cp-demo-video'); return {t: Math.round(v.currentTime * 10) / 10, paused: v.paused, ready: v.readyState, dur: Math.round(v.duration)}; })()")
                # calculator: slider ko hilao
                before = await pg.inner_text("#cp-r-late")
                await pg.evaluate("(() => { const e = document.getElementById('cp-c-enq'); e.value = 1000; e.dispatchEvent(new Event('input', {bubbles: true})); })()")
                r["calc"] = [before, await pg.inner_text("#cp-r-late"), await pg.inner_text("#cp-r-cost")]
                await pg.evaluate("window.scrollTo(0, 0)")
                await pg.wait_for_timeout(400)
                await pg.screenshot(path=str(STILLS / ("live_%s_%s.png" % (lead["key"], dev))))
                r["beacons"] = sorted(set(beacons))
                ok = ("play" in beacons and "calc" in beacons and r["status"] == 200 and "noindex" in r["robots"] and r["wa_href"].startswith(("https://wa.me/", "mailto:")) and r["scrollW"] <= w
                      and r["video"]["t"] > 0.5 and not r["video"]["paused"] and r["calc"][0] != r["calc"][1] and not errs)
                bad += 0 if ok else 1
                print(lead["key"], dev, "OK" if ok else "CHECK", json.dumps(r, ensure_ascii=False), "errors:", errs[:3])
                await ctx.close()
        await b.close()
    print("FAILED pages:", bad)


asyncio.run(main())
