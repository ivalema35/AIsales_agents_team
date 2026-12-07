# -*- coding: utf-8 -*-
"""Builds the public lead landing pages from agent/pages/template + agent/pages/leads.json.
Output (gitignored): agent/state/pages_dist/<slug>/{index.html,page.css,page.js,logo.png,video.mp4,poster.jpg,fonts/} and agent/state/pages_pkg.tgz (all slugs).
The console serves them at https://sales.ivinfotech.com/p/<slug> (public, unlisted, noindex); see console/app.py (route /p/<slug>).
  python agent/pages/build_pages.py            build all leads
  python agent/pages/build_pages.py pride      build one lead (the `key` in leads.json)
Self-checks after every build: no inline style or script (the console's CSP forbids them), no external resources, safe links only."""
import html
import json
import re
import shutil
import subprocess
import sys
import tarfile
import urllib.parse
from pathlib import Path

HERE = Path(__file__).resolve().parent
REPO = HERE.parents[1]
TPL = HERE / "template"
ASSETS = REPO / "agent" / "state" / "outreach" / "assets"      # is campaign ke videos (renders/) yahin hain
VIDEO_KIT = REPO / "agent" / "video"                             # logo + fonts ka tracked ghar
DIST = REPO / "agent" / "state" / "pages_dist"
sys.path.insert(0, str(REPO / "agent" / "video"))
import toolpaths  # noqa: E402  (durable ffmpeg: C:\ivtools, see agent/video/toolpaths.py)
FFMPEG = toolpaths.ffmpeg()
FORBIDDEN_NUMBERS = ("<BOSS_NUMBER>",)                     # the boss's PERSONAL number (owner, 2026-10-16): never on a public page
SLUG_RE = re.compile(r"^[a-z0-9][a-z0-9-]{5,60}$")
HEX_RE = re.compile(r"^#[0-9a-fA-F]{6}$")


def tpl_dir(lead):
    """Welke template folder: purane pages = 'template'; naye lead-specific pages `"template": "template_v2"` leads.json me likhte hain."""
    return HERE / lead.get("template", "template")


def lead_css(lead):
    """Template ka page.css + (agar lead ka `theme` ho) uske rang ka :root block (sirf #rrggbb values, taaki CSS me kuch aur na ghuse)."""
    css = (tpl_dir(lead) / "page.css").read_text(encoding="utf-8")
    theme = lead.get("theme") or {}
    for k, v in theme.items():
        if not (re.match(r"^[a-z0-9-]+$", k) and HEX_RE.match(str(v))):
            raise SystemExit("bad theme value %s=%s for %s" % (k, v, lead.get("key")))
    if theme:
        css += "\n:root{" + ";".join("--%s:%s" % (k, v) for k, v in theme.items()) + "}\n"
    return css


def e(s):
    return html.escape(str(s), quote=True)


# 1x1 transparent GIF (the beacon target): the request, not the image, is what we read in the web log
PIXEL = bytes.fromhex("47494638396101000100800000000000ffffff21f90401000000002c00000000010001000002024401003b")


def fill(cfg, lead):
    """Template me lead ki details bharke final index.html (string) deta hai. build_one (/p/ console pages) aur build_site_pages.py (ivinfotech.com/campaign) dono yahi use karte hain."""
    slug = lead["slug"]
    project = lead["project"]
    wa_text = "Yes, send the demo for " + project
    wa_number = re.sub(r"\D", "", str(cfg.get("wa_number") or ""))
    free = bool(cfg.get("demo_free"))
    if wa_number:                                      # WhatsApp mode: the button opens a chat with the BUSINESS number (never a personal one)
        wa_url = "https://wa.me/%s?text=%s" % (wa_number, urllib.parse.quote(wa_text))
        cta_icon, demo_what = "i-wa", cfg["demo_what"]
        fine = "Opens WhatsApp with a message ready. Just press Send and you get a short sample reply. No call unless you ask."
    else:                                              # no business WhatsApp number configured yet: the button writes an email instead
        wa_url = "mailto:%s?subject=%s&body=%s" % (cfg["email"], urllib.parse.quote(wa_text), urllib.parse.quote("Hello, " + wa_text.lower() + ".\n\nProject: " + project))
        cta_icon, demo_what = "i-mail", cfg.get("demo_what_mail") or cfg["demo_what"]
        fine = "Opens your email with a message ready. Just press Send and you get a short sample reply. No call unless you ask."
    phone = str(cfg.get("phone") or "").strip()
    if phone:
        digits = re.sub(r"\D", "", phone)
        phone_display = "+%s %s %s" % (digits[:-10], digits[-10:-5], digits[-5:]) if len(digits) > 10 else phone
        alt_html = 'Prefer to talk? Call <a href="tel:%s">%s</a> (IV Infotech, Mehsana).<br>Or email <a href="mailto:%s">%s</a>' % (
            e(re.sub(r"[^+0-9]", "", phone)), e(phone_display), e(cfg["email"]), e(cfg["email"]))
    else:
        alt_html = 'Prefer to write? Email <a href="mailto:%s">%s</a> (IV Infotech, Mehsana).' % (e(cfg["email"]), e(cfg["email"]))
    values = {
        "SLUG": slug, "TONE": lead["tone"], "PROJECT": e(project), "BRAND": e(lead["brand"]), "CITY": e(lead["city"]), "HOOK": e(lead["hook"]),
        "BHK1": e(lead["bhk1"]), "BHK2": e(lead["bhk2"]), "WA_URL": e(wa_url), "EMAIL": e(cfg["email"]), "CTA_ICON": cta_icon, "ALT_HTML": alt_html, "FINE_LINE": e(fine),
        "EYEBROW": e(lead.get("eyebrow") or (("A free demo for " if free else "A demo for ") + project)), "DEMO_WHAT": e(demo_what).replace("{PROJECT}", e(project)), "COST_ANSWER": e(cfg["cost_answer"]),
        # Har lead ke ads alag hain: default = purana wording (ads WhatsApp chat kholte hain). Jis lead ke ads me WhatsApp button verify nahi hua, uska
        # `ads_phrase` / `ads_seen` leads.json me sach wala wording deta hai; `extra_note` (optional) footer me ek aur disclaimer jodta hai (jaise reseller ke liye).
        "ADS_PHRASE": e(lead.get("ads_phrase") or "runs ads that open a WhatsApp chat"), "ADS_SEEN": e(lead.get("ads_seen") or "its ads open a WhatsApp chat"),
        "EXTRA_NOTE": (' <span class="note">' + e(lead["extra_note"]) + "</span>") if lead.get("extra_note") else "",     # footer me alag line (dikhna chahiye, daba nahi)
        "CONTACT_FOR": e(lead.get("contact_for") or project),            # kis ke liye contact publish hai (reseller ke case me project nahi, unki firm)
        "TITLE": e("A short demo for %s | IV Infotech" % project),
        "DESC": e("A short video and a simple example of how %s can reply to WhatsApp enquiries automatically, in about a minute." % project),
    }
    if lead.get("template") in ("template_v2", "template_v3"):
        noticed = chr(10).join('      <li><span class="fi">%d</span><div><b>%s</b><small>%s</small></div></li>' % (i + 1, e(n["text"]), e(n["source"])) for i, n in enumerate(lead["noticed"]))
        logo_html = ""
        if lead.get("lead_logo"):
            logo_html = '<span class="lbox"><img class="lead-logo" src="/p/%s/lead-logo%s" alt="" height="48"></span>' % (slug, Path(lead["lead_logo"]).suffix)
        badge = '<p class="badge">%s<span>A concept for <b>%s</b><small>%s</small></span></p>' % (logo_html, e(project), e(lead["area_line"]))
        values.update({"BADGE_HTML": badge, "NOTICED_HTML": noticed, "STEP1_TEXT": e(lead["step1_text"]), "Q1": e(lead["q1"]), "U1": e(lead["u1"]), "U2": e(lead["u2"]),
                       "CONTACT_SOURCE": e(lead["contact_source"])})
    page = (tpl_dir(lead) / "index.html").read_text(encoding="utf-8")
    for k, v in values.items():
        page = page.replace("{{%s}}" % k, v)
    left = re.findall(r"\{\{[A-Z0-9_]+\}\}", page)
    if left:
        raise SystemExit("unfilled placeholders in %s: %s" % (slug, sorted(set(left))))
    for number in FORBIDDEN_NUMBERS:                   # hard guard: a personal number must never reach a public page
        if number in re.sub(r"\D", "", page):
            raise SystemExit("a personal phone number (%s...) is in the page for %s: refusing to build" % (number[:4], slug))
    return page


def build_one(cfg, lead):
    slug = lead["slug"]
    if not SLUG_RE.match(slug):
        raise SystemExit("bad slug: " + slug)
    out = DIST / slug
    shutil.rmtree(out, ignore_errors=True)
    (out / "fonts").mkdir(parents=True)
    page = fill(cfg, lead)
    (out / "index.html").write_text(page, encoding="utf-8")
    (out / "e.gif").write_bytes(PIXEL)                 # the beacon target: a 43-byte transparent GIF
    (out / "page.css").write_text(lead_css(lead), encoding="utf-8", newline="\n")
    shutil.copy(tpl_dir(lead) / "page.js", out / "page.js")
    if lead.get("lead_logo"):                          # lead ka apna logo (unke apne public site/page se), sirf unke apne page par
        logo = REPO / lead["lead_logo"]
        if not logo.exists():
            raise SystemExit("lead logo missing: %s" % logo)
        shutil.copy(logo, out / ("lead-logo" + logo.suffix))
    shutil.copy(VIDEO_KIT / "brand" / "iv-infotech-logo.png", out / "logo.png")
    for f in ("inter.woff2", "space-grotesk.woff2"):
        shutil.copy(VIDEO_KIT / "fonts" / f, out / "fonts" / f)
    video = ASSETS / lead["video"]
    if not video.exists():
        raise SystemExit("video missing: %s" % video)
    shutil.copy(video, out / "video.mp4")
    r = subprocess.run([FFMPEG, "-y", "-loglevel", "error", "-ss", str(lead.get("poster_at", 7.4)), "-i", str(video), "-frames:v", "1", "-vf", "scale=405:720", "-q:v", "4", str(out / "poster.jpg")], capture_output=True, text=True)
    if r.returncode:
        raise SystemExit("poster failed: " + r.stderr[-300:])
    check(out, slug)
    return out


def check(out, slug):
    """The same promises the console enforces: nothing inline, nothing external, only safe links."""
    page = (out / "index.html").read_text(encoding="utf-8")
    problems = []
    if re.search(r"<[^>]+\sstyle\s*=", page):
        problems.append("inline style attribute")
    if re.search(r"<style\b", page, re.I):
        problems.append("<style> block")
    for m in re.finditer(r"<script\b([^>]*)>", page, re.I):
        if "src=" not in m.group(1):
            problems.append("inline <script>")
    if re.search(r"\son\w+\s*=", page):
        problems.append("inline event handler")
    for m in re.finditer(r'(?:src|href)="([^"]+)"', page):
        u = m.group(1)
        if u.startswith(("/p/%s/" % slug, "#", "mailto:", "tel:", "https://wa.me/", "https://www.ivinfotech.com", "data:,")):
            continue
        problems.append("unexpected link: " + u[:60])
    if "javascript:" in page.lower():
        problems.append("javascript: url")
    if problems:
        raise SystemExit("CHECK FAILED for %s: %s" % (slug, sorted(set(problems))))


def main():
    cfg = json.loads((HERE / "leads.json").read_text(encoding="utf-8"))
    only = sys.argv[1] if len(sys.argv) > 1 else None
    DIST.mkdir(parents=True, exist_ok=True)
    built = []
    for lead in cfg["leads"]:
        if only and lead["key"] != only:
            continue
        out = build_one(cfg, lead)
        size = sum(f.stat().st_size for f in out.rglob("*") if f.is_file())
        built.append(lead)
        print("built %-26s %4d KB  https://sales.ivinfotech.com/p/%s" % (lead["slug"], size // 1024, lead["slug"]))
    pkg = REPO / "agent" / "state" / "pages_pkg.tgz"
    with tarfile.open(pkg, "w:gz") as t:
        for lead in cfg["leads"]:
            if (DIST / lead["slug"]).is_dir():
                t.add(DIST / lead["slug"], arcname=lead["slug"])
    print("package:", pkg, "(%d KB)" % (pkg.stat().st_size // 1024))


if __name__ == "__main__":
    main()
