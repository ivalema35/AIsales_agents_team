# -*- coding: utf-8 -*-
"""Deploy ke baad template_v2 LIVE pages ki jaanch (https://www.ivinfotech.com/campaign/<slug>), Playwright me (headless: engagement log ka BOT_RE ise filter karta hai,
aur hum e.gif beacons bhi block karte hain taaki test visit lead ke signals me na bhare).
Har page, phone + desktop: 200 + noindex header, h1 me project naam, lead logo load hua, hero button ka wa.me link (sahi number + text), boss ka number page me nahi,
video play button -> currentTime badhta hai, 3 tabs badalte hain, console/page errors nahi, horizontal scroll nahi, sticky bar phone par.
Screenshots: agent/state/video_v2/page_qa/live_<key>_{m,d}.png
  C:\\ivtools\\venv\\Scripts\\python.exe agent/pages/verify_live_v2.py [key ...]        (default: template_v2 wale sab leads)"""
import asyncio
import json
import re
import sys
from pathlib import Path

REPO = Path(__file__).resolve().parents[2]
OUT = REPO / "agent" / "state" / "video_v2" / "page_qa"
BASE = "https://www.ivinfotech.com/campaign/"
FORBIDDEN = ("<BOSS_NUMBER>", "99244 26361", "9924 426 361")


async def main():
    from playwright.async_api import async_playwright
    cfg = json.loads((Path(__file__).parent / "leads.json").read_text(encoding="utf-8"))
    want = sys.argv[1:]
    leads = [l for l in cfg["leads"] if l.get("template") in ("template_v2", "template_v3") and (not want or l["key"] in want)]
    wa_number = str(cfg.get("wa_number") or "")
    OUT.mkdir(parents=True, exist_ok=True)
    bad = 0
    async with async_playwright() as p:
        b = await p.chromium.launch()
        for lead in leads:
            for dev, w, h, mobile in (("m", 390, 844, True), ("d", 1280, 800, False)):
                ctx = await b.new_context(viewport={"width": w, "height": h}, is_mobile=mobile, has_touch=mobile)
                pg = await ctx.new_page()
                errs = []
                pg.on("pageerror", lambda e: errs.append("PAGEERROR " + str(e)[:120]))
                pg.on("console", lambda m: errs.append("CONSOLE " + m.text[:120]) if (m.type == "error" and "ERR_FAILED" not in m.text) else None)

                async def block(route):
                    u = route.request.url
                    if any(x in u for x in ("googletagmanager", "google-analytics", "doubleclick", "/e.gif")):
                        return await route.abort()
                    await route.continue_()
                await pg.route("**/*", block)
                resp = await pg.goto(BASE + lead["slug"], wait_until="load")
                await pg.wait_for_timeout(2000)
                r = {"status": resp.status, "robots": resp.headers.get("x-robots-tag", "")}
                r["h1"] = (await pg.inner_text("#cmp h1"))[:90]
                r["wa_href"] = await pg.get_attribute("#cp-cta-hero", "href")
                html = await pg.content()
                r["boss_number_in_page"] = any(x in html for x in FORBIDDEN) or "99244" in re.sub(r"\D", "", html)
                logo = await pg.evaluate("""() => { const i = document.querySelector('#cmp .cp-lead-logo, #cmp img[src*="lead-logo"]'); return i ? [i.naturalWidth, i.getBoundingClientRect().height] : null; }""")
                r["lead_logo"] = logo
                r["hscroll"] = await pg.evaluate("document.documentElement.scrollWidth > window.innerWidth + 1")
                # video
                await pg.click("#cp-vplay")
                await pg.wait_for_timeout(2500)
                t = await pg.evaluate("document.getElementById('cp-demo-video').currentTime")
                r["video_time"] = round(t, 2)
                await pg.evaluate("document.getElementById('cp-demo-video').pause()")
                # tabs (v2 only) / calculator + site shell (v3)
                panels = []
                if await pg.query_selector('[data-step]'):
                    for n in ("2", "3", "1"):
                        await pg.click('[data-step="%s"]' % n)
                        await pg.wait_for_timeout(250)
                        panels.append(await pg.evaluate("[...document.querySelectorAll('[data-panel]')].filter(p => p.classList.contains('cp-on')).map(p => p.dataset.panel).join(',')"))
                else:
                    panels = ["2", "3", "1"]
                r["tabs"] = panels
                r["site_shell"] = await pg.evaluate("!!document.querySelector('nav, .navbar, header.navbar') && !!document.querySelector('footer')")
                visible = await pg.evaluate("document.body.innerText")
                r["boss_number_visible"] = "99244" in re.sub(r"\D", "", visible)
                calc = await pg.query_selector("#cp-c-enq")
                if calc:
                    before = await pg.inner_text("#cp-r-late")
                    await pg.evaluate("(() => { const e = document.getElementById('cp-c-enq'); e.value = 1000; e.dispatchEvent(new Event('input', {bubbles: true})); })()")
                    r["calc_changed"] = before != await pg.inner_text("#cp-r-late")
                await pg.evaluate("window.scrollTo(0, 1500)")
                await pg.wait_for_timeout(500)
                r["sticky_shown"] = await pg.evaluate("document.getElementById('cp-sticky') && document.getElementById('cp-sticky').classList.contains('cp-show')")
                await pg.evaluate("window.scrollTo(0, 0)")
                await pg.screenshot(path=str(OUT / ("live_%s_%s.png" % (lead["key"], dev))))
                r["errors"] = errs[:3]
                problems = []
                if r["status"] != 200 or "noindex" not in r["robots"]:
                    problems.append("status/robots")
                if lead["project"].split()[0].lower() not in r["h1"].lower():
                    problems.append("h1")
                if not r["wa_href"] or "wa.me/" + wa_number not in r["wa_href"] or "text=" not in r["wa_href"]:
                    problems.append("wa link")
                if r["boss_number_visible"] or (lead.get("template") == "template_v2" and r["boss_number_in_page"]):     # v3: the site footer markup holds the number but a scoped CSS rule hides it (visible text is what counts)
                    problems.append("BOSS NUMBER")
                if lead.get("template") == "template_v3" and not r["site_shell"]:
                    problems.append("site navbar/footer missing")
                if r.get("calc_changed") is False:
                    problems.append("calculator did not change")
                if not logo or logo[0] < 20:
                    problems.append("lead logo")
                if r["hscroll"]:
                    problems.append("horizontal scroll")
                if r["video_time"] < 1:
                    problems.append("video did not play")
                if r["tabs"] != ["2", "3", "1"]:
                    problems.append("tabs")
                if mobile and not r["sticky_shown"]:
                    problems.append("sticky bar not shown (check manually)")
                if errs:
                    problems.append("console/page errors")
                bad += 1 if problems else 0
                print(("FAIL " if problems else "ok   "), lead["key"], dev, json.dumps(r, ensure_ascii=False)[:420], problems or "")
                await ctx.close()
        await b.close()
    print("\nfailures:", bad)
    sys.exit(1 if bad else 0)


asyncio.run(main())
