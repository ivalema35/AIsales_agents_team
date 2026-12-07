# -*- coding: utf-8 -*-
"""Site-integrated lead page ka local preview (kuch live deploy kiye bina): ivinfotech.com ka asli navbar/footer/CSS (live pilot page se) +
hamara naya page/CSS/JS, Playwright me. Tracking (GTM/GA) block hota hai taaki test se analytics na bhare.
  python agent/pages/preview_site.py <key> [--refresh]      -> agent/state/outreach/assets/stills/site_<key>_{m,d}_NN.png
Base page = https://www.ivinfotech.com/campaign/rh-7k3q9x (public). Ek baar download hokar agent/state/site_base.html me rakhta hai.
Playwright sirf scratchpad ke venv me hai: <scratchpad>/tools_venv/Scripts/python.exe agent/pages/preview_site.py nb"""
import asyncio
import json
import mimetypes
import re
import sys
import urllib.request
from pathlib import Path

REPO = Path(__file__).resolve().parents[2]
SITE = REPO / "agent" / "state" / "site_dist"
BASE = REPO / "agent" / "state" / "site_base.html"
STILLS = REPO / "agent" / "state" / "outreach" / "assets" / "stills"
BASE_URL = "https://www.ivinfotech.com/campaign/rh-7k3q9x"


def base_html(refresh):
    if refresh or not BASE.exists():
        req = urllib.request.Request(BASE_URL, headers={"User-Agent": "Mozilla/5.0"})
        BASE.write_text(urllib.request.urlopen(req, timeout=30).read().decode("utf-8"), encoding="utf-8")
    return BASE.read_text(encoding="utf-8")


def harness(key, slug, refresh):
    s = base_html(refresh)
    tpl = (SITE / "templates" / "campaign" / ("lead_%s.html" % key)).read_text(encoding="utf-8")
    main_open = re.search(r'<main id="cmp"[^>]*>', tpl).group(0)
    inner = tpl.split(main_open, 1)[1].split("</main>", 1)[0]
    pre, rest = s.split('<main id="cmp"', 1)
    post = rest.rsplit("</main>", 1)[1]               # pilot page ke andar ek aur <main> hai, isliye aakhri </main> (site footer se theek pehle)

    def strip_scripts(h):
        h = re.sub(r"<noscript>.*?googletagmanager.*?</noscript>", "", h, flags=re.S)
        def drop(m):
            return "" if ("googletagmanager" in m.group(0) or "dataLayer" in m.group(0)) else m.group(0)
        return re.sub(r"<script\b[^>]*>.*?</script>", drop, h, flags=re.S)

    def drop_pilot_style(m):
        return "" if "#cmp" in m.group(0) else m.group(0)
    pre = re.sub(r"<style>.*?</style>", drop_pilot_style, pre, flags=re.S)
    pre = pre.replace("</head>", '<link rel="stylesheet" href="/assets/campaign/%s/page.css"></head>' % slug)
    # pilot ka apna JS (cp- wala) hatao
    post = re.sub(r"<script>(?:(?!</script>).)*getElementById\('cp-(?:(?!</script>).)*</script>", "", post, flags=re.S)
    tone = re.search(r'data-tone="([^"]+)"', main_open).group(1)
    post = re.sub(r"(﻿?<footer.*?</footer>)", lambda m: '<div id="cmp-tail" data-tone="%s">%s</div>' % (tone, m.group(1)), post, count=1, flags=re.S)   # template jaisa footer wrapper
    post = post.replace("</body>", '<script src="/assets/campaign/%s/page.js" defer></script></body>' % slug)
    return strip_scripts(pre) + main_open + inner + "</main>" + strip_scripts(post)


async def main():
    from playwright.async_api import async_playwright
    key = sys.argv[1]
    refresh = "--refresh" in sys.argv
    pages = json.loads((SITE / "pages.json").read_text(encoding="utf-8"))["pages"]
    slug = next(sl for sl, t in pages.items() if t == "campaign/lead_%s.html" % key)
    html = harness(key, slug, refresh)
    (REPO / "agent" / "state" / ("site_preview_%s.html" % key)).write_text(html, encoding="utf-8")
    assets = SITE / "assets" / "campaign" / slug
    page_url = "https://www.ivinfotech.com/campaign/" + slug
    STILLS.mkdir(parents=True, exist_ok=True)

    async with async_playwright() as p:
        b = await p.chromium.launch()
        for name, w, h, mobile, step in (("m", 390, 844, True, 760), ("d", 1280, 800, False, 1500)):
            ctx = await b.new_context(viewport={"width": w, "height": h}, device_scale_factor=1, is_mobile=mobile, has_touch=mobile)
            pg = await ctx.new_page()
            errs = []
            pg.on("pageerror", lambda e: errs.append("PAGEERROR " + str(e)))
            pg.on("console", lambda m: errs.append("CONSOLE " + m.text[:140]) if m.type == "error" else None)

            async def router(route):
                url = route.request.url
                if "googletagmanager" in url or "google-analytics" in url or "doubleclick" in url:
                    return await route.abort()
                if url.split("?")[0] == page_url:
                    return await route.fulfill(status=200, body=html, content_type="text/html; charset=utf-8")
                m = re.match(r"https://www\.ivinfotech\.com/assets/campaign/%s/(.+?)(\?.*)?$" % re.escape(slug), url)
                if m:
                    f = assets / m.group(1)
                    if f.is_file():
                        return await route.fulfill(status=200, body=f.read_bytes(), content_type=mimetypes.guess_type(str(f))[0] or "application/octet-stream")
                    return await route.fulfill(status=404, body="nf")
                await route.continue_()
            await pg.route("**/*", router)
            await pg.goto(page_url, wait_until="load")
            await pg.wait_for_timeout(2500)
            info = await pg.evaluate("""() => {
              const h1 = document.querySelector('#cmp h1'), r = document.querySelector('#cmp');
              const cs = h1 ? getComputedStyle(h1) : null;
              return { scrollW: document.documentElement.scrollWidth, scrollH: document.documentElement.scrollHeight,
                       h1Font: cs && cs.fontFamily, h1Color: cs && cs.color, mainBg: getComputedStyle(r).backgroundColor,
                       grotesk: document.fonts.check('700 20px "CP Grotesk"'), inter: document.fonts.check('400 17px "CP Inter"'),
                       preloader: !!document.querySelector('#preloader') && getComputedStyle(document.querySelector('#preloader')).display };
            }""")
            print(name, json.dumps(info), "| errors:", errs[:5])
            if "--eval" in sys.argv:                        # debugging: koi bhi JS chala kar result print karo (jaise elementFromPoint)
                print(name, "EVAL:", json.dumps(await pg.evaluate(sys.argv[sys.argv.index("--eval") + 1]), ensure_ascii=False)[:1500])
            total = info["scrollH"]
            y, i = 0, 0
            while y < total and i < 16:
                await pg.evaluate("window.scrollTo(0, %d)" % y)
                await pg.wait_for_timeout(300)
                await pg.screenshot(path=str(STILLS / ("site_%s_%s_%02d.png" % (key, name, i))))
                y += step
                i += 1
            print(name, "chunks", i)
            await ctx.close()
        await b.close()


asyncio.run(main())
