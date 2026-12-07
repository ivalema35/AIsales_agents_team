# -*- coding: utf-8 -*-
"""Local preview of a template_v2 lead page exactly as the site will serve it (no site navbar/footer): the generated template html is returned for
https://www.ivinfotech.com/campaign/<slug> and the page assets come from agent/state/site_dist. Writes stills to agent/state/video_v2/page_qa/v2_<key>_*.png.
  C:/ivtools/venv/Scripts/python.exe agent/pages/preview_v2.py <key> [step]     (step 2 or 3 clicks that tab first)"""
import asyncio, json, mimetypes, re, sys
from pathlib import Path
REPO = Path(__file__).resolve().parents[2]
SITE = REPO / "agent" / "state" / "site_dist"
OUT = REPO / "agent" / "state" / "video_v2" / "page_qa"


async def main():
    from playwright.async_api import async_playwright
    key = sys.argv[1]
    step = sys.argv[2] if len(sys.argv) > 2 else ""
    pages = json.loads((SITE / "pages.json").read_text(encoding="utf-8"))["pages"]
    slug = next(sl for sl, t in pages.items() if t == "campaign/lead_%s.html" % key)
    html = (SITE / "templates" / "campaign" / ("lead_%s.html" % key)).read_text(encoding="utf-8")
    assets = SITE / "assets" / "campaign" / slug
    page_url = "https://www.ivinfotech.com/campaign/" + slug
    OUT.mkdir(parents=True, exist_ok=True)
    async with async_playwright() as p:
        b = await p.chromium.launch()
        for name, w, h, mobile, step_px in (("m", 390, 844, True, 760), ("d", 1280, 800, False, 1300)):
            ctx = await b.new_context(viewport={"width": w, "height": h}, device_scale_factor=1, is_mobile=mobile, has_touch=mobile)
            pg = await ctx.new_page()
            errs = []
            pg.on("pageerror", lambda e: errs.append("PAGEERROR " + str(e)))
            pg.on("console", lambda m: errs.append("CONSOLE " + m.text[:140]) if m.type == "error" else None)

            async def router(route):
                url = route.request.url
                if url.split("?")[0] == page_url:
                    return await route.fulfill(status=200, body=html, content_type="text/html; charset=utf-8")
                m = re.match(r"https://www\.ivinfotech\.com/assets/campaign/%s/(.+?)(\?.*)?$" % re.escape(slug), url)
                if m:
                    f = assets / m.group(1)
                    if f.is_file():
                        return await route.fulfill(status=200, body=f.read_bytes(), content_type=mimetypes.guess_type(str(f))[0] or "application/octet-stream")
                    return await route.fulfill(status=404, body="nf")
                if "ivinfotech.com" in url:
                    return await route.fulfill(status=204, body="")
                await route.continue_()
            await pg.route("**/*", router)
            await pg.goto(page_url, wait_until="load")
            await pg.wait_for_timeout(1500)
            if step:
                await pg.evaluate("document.querySelector('[data-step=\"%s\"]').click()" % step)
                await pg.wait_for_timeout(500)
            info = await pg.evaluate("""() => ({scrollW: document.documentElement.scrollWidth, scrollH: document.documentElement.scrollHeight,
                btn: (() => { const b = document.querySelector('#cp-cta-hero'); if (!b) return null; const r = b.getBoundingClientRect(); return {top: Math.round(r.top), bottom: Math.round(r.bottom)}; })(),
                fonts: document.fonts.check('700 20px "CP Grotesk"'), logo: (() => { const i = document.querySelector('.cp-lead-logo'); if (!i) return null; const r = i.getBoundingClientRect(); return {nw: i.naturalWidth, complete: i.complete, w: Math.round(r.width), h: Math.round(r.height)}; })()})""")
            print(name, json.dumps(info), "| errors:", errs[:4])
            total, y, i = info["scrollH"], 0, 0
            while y < total and i < 12:
                await pg.evaluate("window.scrollTo(0, %d)" % y)
                await pg.wait_for_timeout(250)
                await pg.screenshot(path=str(OUT / ("v2_%s_%s_%02d.png" % (key, name, i))))
                y += step_px; i += 1
            print(name, "chunks", i)
            await ctx.close()
        await b.close()

asyncio.run(main())
