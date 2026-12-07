# -*- coding: utf-8 -*-
"""Preview of the modern designed email (agent/tools/email_theme.py, redesign 2026-10-23) with a sample body for one lead: HTML file + screenshots
(desktop, phone, dark mode) in agent/state/drafts/email_v4_preview/. Nothing is sent.
  C:\\ivtools\\venv\\Scripts\\python.exe agent/pages/preview_email_v4.py [theme]"""
import sys
from pathlib import Path

REPO = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(REPO / "agent" / "tools"))
import email_theme as ET  # noqa: E402

SLUG = "shyamal-park-lane-k4m8vz"
PAGE = "https://www.ivinfotech.com/campaign/" + SLUG
BANNER = "https://www.ivinfotech.com/assets/campaign/%s/email_banner.jpg" % SLUG
WA = "https://wa.me/15559597730?text=Yes%2C%20send%20the%20demo%20for%20Shyamal%20Park%20Lane"
THEME = sys.argv[1] if len(sys.argv) > 1 else "corporate"

BODY = """[theme: %(theme)s]

[hero] Made for Shyamal Park Lane | Every WhatsApp enquiry for Shyamal Park Lane can get a first reply in about a minute. | We saw your Diwali ad with a Send WhatsApp message button, so we built a short video and a page that show how.

Hello Shyamal Group team,

A quick question: when someone taps that button, who replies, and how fast? Here is what we made for Shyamal Park Lane.

[image] %(banner)s | %(page)s | Shyamal Park Lane - watch the video

[button] Watch the video (40 seconds) | %(page)s

[facts] What we noticed about Shyamal Park Lane
- A Diwali ad for Shyamal Park Lane, Bhayli: 3 versions, all started 16 Oct 2026 | Meta Ad Library, checked 21 Oct 2026
- One version has a Send WhatsApp message button; the other two use a Get quote form | Meta Ad Library, checked 21 Oct 2026
- Your website lists phone numbers and an email address for enquiries | shyamalgroup.co.in, checked 21 Oct 2026

[steps] How it works
- A buyer asks | A buyer taps the button and writes to you on WhatsApp.
- First reply | An automatic reply goes out in about a minute with the brochure and 3 quick questions.
- Your team | One list shows who picked a site visit. Your team can take over any chat.

Want to see it answer on WhatsApp? Tap below. A chat opens from our own number, you press Send, and our automatic assistant shows a short sample for Shyamal Park Lane. Nothing is connected to your number.

[button] Try the demo on WhatsApp | %(wa)s

IV Infotech is an independent company, not affiliated with Shyamal Group, WhatsApp or Meta.

[sign] IV Infotech | Mehsana, Gujarat
""" % {"theme": THEME, "banner": BANNER, "page": PAGE, "wa": WA}

FOOTER = ["IV Infotech, Mehsana, Gujarat. www.ivinfotech.com",
          'We found this address on the shyamalgroup.co.in contact page. This is a sales note from a software company. If you would rather not hear from us, just reply "stop" and we will not write again.']

theme, blocks = ET.parse(BODY)
out_dir = REPO / "agent" / "state" / "drafts" / "email_v4_preview"
out_dir.mkdir(parents=True, exist_ok=True)
(out_dir / "shyamal.html").write_text(ET.render_html(blocks, theme, FOOTER), encoding="utf-8")
(out_dir / "shyamal.txt").write_text(ET.render_text(blocks), encoding="utf-8")
print("html + text written:", out_dir)

try:
    from playwright.sync_api import sync_playwright
except ImportError:
    sys.exit("playwright is only in C:\\ivtools\\venv: run this file with that python to get screenshots")
with sync_playwright() as p:
    b = p.chromium.launch()
    for name, w, scheme in (("desktop", 720, "light"), ("phone", 390, "light"), ("dark", 390, "dark")):
        ctx = b.new_context(viewport={"width": w, "height": 900}, color_scheme=scheme)
        pg = ctx.new_page()
        pg.goto((out_dir / "shyamal.html").as_uri())
        pg.wait_for_timeout(1500)
        pg.screenshot(path=str(out_dir / ("shyamal_%s_%s.png" % (THEME, name))), full_page=True)
        ctx.close()
    b.close()
print("screenshots written")
