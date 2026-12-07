# -*- coding: utf-8 -*-
"""Standalone landing page (dist/campaign/<slug>/index.html) ko ivinfotech.com ke Flask template me badalta hai:
- site ka asli navbar / footer / preloader / tracking components include hote hain (logo + baaki pages ke links)
- hamara CSS '#cmp' me scoped + saari classes 'cp-' prefix (Bootstrap/site CSS se takrav na ho)
Output: dist/site/templates/campaign/riverview_heights.html + dist/site/assets/campaign/<slug>/...
"""
import re, shutil
from pathlib import Path

HERE = Path(__file__).parent
SLUG = "rh-7k3q9x"
SRC = (HERE / "dist" / "campaign" / SLUG / "index.html").read_text(encoding="utf-8")
OUT = HERE / "dist" / "site"
TPL = OUT / "templates" / "campaign"
AST = OUT / "assets" / "campaign" / SLUG
TPL.mkdir(parents=True, exist_ok=True)
AST.mkdir(parents=True, exist_ok=True)

css = re.search(r"<style>(.*?)</style>", SRC, re.S).group(1)
body = SRC.split("<body>", 1)[1].rsplit("</body>", 1)[0]
js = re.findall(r"<script>(.*?)</script>", body, re.S)[-1]
sprite = body[: body.index("<script>document.documentElement")].strip()
rest = body[body.index("</script>", body.index("<script>document.documentElement")) + len("</script>"):]
content = rest[: rest.rindex("<script>")].strip()
content = re.sub(r'<div class="top">.*?</div>\n', "", content, count=1, flags=re.S)       # apna brand-bar hatao: site ka navbar aayega

# strip comments (Hinglish developer notes shipped HTML me nahi jani chahiye)
content = re.sub(r"<!--.*?-->", "", content, flags=re.S)
sprite = re.sub(r"<!--.*?-->", "", sprite, flags=re.S)
js = "\n".join(l for l in js.split("\n") if not l.strip().startswith("//"))

# ---------- ids prefix ----------
IDS = ["top", "noticed", "fix", "preview", "compare", "market", "proof", "voices", "how", "video", "faq", "contact", "final", "sticky", "explainer", "vplay",
       "tab-diy", "tab-crm", "tab-fr", "mt-diy", "mt-crm", "mt-fr", "watch"]
for i in IDS:
    content = content.replace(f'id="{i}"', f'id="cp-{i}"').replace(f'href="#{i}"', f'href="#cp-{i}"')
    content = content.replace(f'aria-controls="{i}"', f'aria-controls="cp-{i}"').replace(f'aria-labelledby="{i}"', f'aria-labelledby="cp-{i}"')
    js = js.replace(f"getElementById('{i}')", f"getElementById('cp-{i}')")

# ---------- classes prefix (HTML) ----------
content = re.sub(r'class="([^"]*)"', lambda m: 'class="' + " ".join("cp-" + c for c in m.group(1).split()) + '"', content)

# ---------- asset urls -> Flask static ----------
def st(name):
    return "{{ url_for('static', filename='campaign/" + SLUG + "/" + name + "') }}"
content = content.replace('poster="poster.jpg"', f'poster="{st("poster.jpg")}"').replace('src="explainer.mp4"', f'src="{st("explainer.mp4")}"')
content = re.sub(r'src="img/([a-z]+\.jpg)"', lambda m: f'src="{st("img/" + m.group(1))}"', content)

# ---------- JS ----------
js = js.replace("'.rv'", "'.cp-rv'").replace("classList.add('in')", "classList.add('cp-in')")
js = js.replace("'.seg button'", "'.cp-seg button'").replace("'.mt'", "'.cp-mt'")
js = js.replace("classList.add('hide')", "classList.add('cp-hide')").replace("classList.remove('hide')", "classList.remove('cp-hide')")
js = js.replace("classList.toggle('off'", "classList.toggle('cp-off'")
js = re.sub(r"document\.querySelector\('a\[href=\"#watch\"\]'\)[^\n]*\n", "", js)
# sticky bar: final CTA par bhi chhupe aur uske neeche (site footer par) bhi, taaki footer links na dhake
js = js.replace("e => st.classList.toggle('cp-off', e.isIntersecting)", "e => st.classList.toggle('cp-off', e.isIntersecting || e.boundingClientRect.top < 0)")
assert "boundingClientRect.top < 0" in js, "sticky patch failed"
assert "'.rv'" not in js and ".lang" not in js, "JS cleanup incomplete"


# ---------- CSS scoping ----------
css = re.sub(r"/\*.*?\*/", "", css, flags=re.S)


def prefix_classes(sel):
    return re.sub(r"\.(-?[_a-zA-Z][\w-]*)", lambda m: ".cp-" + m.group(1), sel)


def scope_selector(sel):
    sel = sel.strip()
    if sel in (":root", "html", "body"):
        return "#cmp"
    if sel.startswith(".js "):
        return "#cmp.cp-js " + prefix_classes(sel[4:])
    if sel.startswith("*"):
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


KEYFRAMES = set(re.findall(r"@keyframes\s+([\w-]+)", css))


def scope(s):
    res = []
    for pre, inner in blocks(s):
        if pre.startswith("@media") or pre.startswith("@supports"):
            res.append(f"{pre}{{{scope(inner)}}}")
        elif pre.startswith("@keyframes"):
            name = pre.split()[1]
            res.append(f"@keyframes cp-{name}{{{inner}}}")
        elif pre.startswith("@"):
            res.append(f"{pre}{{{inner}}}")
        else:
            res.append(",".join(scope_selector(x) for x in pre.split(",")) + "{" + inner + "}")
    return "\n".join(res)


scoped = scope(css)


def fix_anim(m):
    val = m.group(2)
    for name in KEYFRAMES:
        val = re.sub(rf"(?<![\w-]){re.escape(name)}(?![\w-])", f"cp-{name}", val)
    return m.group(1) + val


scoped = re.sub(r"(animation(?:-name)?\s*:)([^;}]*)", fix_anim, scoped)
scoped += """
/* site integration: fixed navbar ke neeche hero, site fonts, Bootstrap reboot ke overrides */
#cmp{font-family:Inter,ui-sans-serif,system-ui,-apple-system,"Segoe UI",Roboto,"Noto Sans",Helvetica,Arial,sans-serif}
#cmp h1,#cmp h2,#cmp h3,#cmp h4{font-family:Poppins,Inter,ui-sans-serif,system-ui,sans-serif}
#cmp{margin-top:-26px}
#cmp .cp-hero{padding-top:36px}
@media (min-width:960px){#cmp{margin-top:-30px}#cmp .cp-hero{padding-top:48px}}
#cmp h1,#cmp h2,#cmp h3,#cmp h4{margin-top:0;color:inherit;font-weight:800}
#cmp .cp-hero h1{font-size:clamp(2rem,8.6vw,3.3rem);margin:18px 0 16px;line-height:1.08}
#cmp .cp-hero h1 em{display:inline-block;padding-right:.14em;margin-right:-.06em}
#cmp .cp-eyebrow{color:var(--blue-d)}
#cmp p{margin-bottom:0}
#cmp a{text-decoration:none}
#cmp .cp-legal a,#cmp .cp-final a[href^="mailto"]{text-decoration:underline}
#cmp details summary{color:inherit}
"""

SEO = "https://www.ivinfotech.com/assets/campaign/" + SLUG + "/og.png"
template = f"""<!DOCTYPE html>
<html lang="en">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <meta http-equiv="X-UA-Compatible" content="IE=edge">
    <title>Riverview Heights: a free sample prepared for Shree Infra | IV Infotech</title>
    <meta name="description" content="A free sample project page and lead board for Riverview Heights, prepared by IV Infotech from public information.">
    {{#- Yeh page sirf us lead ke liye hai jisko link bheja gaya hai: search engines se door (noindex) -#}}
    <meta name="robots" content="noindex, nofollow, noarchive">
    <meta property="og:type" content="website">
    <meta property="og:site_name" content="IV Infotech">
    <meta property="og:title" content="Riverview Heights: a free sample prepared for Shree Infra">
    <meta property="og:description" content="Every Riverview Heights enquiry, tracked all the way to a site visit.">
    <meta property="og:image" content="{SEO}">
    <meta name="twitter:card" content="summary_large_image">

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
    <link rel="stylesheet" href="{{{{ url_for('static', filename='css/style.min.css') }}}}">
    <style>html{{scroll-padding-bottom:96px}}</style>
    <style>
{{% raw %}}
{scoped}
{{% endraw %}}
    </style>
    <script src="https://unpkg.com/@lottiefiles/lottie-player@2.0.8/dist/lottie-player.js" async></script>
{{% include 'components/tracking_head.html' %}}
</head>

<body>
{{% include 'components/tracking_body.html' %}}
    {{%- include 'components/preloader.html' %}}
    {{%- include 'components/navbar.html' %}}

{sprite}

    <main id="cmp">
<script>document.getElementById('cmp').classList.add('cp-js')</script>
{content}
    </main>

    {{%- include 'components/footer.html' %}}

    <script>window.AOS = window.AOS || {{ init: function () {{}}, refresh: function () {{}}, refreshHard: function () {{}} }};</script>
    <script src="https://cdn.jsdelivr.net/npm/bootstrap@5.3.3/dist/js/bootstrap.bundle.min.js" defer></script>
    <script src="{{{{ url_for('static', filename='js/main.min.js') }}}}" defer></script>
    <script>
{{% raw %}}
{js}
{{% endraw %}}
    </script>
</body>
</html>
"""
(TPL / "riverview_heights.html").write_text(template, encoding="utf-8")

# assets
for name in ("explainer.mp4", "poster.jpg", "og.png"):
    shutil.copy2(HERE / "dist" / "campaign" / SLUG / name, AST / name)
shutil.copytree(HERE / "dist" / "campaign" / SLUG / "img", AST / "img", dirs_exist_ok=True)
print("template", (TPL / "riverview_heights.html").stat().st_size // 1024, "KB; assets ->", AST)
print("keyframes renamed:", sorted(KEYFRAMES))
