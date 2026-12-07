# -*- coding: utf-8 -*-
"""Lead landing pages ko ivinfotech.com ke Flask site ke andar chalne layak banata hai: https://www.ivinfotech.com/campaign/<slug>
(wahi tareeka jo pehle se live page /campaign/rh-7k3q9x ka hai: site ka asli navbar / footer / preloader / tracking components include hote hain.)

  python agent/pages/build_site_pages.py            sab leads
  python agent/pages/build_site_pages.py pride      ek lead (leads.json ka `key`)

Input : agent/pages/template (index.html, page.css, page.js) + agent/pages/leads.json  (build_pages.py ka hi source, wahi texts)
Output: agent/state/site_dist/templates/campaign/lead_<key>.html          (Jinja template, site ke components include karta hai)
        agent/state/site_dist/assets/campaign/<slug>/{page.css,page.js,video.mp4,poster.jpg,fonts/}
        agent/state/site_dist/pages.json                                   ({slug: template}; server script isse CAMPAIGN_PAGES me jodta hai)
        agent/state/site_pages_pkg.tgz                                     (upload package: agent/deploy/vps_site_pages.sh yahi lagata hai)
Site par Bootstrap + style.min.css pehle se load hote hain, isliye: CSS '#cmp' me scoped, saari classes/ids 'cp-' prefix, fonts ke naam alag (CP Inter / CP Grotesk)."""
import hashlib
import json
import re
import shutil
import sys
import tarfile
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import build_pages as bp  # noqa: E402  (same folder: fill() + build_one() + FFMPEG poster)
import build_email_assets as bea  # noqa: E402  (email ke liye logo.png + email_banner.jpg, har page ke assets me)

OUT = bp.REPO / "agent" / "state" / "site_dist"
PKG = bp.REPO / "agent" / "state" / "site_pages_pkg.tgz"
KEY_RE = re.compile(r"^[a-z0-9_]{2,30}$")


# ---------------------------------------------------------------- CSS: '#cmp' me scope + 'cp-' classes
def prefix_classes(sel):
    return re.sub(r"\.(-?[_a-zA-Z][\w-]*)", lambda m: ".cp-" + m.group(1), sel)


def scope_selector(sel):
    sel = sel.strip()
    if sel == "html":
        return None                                   # page-level settings site ke apne hain
    if sel in (":root", "body"):
        return "#cmp"
    m = re.match(r"^body(\[[^\]]+\])\s*(.*)$", sel)    # body[data-tone="luxury"] .x  ->  #cmp[data-tone="luxury"] .cp-x
    if m:
        return "#cmp" + m.group(1) + ((" " + prefix_classes(m.group(2))) if m.group(2) else "")
    if sel.startswith("*") or sel.startswith(":"):
        return "#cmp " + sel
    return "#cmp " + prefix_classes(sel)


def blocks(s):
    out, i, n = [], 0, len(s)
    while i < n:
        j = s.find("{", i)
        if j < 0:
            break
        depth, k = 1, j + 1
        while k < n and depth:
            depth += (s[k] == "{") - (s[k] == "}")
            k += 1
        out.append((s[i:j].strip(), s[j + 1:k - 1]))
        i = k
    return out


def scope_css(css):
    res = []
    for pre, inner in blocks(css):
        if pre.startswith("@media") or pre.startswith("@supports"):
            body = scope_css(inner)
            if body:
                res.append("%s{%s}" % (pre, body))
        elif pre.startswith("@"):
            res.append("%s{%s}" % (pre, inner))
        else:
            sels = [scope_selector(x) for x in pre.split(",")]
            sels = [x for x in sels if x]
            if sels:
                res.append(",".join(sels) + "{" + inner + "}")
    return "\n".join(res)


TONE_BG = {"corporate": "#FBF8F1", "volume": "#F5F8FE", "launch": "#F3FAF8", "luxury": "#0E1730", "clay": "#EEF1F8"}   # page.css ke --bg ke saath same rakhna

SITE_CSS = """
/* site integration: Bootstrap / style.min.css ke heading colour aur fixed navbar ke overrides */
#cmp h1,#cmp h2,#cmp h3{color:inherit}
#cmp [id]{scroll-margin-top:92px}
#cmp .cp-foot{padding-bottom:36px}
#cmp-tail{display:flow-root;padding:0 0 24px}   /* flow-root: site footer ka margin-top bahar nikal kar safed patti na banaye */

#cmp{margin-top:-26px;margin-bottom:0}   /* site ke includes (BOM wale component files) main se pehle ek khali 26px line banate hain: pilot page ki tarah wo cancel */
#cmp .cp-hero{padding-top:56px}
@media (min-width:960px){#cmp{margin-top:-30px}#cmp .cp-hero{padding-top:44px}}
"""


# v3 (clay) pages sit inside the site shell, so the site footer is included. Its phone line is the owner's PERSONAL number, which must never be shown on a lead page (owner rule 2026-10-16):
# hide that one line (and the shared footer's info@ line: replies must reach the Resend From mailbox, owner 2026-10-22) on these pages only (":has" for modern browsers, plus a plain rule for the link itself; the site footer file is shared and stays untouched).
SITE_CSS_V3 = """
#cmp-tail .footer-connect-item:has(a[href^="tel:"]){display:none}
#cmp-tail a[href^="tel:"]{display:none}
#cmp-tail .footer-connect-item:has(a[href^="mailto:"]){display:none}
#cmp-tail a[href^="mailto:"]{display:none}
"""


def build_css(css):
    css = re.sub(r"/\*.*?\*/", "", css, flags=re.S)
    css = css.replace('"Space Grotesk"', '"CP Grotesk"').replace('"Inter"', '"CP Inter"')   # site ke Google Fonts "Inter" se naam na takraye
    tail = "".join('#cmp-tail[data-tone="%s"]{background:%s}\n' % (t, bg) for t, bg in TONE_BG.items())   # site footer ke piche/upar safed patti na dikhe
    return "/* IV Infotech lead page: scoped under #cmp (auto-generated by agent/pages/build_site_pages.py) */\n" + scope_css(css) + "\n" + SITE_CSS + tail


# ---------------------------------------------------------------- HTML: ids/classes prefix, site paths
def to_site_inner(page, slug):
    def grab(pat):
        m = re.search(pat, page, re.S)
        if not m:
            raise SystemExit("template structure changed: " + pat)
        return m
    sprite = grab(r'<svg width="0".*?</svg>').group(0)
    main = grab(r'<main id="main">(.*?)</main>').group(1)
    foot = grab(r'<footer class="foot">(.*?)</footer>').group(1)
    sticky = grab(r'<div class="sticky" id="sticky">.*?</div>').group(0)
    skip = grab(r'<a class="skip" href="#main">.*?</a>').group(0)
    inner = "\n".join([skip, sprite, '<div id="main">' + main + "</div>", '<div class="foot">' + foot + "</div>", sticky])
    inner = re.sub(r"<!--.*?-->", "", inner, flags=re.S)
    ids = set(re.findall(r'\sid="([^"]+)"', inner))
    for i in sorted(ids, key=len, reverse=True):
        inner = inner.replace('id="%s"' % i, 'id="cp-%s"' % i).replace('href="#%s"' % i, 'href="#cp-%s"' % i)
    inner = re.sub(r'\sfor="([^"]+)"', lambda m: ' for="%s"' % " ".join("cp-" + t for t in m.group(1).split()), inner)
    inner = re.sub(r'class="([^"]*)"', lambda m: 'class="%s"' % " ".join("cp-" + c for c in m.group(1).split()), inner)
    inner = inner.replace("/p/%s/" % slug, "/assets/campaign/%s/" % slug)
    if re.search(r"\{\{|\{%|\{#", inner):
        raise SystemExit("Jinja delimiter inside page content - refusing")
    return inner


def to_site_js(js):
    a = 'var $ = function (id) { return document.getElementById(id); };'
    assert a in js, "page.js structure changed (id helper)"
    js = js.replace(a, 'var $ = function (id) { return document.getElementById("cp-" + id); };')
    # classList.add/remove/toggle("name") ke sab naam par cp- prefix (CSS me bhi cp- hai)
    js, n = re.subn(r'classList\.(add|remove|toggle)\("([a-z-]+)"', lambda m: 'classList.%s("cp-%s"' % (m.group(1), m.group(2)), js)
    assert n >= 3, "expected class toggles in page.js, found %d" % n
    return js


TEMPLATE = """<!DOCTYPE html>
<html lang="en">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0, viewport-fit=cover">
    <meta http-equiv="X-UA-Compatible" content="IE=edge">
    <title>@@TITLE@@</title>
    <meta name="description" content="@@DESC@@">
    {#- Yeh page sirf us lead ke liye hai jisko link bheja gaya hai: search engines se door (noindex) -#}
    <meta name="robots" content="noindex, nofollow, noarchive">
    <meta property="og:type" content="website">
    <meta property="og:site_name" content="IV Infotech">
    <meta property="og:title" content="@@TITLE@@">
    <meta property="og:description" content="@@DESC@@">

    <link rel="apple-touch-icon" sizes="180x180" href="/assets/images/favicon/apple-touch-icon.png">
    <link rel="icon" type="image/png" sizes="32x32" href="/assets/images/favicon/favicon-32x32.png">
    <link rel="icon" type="image/png" sizes="16x16" href="/assets/images/favicon/favicon-16x16.png">
    <link rel="shortcut icon" href="/assets/images/favicon/favicon.ico">

    <link rel="preconnect" href="https://fonts.googleapis.com">
    <link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>
    <link rel="preconnect" href="https://cdn.jsdelivr.net">
    <link rel="preconnect" href="https://cdnjs.cloudflare.com">
    <link href="https://cdn.jsdelivr.net/npm/bootstrap@5.3.3/dist/css/bootstrap.min.css" rel="stylesheet">
    <link href="https://cdnjs.cloudflare.com/ajax/libs/font-awesome/6.4.0/css/all.min.css" rel="stylesheet">
    <link href="https://fonts.googleapis.com/css2?family=Poppins:wght@400;500;600;700;800&family=Inter:wght@400;500;600;700;800&display=swap" rel="stylesheet">
    <link rel="stylesheet" href="{{ url_for('static', filename='css/style.min.css') }}">
    <link rel="preload" href="/assets/campaign/@@SLUG@@/fonts/inter.woff2" as="font" type="font/woff2" crossorigin>
    <link rel="stylesheet" href="/assets/campaign/@@SLUG@@/page.css?v=@@CSSV@@">
    <style>html{scroll-padding-bottom:96px}</style>
    <script src="https://unpkg.com/@lottiefiles/lottie-player@2.0.8/dist/lottie-player.js" async></script>
{% include 'components/tracking_head.html' %}
</head>

<body>
{% include 'components/tracking_body.html' %}
    {%- include 'components/preloader.html' %}
    {%- include 'components/navbar.html' %}

    <main id="cmp" data-tone="@@TONE@@">
@@INNER@@
    </main>

    <div id="cmp-tail" data-tone="@@TONE@@">
    {%- include 'components/footer.html' %}
    </div>

    <script>window.AOS = window.AOS || { init: function () {}, refresh: function () {}, refreshHard: function () {} };</script>
    <script src="https://cdn.jsdelivr.net/npm/bootstrap@5.3.3/dist/js/bootstrap.bundle.min.js" defer></script>
    <script src="{{ url_for('static', filename='js/main.min.js') }}" defer></script>
    <script src="/assets/campaign/@@SLUG@@/page.js?v=@@JSV@@" defer></script>
</body>
</html>
"""


TEMPLATE_V2 = """<!DOCTYPE html>
<html lang="en">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0, viewport-fit=cover">
    <title>@@TITLE@@</title>
    <meta name="description" content="@@DESC@@">
    <meta name="robots" content="noindex, nofollow, noarchive">
    <meta property="og:type" content="website">
    <meta property="og:site_name" content="IV Infotech">
    <meta property="og:title" content="@@TITLE@@">
    <meta property="og:description" content="@@DESC@@">
    <link rel="icon" type="image/png" sizes="32x32" href="/assets/images/favicon/favicon-32x32.png">
    <link rel="shortcut icon" href="/assets/images/favicon/favicon.ico">
    <link rel="preload" href="/assets/campaign/@@SLUG@@/fonts/inter.woff2" as="font" type="font/woff2" crossorigin>
    <link rel="stylesheet" href="/assets/campaign/@@SLUG@@/page.css?v=@@CSSV@@">
    <style>html,body{margin:0;background:#FBF9F4}html{scroll-padding-bottom:96px}</style>
</head>
<body>
    {#- standalone-v2: yeh page jaan-boojh kar site ka navbar/footer/tracking include nahi karta (vps_site_pages.sh is marker ko check karta hai) -#}
    <main id="cmp" data-tone="@@TONE@@">
@@INNER@@
    </main>
    <script src="/assets/campaign/@@SLUG@@/page.js?v=@@JSV@@" defer></script>
</body>
</html>
"""

OG_V3 = [
    '<meta property="og:url" content="https://www.ivinfotech.com/campaign/@@SLUG@@">',
    '<meta property="og:image" content="https://www.ivinfotech.com/assets/campaign/@@SLUG@@/email_banner.jpg">',
    '<meta property="og:image:width" content="1088">',
    '<meta property="og:image:height" content="544">',
    '<meta name="twitter:card" content="summary_large_image">',
]


SITE_CSS_V2 = """
/* v2 pages are standalone inside the site route: no site navbar, footer, Bootstrap or tracking (own counter only) */
#cmp [id]{scroll-margin-top:16px}
"""


def build_css_v2(css):
    css = re.sub(r"/\*.*?\*/", "", css, flags=re.S)
    css = css.replace('"Space Grotesk"', '"CP Grotesk"').replace('"Inter"', '"CP Inter"')
    return "/* IV Infotech lead page v2: scoped under #cmp (auto-generated by agent/pages/build_site_pages.py) */\n" + scope_css(css) + "\n" + SITE_CSS_V2


def to_site_inner_v2(page, slug):
    """Same as to_site_inner, plus the slim IV header (the v2 pages carry their own header and compact footer)."""
    inner = to_site_inner(page, slug)
    head = re.search(r'<header class="top">.*?</header>', page, re.S)
    if not head:
        raise SystemExit("template_v2 structure changed: header")
    h = head.group(0)
    h = re.sub(r"<!--.*?-->", "", h, flags=re.S)
    h = re.sub(r'class="([^"]*)"', lambda m: 'class="%s"' % " ".join("cp-" + c for c in m.group(1).split()), h)
    h = h.replace("/p/%s/" % slug, "/assets/campaign/%s/" % slug)
    return inner.replace('<div id="cp-main">', h + '\n<div id="cp-main">', 1) if '<div id="cp-main">' in inner else h + "\n" + inner


def build_one(cfg, lead):
    slug, key = lead["slug"], lead["key"]
    if not (bp.SLUG_RE.match(slug) and KEY_RE.match(key)):
        raise SystemExit("bad slug/key: %s / %s" % (slug, key))
    bp.build_one(cfg, lead)                                    # standalone build + uski self-checks; video/poster/fonts yahin se lete hain
    src = bp.DIST / slug
    page = (src / "index.html").read_text(encoding="utf-8")
    v2 = lead.get("template") == "template_v2"
    css = (build_css_v2 if v2 else build_css)(bp.lead_css(lead))
    if lead.get("template") == "template_v3":
        css += SITE_CSS_V3
    js = to_site_js((bp.tpl_dir(lead) / "page.js").read_text(encoding="utf-8"))
    inner = (to_site_inner_v2 if v2 else to_site_inner)(page, slug)
    title = re.search(r"<title>(.*?)</title>", page, re.S).group(1)
    desc = re.search(r'<meta name="description" content="(.*?)">', page, re.S).group(1)

    assets = OUT / "assets" / "campaign" / slug
    shutil.rmtree(assets, ignore_errors=True)
    (assets / "fonts").mkdir(parents=True)
    (assets / "page.css").write_text(css, encoding="utf-8", newline="\n")
    (assets / "page.js").write_text(js, encoding="utf-8", newline="\n")
    for f in ("video.mp4", "poster.jpg", "e.gif"):
        shutil.copy(src / f, assets / f)
    for f in src.glob("lead-logo.*"):
        shutil.copy(f, assets / f.name)
    for f in ("inter.woff2", "space-grotesk.woff2"):
        shutil.copy(src / "fonts" / f, assets / "fonts" / f)

    tpl = TEMPLATE_V2 if v2 else TEMPLATE
    if lead.get("template") == "template_v3":
        # WhatsApp / social link preview: when the page link is pasted in a chat it shows the video poster with a play button (email_banner.jpg, 1088x544) + title,
        # so the lead sees "a video card" before opening the page (owner 2026-10-22: the video must come first). The fetch by WhatsApp's bot is filtered out of the engagement counts.
        nl = chr(10)
        og = nl.join("    " + m for m in OG_V3)
        tpl = tpl.replace('<meta property="og:description" content="@@DESC@@">', '<meta property="og:description" content="@@DESC@@">' + nl + og)

    for k, v in {"TITLE": title, "DESC": desc, "SLUG": slug, "TONE": "clay" if lead.get("template") == "template_v3" else lead["tone"], "INNER": inner,
                 "CSSV": hashlib.sha1(css.encode()).hexdigest()[:8], "JSV": hashlib.sha1(js.encode()).hexdigest()[:8]}.items():
        tpl = tpl.replace("@@%s@@" % k, v)
    if "@@" in tpl:
        raise SystemExit("unfilled token in site template for " + slug)
    check(tpl, slug)
    name = "campaign/lead_%s.html" % key
    (OUT / "templates" / "campaign").mkdir(parents=True, exist_ok=True)
    (OUT / "templates" / name).write_text(tpl, encoding="utf-8", newline="\n")
    return name


def check(tpl, slug):
    for number in bp.FORBIDDEN_NUMBERS:
        if number in re.sub(r"\D", "", tpl):
            raise SystemExit("a personal phone number (%s...) is in the final page for %s: refusing" % (number[:4], slug))
    """Site wale page ke liye wahi vaade: sirf apne assets / safe links, koi javascript: ya inline handler nahi."""
    body = tpl.split("<main id=\"cmp\"", 1)[1].split("</main>", 1)[0]
    problems = []
    if re.search(r"\son\w+\s*=", body) or "javascript:" in body.lower():
        problems.append("inline handler / javascript: url")
    if re.search(r"<script\b", body, re.I) or re.search(r"<style\b", body, re.I):
        problems.append("script/style inside page body")
    for m in re.finditer(r'(?:src|href)="([^"]+)"', body):
        u = m.group(1)
        if u.startswith(("/assets/campaign/%s/" % slug, "#cp-", "mailto:", "tel:", "https://wa.me/", "https://www.ivinfotech.com")):
            continue
        problems.append("unexpected link: " + u[:60])
    ids = set(re.findall(r'\sid="([^"]+)"', body))
    for m in re.finditer(r'href="#([^"]+)"', body):
        if m.group(1) not in ids:
            problems.append("anchor without target: #" + m.group(1))
    if re.search(r'\sclass="(?:[^"]*\s)?(?!cp-)[^"\s]+', body) or re.search(r'\sid="(?!cp-)', body):
        problems.append("class/id without cp- prefix")
    if problems:
        raise SystemExit("SITE CHECK FAILED for %s: %s" % (slug, sorted(set(problems))))


def main():
    cfg = json.loads((bp.HERE / "leads.json").read_text(encoding="utf-8"))
    only = sys.argv[1] if len(sys.argv) > 1 else None
    pages = {}
    for lead in cfg["leads"]:
        if only and lead["key"] != only:
            continue
        pages[lead["slug"]] = build_one(cfg, lead)
        size = sum(f.stat().st_size for f in (OUT / "assets" / "campaign" / lead["slug"]).rglob("*") if f.is_file())
        print("built %-26s %4d KB  https://www.ivinfotech.com/campaign/%s" % (lead["slug"], size // 1024, lead["slug"]))
    if only:                                                   # sirf ek lead banaya: manifest me baaki bhi rakho jo pehle se bane hain
        old = OUT / "pages.json"
        keep = json.loads(old.read_text(encoding="utf-8"))["pages"] if old.exists() else {}
        keep.update(pages)
        pages = keep
    (OUT / "pages.json").write_text(json.dumps({"pages": pages}, indent=2), encoding="utf-8", newline="\n")
    bea.main()                                                 # email images (poster + play button, logo): tar banne se PEHLE, taaki package me aayein
    with tarfile.open(PKG, "w:gz") as t:
        t.add(OUT / "templates", arcname="templates")
        t.add(OUT / "assets", arcname="assets")
        t.add(OUT / "pages.json", arcname="pages.json")
    print("package:", PKG, "(%d KB), pages: %d" % (PKG.stat().st_size // 1024, len(pages)))


if __name__ == "__main__":
    main()
