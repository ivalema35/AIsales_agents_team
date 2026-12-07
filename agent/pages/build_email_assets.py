# -*- coding: utf-8 -*-
"""build_email_assets.py - email ke liye do images har lead ke liye: logo.png (header) aur email_banner.jpg (video poster + play button).

Kyun: designed email (agent/tools/email_theme.py) me image sirf https link se aati hai; email me video play nahi hota, isliye banner = poster + play button,
jo page ke video par le jaata hai. Output: agent/state/site_dist/assets/campaign/<slug>/{logo.png,email_banner.jpg}  (site pages ke saath VPS par jaata hai).
Chalane ka tareeka (media venv chahiye, playwright + imageio-ffmpeg):
    C:\\ivtools\\venv\\Scripts\\python.exe agent/pages/build_email_assets.py
logo: agent/pages/email_assets/logo.webp (ivinfotech.com/assets/images/logo.webp ki copy) -> ffmpeg se PNG (Outlook webp nahi dikhata)."""
import base64
import html
import json
import subprocess
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
REPO = HERE.parents[1]
sys.path.insert(0, str(REPO / "agent" / "video"))
import toolpaths  # noqa: E402

OUT = REPO / "agent" / "state" / "site_dist" / "assets" / "campaign"
LOGO_WEBP = HERE / "email_assets" / "logo.webp"
PALETTE = {          # page.css ke tone colours ke saath same: (bg1, bg2, accent, pill, pill_ink)
    "volume":    ("#0B1B3F", "#1D4ED8", "#7FB0FF", "#FFFFFF", "#1D4ED8"),
    "corporate": ("#0A3322", "#0F5132", "#8FD3A8", "#FFFFFF", "#0F5132"),
    "launch":    ("#07332F", "#0F766E", "#7DE3D2", "#FFFFFF", "#0F766E"),
    "luxury":    ("#0E1730", "#1B2B5E", "#D4AF5A", "#D4AF5A", "#14213D"),
}
FORBIDDEN = ("<BOSS_NUMBER>",)          # boss ka personal number kisi image/page me nahi aana chahiye


def make_logo():
    dst = OUT.parent / "_email_logo.png"
    subprocess.run([toolpaths.ffmpeg(), "-y", "-loglevel", "error", "-i", str(LOGO_WEBP), "-vf", "scale=-1:72", str(dst)], check=True)
    return dst


def banner_html(lead, poster_uri):
    bg1, bg2, accent, pill, pill_ink = PALETTE[lead["tone"]]
    project = html.escape(lead["project"])
    return """<!doctype html><html><head><meta charset="utf-8"><style>
*{box-sizing:border-box;margin:0;padding:0}
body{width:1088px;height:544px;font-family:'Segoe UI',Arial,Helvetica,sans-serif;background:linear-gradient(135deg,%(bg1)s 0%%,%(bg2)s 100%%);color:#fff;position:relative;overflow:hidden}
.glow{position:absolute;right:-120px;top:-160px;width:620px;height:620px;border-radius:50%%;background:radial-gradient(circle,rgba(255,255,255,.18),rgba(255,255,255,0) 70%%)}
.left{position:absolute;left:64px;top:0;bottom:0;width:560px;display:flex;flex-direction:column;justify-content:center}
.chip{align-self:flex-start;font-size:20px;letter-spacing:.14em;font-weight:700;color:%(accent)s;border:2px solid %(accent)s;border-radius:999px;padding:8px 18px;margin-bottom:28px}
h1{font-size:56px;line-height:1.12;font-weight:800;letter-spacing:-.01em;margin-bottom:22px}
p{font-size:26px;line-height:1.4;color:rgba(255,255,255,.86);margin-bottom:34px}
.cta{align-self:flex-start;display:flex;align-items:center;gap:14px;background:%(pill)s;color:%(pill_ink)s;font-size:26px;font-weight:800;border-radius:999px;padding:16px 30px}
.tri{width:0;height:0;border-left:20px solid %(pill_ink)s;border-top:12px solid transparent;border-bottom:12px solid transparent}
.frame{position:absolute;right:76px;top:40px;height:464px;width:261px;border-radius:26px;overflow:hidden;box-shadow:0 24px 60px rgba(0,0,0,.45);border:4px solid rgba(255,255,255,.9)}
.frame img{width:100%%;height:100%%;object-fit:cover;display:block}
.play{position:absolute;right:%(px)spx;top:%(py)spx;width:104px;height:104px;border-radius:50%%;background:#fff;box-shadow:0 10px 30px rgba(0,0,0,.4);display:flex;align-items:center;justify-content:center}
.play i{display:block;width:0;height:0;margin-left:10px;border-left:34px solid %(pill_ink)s;border-top:21px solid transparent;border-bottom:21px solid transparent}
</style></head><body><div class="glow"></div>
<div class="left"><div class="chip">MADE FOR %(project_up)s</div>
<h1>A short video, made for %(project)s</h1>
<p>See how a WhatsApp enquiry can get an automatic reply in about a minute.</p>
<div class="cta"><span class="tri"></span>Watch the video</div></div>
<div class="frame"><img src="%(poster)s"></div>
<div class="play"><i></i></div></body></html>""" % {
        "bg1": bg1, "bg2": bg2, "accent": accent, "pill": pill, "pill_ink": pill_ink, "project": project, "project_up": project.upper(),
        "poster": poster_uri, "px": 76 + (261 - 104) // 2 + 4, "py": 40 + (464 - 104) // 2}


def main():
    cfg = json.loads((HERE / "leads.json").read_text(encoding="utf-8"))
    logo = make_logo()
    from playwright.sync_api import sync_playwright
    made = []
    with sync_playwright() as pw:
        browser = pw.chromium.launch()
        for lead in cfg["leads"]:
            d = OUT / lead["slug"]
            poster = d / "poster.jpg"
            if not poster.exists():
                print("skip (no poster):", lead["slug"])
                continue
            page = browser.new_page(viewport={"width": 1088, "height": 544})
            # file:// image set_content se load nahi hoti (about:blank origin) -> poster ko data URI bana ke daalte hain
            doc = banner_html(lead, "data:image/jpeg;base64," + base64.b64encode(poster.read_bytes()).decode())
            for bad in FORBIDDEN:
                assert bad not in doc
            page.set_content(doc, wait_until="load")
            page.wait_for_timeout(300)
            page.screenshot(path=str(d / "email_banner.jpg"), type="jpeg", quality=86)
            page.close()
            (d / "logo.png").write_bytes(logo.read_bytes())
            made.append(lead["slug"])
        browser.close()
    logo.unlink()
    for s in made:
        d = OUT / s
        print("%-28s banner %6d bytes  logo %5d bytes" % (s, (d / "email_banner.jpg").stat().st_size, (d / "logo.png").stat().st_size))


if __name__ == "__main__":
    main()
