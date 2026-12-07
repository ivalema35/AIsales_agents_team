# -*- coding: utf-8 -*-
"""email_theme.py - the designed first-touch email (HTML + a plain-text copy), built ONLY from the approved text.

The owner approves the body text (propose.py shows it and hashes it). That text may contain a few markup lines; the HTML is a pure function of
those lines + the footer, so the designed email can never say more than the approved text (every visible word, including the section titles, comes from it):
  [theme: volume]                          (first line) colours: volume | corporate | launch | luxury
  [hero] EYEBROW | HEADLINE | SUBLINE      the dark title panel at the top (eyebrow and subline optional: "| HEADLINE" / "EYEBROW | HEADLINE")
  [image] SRC | HREF | ALT                 a banner image (the video poster with a play button) that links to HREF (https only)
  [button] LABEL | URL                     a call-to-action pill button (https only); wa.me links get the WhatsApp colour
  [facts] TITLE                            numbered fact cards, one per following line:   - FACT | SOURCE
  [steps] TITLE                            up to 4 small tiles, one per following line:  - TILE TITLE | TILE TEXT
  [sign] NAME | ROLE                       the sign-off block (role optional)
  any other paragraph (blank-line separated) is body text
In the plain-text copy a button is "LABEL: URL", an image is "ALT: HREF", facts / steps become lists. Every text is HTML-escaped, every link must be https, nothing else is rendered.
Email-safe HTML (2026-10-23 redesign: modern card layout): tables, inline styles, 600 px card, one small <style> block with only @media rules (phones + dark mode),
readable with images blocked (alt text + real buttons), Outlook-safe pill buttons (colour and padding on the cell)."""
import html
import re

FONT = "font-family:-apple-system,BlinkMacSystemFont,'Segoe UI',Roboto,Helvetica,Arial,sans-serif;"
THEMES = {          # accent colours follow the landing-page tones (agent/pages/template_v3/page.css); hero = the dark title panel
    "volume":    {"bg": "#EEF2FB", "accent": "#1D4ED8", "soft": "#E8EEFC", "ink": "#14213D", "btn": "#1D4ED8", "btn_ink": "#FFFFFF", "wa": "#0A7A6B", "wa_ink": "#FFFFFF",
                  "hero": "#14307A", "hero_ink": "#FFFFFF", "hero_sub": "#D3DDF8", "chip": "#2B4799"},
    "corporate": {"bg": "#EEF1F8", "accent": "#0F5132", "soft": "#E8F1EC", "ink": "#14213D", "btn": "#0F5132", "btn_ink": "#FFFFFF", "wa": "#0A7A6B", "wa_ink": "#FFFFFF",
                  "hero": "#0F3D2A", "hero_ink": "#FFFFFF", "hero_sub": "#CFE3D8", "chip": "#25593F"},
    "launch":    {"bg": "#ECF6F4", "accent": "#0F766E", "soft": "#DCF2EC", "ink": "#14213D", "btn": "#0F766E", "btn_ink": "#FFFFFF", "wa": "#0A7A6B", "wa_ink": "#FFFFFF",
                  "hero": "#0B4F49", "hero_ink": "#FFFFFF", "hero_sub": "#C7E6E1", "chip": "#1F6A63"},
    "luxury":    {"bg": "#0B1226", "accent": "#B58E32", "soft": "#F3EEE0", "ink": "#14213D", "btn": "#14213D", "btn_ink": "#F4F1E8", "wa": "#B58E32", "wa_ink": "#14213D",
                  "hero": "#14213D", "hero_ink": "#F4F1E8", "hero_sub": "#C9CFE2", "chip": "#2A3961"},
}
TAGS = "theme|image|button|hero|facts|steps|sign"
MARK_RE = re.compile(r"^\[(%s)[:\]]" % TAGS, re.M)
HTTPS_RE = re.compile(r"^https://[A-Za-z0-9\-._~:/?#\[\]@!$&()*+,;=%]+$")      # plain ASCII URL characters only: no look-alike Unicode, quotes, spaces, < >


def _clean(body):
    """A file saved by Notepad / PowerShell can start with an invisible BOM; it must not hide the [theme: ...] line (review 2026-10-16)."""
    return (body or "").lstrip("﻿").replace("\r\n", "\n")


def has_markup(body):
    return bool(MARK_RE.search(_clean(body)))


def _items(lines, parts, limits, what):
    """'- a | b' lines -> [(a, b)]; 1 to 6 items; every part clipped by `limits` (an over-long text is refused, not silently cut)."""
    out = []
    for line in lines:
        if not line.startswith("- "):
            raise ValueError("every line of a [%s] block must start with '- ': %s" % (what, line[:40]))
        bits = [x.strip() for x in line[2:].split("|")]
        if not bits[0] or len(bits) > parts:
            raise ValueError("a [%s] line needs %d parts at most: %s" % (what, parts, line[:50]))
        bits += [""] * (parts - len(bits))
        if any(len(b) > lim for b, lim in zip(bits, limits)):
            raise ValueError("a [%s] line is too long: %s" % (what, line[:50]))
        out.append(tuple(bits))
    if not 1 <= len(out) <= 6:
        raise ValueError("a [%s] block needs 1 to 6 lines" % what)
    return out


def parse(body):
    """body text -> (theme name, [blocks]); a block is ("p", text) | ("button", label, url) | ("image", src, href, alt) | ("hero", eyebrow, headline, sub) |
    ("facts", title, [(fact, source)]) | ("steps", title, [(title, text)]) | ("sign", name, role). Bad lines raise ValueError."""
    theme, blocks = "corporate", []
    for chunk in re.split(r"\n\s*\n", _clean(body).strip()):
        chunk = chunk.strip()
        if not chunk:
            continue
        m = re.match(r"^\[theme:\s*([a-z]+)\s*\]\s*$", chunk)
        if m:
            if m.group(1) not in THEMES:
                raise ValueError("unknown theme: " + m.group(1))
            theme = m.group(1)
            continue
        m = re.match(r"^\[button\]\s*(.+?)\s*\|\s*(\S+)\s*$", chunk)
        if m:
            if not HTTPS_RE.match(m.group(2)) or len(m.group(1)) > 60:
                raise ValueError("a button needs a short label and an https link")
            blocks.append(("button", m.group(1), m.group(2)))
            continue
        m = re.match(r"^\[image\]\s*(\S+)\s*\|\s*(\S+)\s*\|\s*(.+?)\s*$", chunk)
        if m:
            if not (HTTPS_RE.match(m.group(1)) and HTTPS_RE.match(m.group(2))) or len(m.group(3)) > 120:
                raise ValueError("an image needs https links and a short alt text")
            blocks.append(("image", m.group(1), m.group(2), m.group(3)))
            continue
        m = re.match(r"^\[hero\]\s*(.+)$", chunk)
        if m and "\n" not in chunk:
            bits = [x.strip() for x in m.group(1).split("|")]
            if len(bits) == 1:
                bits = ["", bits[0], ""]
            elif len(bits) == 2:
                bits = [bits[0], bits[1], ""]
            if len(bits) != 3 or not bits[1] or len(bits[0]) > 60 or len(bits[1]) > 140 or len(bits[2]) > 240:
                raise ValueError("a [hero] line is: EYEBROW | HEADLINE | SUBLINE (headline required, short)")
            blocks.append(("hero", bits[0], bits[1], bits[2]))
            continue
        m = re.match(r"^\[(facts|steps)\]\s*(.+?)\s*\n(- .*(?:\n- .*)*)$", chunk)
        if m:
            kind, title, rest = m.group(1), m.group(2), m.group(3).split("\n")
            if len(title) > 60:
                raise ValueError("a [%s] title is too long" % kind)
            if kind == "facts":
                blocks.append(("facts", title, _items(rest, 2, (200, 120), "facts")))
            else:
                items = _items(rest, 2, (40, 160), "steps")
                if len(items) > 4:
                    raise ValueError("a [steps] block takes at most 4 tiles")
                blocks.append(("steps", title, items))
            continue
        m = re.match(r"^\[sign\]\s*(.+?)(?:\s*\|\s*(.+?))?\s*$", chunk)
        if m and "\n" not in chunk:
            if len(m.group(1)) > 60 or len(m.group(2) or "") > 80:
                raise ValueError("a [sign] line is too long")
            blocks.append(("sign", m.group(1), m.group(2) or ""))
            continue
        if chunk.startswith("["):
            raise ValueError("unknown markup line: " + chunk[:40])
        if re.search(r"(?m)^\[(?:%s)[:\]]" % TAGS, chunk):
            # a markup line glued to a paragraph would be sent as literal text although the owner was told it becomes a button / image
            raise ValueError("a [theme] / [image] / [button] / [hero] / [facts] / [steps] / [sign] line must stand alone: leave a blank line before and after it")
        blocks.append(("p", chunk))
    return theme, blocks


def render_text(blocks):
    out = []
    for b in blocks:
        if b[0] == "p":
            out.append(b[1])
        elif b[0] == "button":
            out.append("%s:\n%s" % (b[1], b[2]))
        elif b[0] == "image":
            out.append("%s:\n%s" % (b[3], b[2]))
        elif b[0] == "hero":
            out.append("\n".join(x for x in (b[1], b[2], b[3]) if x))
        elif b[0] == "facts":
            out.append("%s:\n%s" % (b[1], "\n".join("- %s%s" % (f, " (%s)" % s if s else "") for f, s in b[2])))
        elif b[0] == "steps":
            out.append("%s:\n%s" % (b[1], "\n".join("%d. %s: %s" % (i, t, x) if x else "%d. %s" % (i, t) for i, (t, x) in enumerate(b[2], start=1))))
        else:                                                                    # sign
            out.append("\n".join(x for x in (b[1], b[2]) if x))
    return "\n\n".join(out)


def _esc(text):
    return html.escape(text, quote=True)


def logo_url(blocks):
    """The header logo: derived from the first /campaign/<slug> link of the approved text (same host). propose.py lists it for the owner too."""
    for b in blocks:
        for part in b[1:]:
            m = re.search(r"^(https://[^/]+)/campaign/([a-z0-9-]+)", str(part))
            if m:
                return "%s/assets/campaign/%s/logo.png" % (m.group(1), m.group(2))
    return ""


_logo_url = logo_url


def asset_urls(blocks):
    """Every image the HTML will load: the banner image(s) of the approved text + the derived logo (no duplicates, in order)."""
    urls = [b[1] for b in blocks if b[0] == "image"]
    logo = logo_url(blocks)
    if logo:
        urls.append(logo)
    out = []
    for u in urls:
        if u not in out:
            out.append(u)
    return out


HEAD_STYLE = (
    "<style>"
    "@media only screen and (max-width:620px){.px{padding-left:20px!important;padding-right:20px!important}.hero-td{padding:28px 20px 30px!important}"
    ".h1{font-size:26px!important}.stack{display:block!important;width:100%!important;box-sizing:border-box;margin:0 0 10px!important}.sp{display:none!important}.outer{padding:12px 8px!important}}"
    "@media (prefers-color-scheme:dark){body,.bg{background:#0B1020!important}.card{background:#151B2D!important}.t{color:#EEF1F8!important}.m{color:#A9B2C7!important}"
    ".tile{background:#1E2742!important}.ft{background:#10162A!important}.ac{color:#8FD9B4!important}}"
    "</style>")


def render_html(blocks, theme, footer_lines, title="A short video for you"):
    t = THEMES[theme]
    rows = []
    first_text = ""

    def row(inner, pad="0 32px"):
        rows.append('<tr><td class="px" style="padding:%s;">%s</td></tr>' % (pad, inner))

    for b in blocks:
        if b[0] == "hero":
            eyebrow = ('<span style="display:inline-block;padding:6px 12px;border-radius:999px;background:%s;%sfont-size:12px;font-weight:700;letter-spacing:.07em;text-transform:uppercase;color:%s;">%s</span>'
                       % (t["chip"], FONT, t["hero_ink"], _esc(b[1]))) if b[1] else ""
            sub = '<p style="margin:12px 0 0;%sfont-size:16px;line-height:1.55;color:%s;">%s</p>' % (FONT, t["hero_sub"], _esc(b[3])) if b[3] else ""
            rows.append('<tr><td class="hero-td" bgcolor="%s" style="background:%s;padding:34px 32px 36px;">%s<h1 class="h1" style="margin:%s 0 0;%sfont-size:31px;line-height:1.14;font-weight:800;letter-spacing:-.6px;color:%s;">%s</h1>%s</td></tr>'
                        % (t["hero"], t["hero"], eyebrow, "16px" if eyebrow else "0", FONT, t["hero_ink"], _esc(b[2]), sub))
            first_text = first_text or b[3] or b[2]
        elif b[0] == "p":
            if len(b[1]) >= 60:                      # the preview line mail apps show: skip a short greeting ("Hello X team,") and use the first real sentence
                first_text = first_text or b[1]
            row('<p class="t" style="margin:0;%sfont-size:16px;line-height:1.65;color:%s;">%s</p>' % (FONT, t["ink"], _esc(b[1]).replace("\n", "<br>")), "10px 32px 6px")
        elif b[0] == "button":
            wa = "wa.me/" in b[2]
            bg, ink = (t["wa"], t["wa_ink"]) if wa else (t["btn"], t["btn_ink"])
            # bgcolor + mso-padding-alt on the cell: Outlook desktop (Word engine) ignores padding on <a>, so the cell carries the colour and the size there
            row('<table role="presentation" cellpadding="0" cellspacing="0"><tr><td bgcolor="%s" style="border-radius:999px;background:%s;mso-padding-alt:14px 26px;">'
                '<a href="%s" style="display:inline-block;padding:14px 26px;%sfont-size:16px;font-weight:700;line-height:1.2;color:%s;text-decoration:none;border-radius:999px;">%s</a>'
                '</td></tr></table>' % (bg, bg, _esc(b[2]), FONT, ink, _esc(b[1])), "8px 32px 14px")
        elif b[0] == "image":
            row('<a href="%s"><img src="%s" alt="%s" width="536" style="display:block;width:100%%;max-width:536px;height:auto;border:0;border-radius:18px;%s"></a>'
                % (_esc(b[2]), _esc(b[1]), _esc(b[3]), FONT), "18px 32px 8px")
        elif b[0] == "facts":
            cards = []
            for i, (fact, source) in enumerate(b[2], start=1):
                src = '<br><span class="m" style="font-size:12px;line-height:1.4;font-weight:400;color:#5B6577;">%s</span>' % _esc(source) if source else ""
                cards.append('<table role="presentation" width="100%%" cellpadding="0" cellspacing="0" class="tile" bgcolor="%s" style="background:%s;border-radius:16px;margin:0 0 10px;"><tr>'
                             '<td width="34" valign="top" style="padding:14px 0 14px 14px;"><table role="presentation" cellpadding="0" cellspacing="0"><tr><td align="center" width="30" height="30" bgcolor="%s" style="width:30px;height:30px;border-radius:15px;background:%s;%sfont-size:14px;font-weight:700;color:#ffffff;line-height:30px;">%d</td></tr></table></td>'
                             '<td class="t" valign="top" style="padding:14px 16px 14px 12px;%sfont-size:15px;line-height:1.45;font-weight:600;color:%s;">%s%s</td></tr></table>'
                             % (t["soft"], t["soft"], t["accent"], t["accent"], FONT, i, FONT, t["ink"], _esc(fact), src))
            row('<p class="ac" style="margin:0 0 12px;%sfont-size:12px;font-weight:700;letter-spacing:.09em;text-transform:uppercase;color:%s;">%s</p>%s' % (FONT, t["accent"], _esc(b[1]), "".join(cards)), "18px 32px 6px")
        elif b[0] == "steps":
            n = len(b[2])
            width = "%d%%" % ((100 - 2 * (n - 1)) // n)
            cells = []
            for i, (head, text) in enumerate(b[2], start=1):
                # the tile IS the table cell (colour, radius, padding on the <td>): cells of one row are always equally tall, in every mail app
                cells.append('<td class="stack tile" width="%s" valign="top" bgcolor="%s" style="width:%s;background:%s;border-radius:16px;padding:16px 16px 18px;">'
                             '<table role="presentation" cellpadding="0" cellspacing="0"><tr><td align="center" width="28" height="28" bgcolor="%s" style="width:28px;height:28px;border-radius:14px;background:%s;%sfont-size:13px;font-weight:700;color:#ffffff;line-height:28px;">%d</td></tr></table>'
                             '<p class="t" style="margin:12px 0 4px;%sfont-size:15px;line-height:1.3;font-weight:700;color:%s;">%s</p>%s</td>'
                             % (width, width, t["soft"], t["soft"], t["accent"], t["accent"], FONT, i, FONT, t["ink"], _esc(head),
                                '<p class="m" style="margin:0;%sfont-size:13px;line-height:1.5;color:#5B6577;">%s</p>' % (FONT, _esc(text)) if text else ""))
                if i < n:
                    cells.append('<td class="sp" width="8" style="width:8px;font-size:0;line-height:0;">&nbsp;</td>')
            row('<p class="ac" style="margin:0 0 12px;%sfont-size:12px;font-weight:700;letter-spacing:.09em;text-transform:uppercase;color:%s;">%s</p>'
                '<table role="presentation" width="100%%" cellpadding="0" cellspacing="0"><tr>%s</tr></table>' % (FONT, t["accent"], _esc(b[1]), "".join(cells)), "16px 32px 8px")
        else:                                                                    # sign
            role = '<br><span class="m" style="font-size:14px;font-weight:400;color:#5B6577;">%s</span>' % _esc(b[2]) if b[2] else ""
            row('<table role="presentation" cellpadding="0" cellspacing="0"><tr><td width="3" bgcolor="%s" style="width:3px;background:%s;border-radius:2px;"></td>'
                '<td class="t" style="padding:2px 0 2px 14px;%sfont-size:16px;line-height:1.5;font-weight:700;color:%s;">%s%s</td></tr></table>'
                % (t["accent"], t["accent"], FONT, t["ink"], _esc(b[1]), role), "14px 32px 24px")
    logo = _logo_url(blocks)
    head = ('<img src="%s" alt="IV Infotech" height="32" style="display:block;height:32px;width:auto;border:0;">' % _esc(logo)) if logo else \
        '<span style="%sfont-size:20px;font-weight:700;color:%s;">IV Infotech</span>' % (FONT, t["ink"])
    foot = "".join('<p class="m" style="margin:0 0 6px;%sfont-size:12px;line-height:1.55;color:#5b6577;">%s</p>' % (FONT, _esc(line)) for line in footer_lines if line.strip())
    first_text = first_text or next((b[1] for b in blocks if b[0] == "p"), "")      # no long paragraph at all: fall back to the first one
    pre = _esc(re.sub(r"\s+", " ", first_text)[:110])
    return ('<!doctype html><html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">'
            '<meta name="color-scheme" content="light dark"><meta name="supported-color-schemes" content="light dark"><title>%s</title>%s</head>'
            '<body class="bg" style="margin:0;padding:0;background:%s;" bgcolor="%s">'
            '<div style="display:none;max-height:0;overflow:hidden;opacity:0;">%s</div>'
            '<table role="presentation" class="bg" width="100%%" cellpadding="0" cellspacing="0" bgcolor="%s" style="background:%s;"><tr><td class="outer" align="center" style="padding:28px 12px;">'
            '<table role="presentation" class="card" width="600" cellpadding="0" cellspacing="0" bgcolor="#ffffff" style="width:100%%;max-width:600px;background:#ffffff;border-radius:28px;overflow:hidden;box-shadow:0 12px 32px rgba(20,33,61,.12);">'
            '<tr><td class="px hdr" style="padding:20px 32px;background:#ffffff;">%s</td></tr>'
            '%s'
            '<tr><td class="px ft" style="padding:20px 32px 24px;background:#f6f8fc;border-top:1px solid #eef1f6;">%s</td></tr>'
            '</table></td></tr></table></body></html>') % (_esc(title), HEAD_STYLE, t["bg"], t["bg"], pre, t["bg"], t["bg"], head, "".join(rows), foot)
