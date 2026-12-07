# -*- coding: utf-8 -*-
"""build_email_drafts.py - campaign 1 ke 4 leads ke liye designed first-touch email ke DRAFT (markup wala body, agent/tools/email_theme.py format).
Output: agent/state/drafts/campaign1/email_<key>.txt (body) + email_<key>.subject.txt + email_<key>.preview.html/.png (local preview, local images).
Kuch bhejta nahi. Bhejne ka raasta: propose.py email (owner approval) -> send_email.py --live --approval CODE.
Jo email address use hota hai wo lead ke business-published contacts me se hai (agent/state/campaigns/*.leads.entries.json)."""
import glob
import json
import re
import sys
import urllib.parse
from pathlib import Path

HERE = Path(__file__).resolve().parent
REPO = HERE.parents[1]
sys.path.insert(0, str(REPO / "agent" / "tools"))
import email_theme as ET  # noqa: E402

OUT = REPO / "agent" / "state" / "drafts" / "campaign1"
ASSETS = REPO / "agent" / "state" / "site_dist" / "assets" / "campaign"
SITE = "https://www.ivinfotech.com"
FORBIDDEN = ("<BOSS_NUMBER>",)                       # boss ka personal number


def first_email(lead):
    for f in glob.glob(str(REPO / "agent" / "state" / "campaigns" / "*.leads.entries.json")):
        for e in json.loads(Path(f).read_text(encoding="utf-8")):
            n = str(e.get("data", {}).get("name", "")).lower()
            if e.get("type") == "lead" and (lead["brand"].lower() in n or lead["project"].lower() in n):
                for c in e["data"].get("contacts", []):
                    if c.get("kind") == "email":
                        return c["value"].strip().lower()
    return ""


def body_for(cfg, lead):
    slug, project = lead["slug"], lead["project"]
    page = "%s/campaign/%s" % (SITE, slug)
    banner = "%s/assets/campaign/%s/email_banner.jpg" % (SITE, slug)
    wa = "https://wa.me/%s?text=%s" % (cfg["wa_number"], urllib.parse.quote("Yes, send the demo for " + project))
    # A lead can override the opening in leads.json (email_greeting / email_opening), e.g. when the address comes from a public record and the email must say so.
    greeting = lead.get("email_greeting") or "Hello %s team," % lead["brand"]
    opening = lead.get("email_opening") or ("We are IV Infotech, Mehsana. We saw your ads for %s, so we made a short video and a page for it." % project)
    return """[theme: %(tone)s]

%(greeting)s

%(opening)s

%(hook)s

[image] %(banner)s | %(page)s | %(project)s - watch the video

[button] Watch the video | %(page)s

Want to see it working? Tap the button below. WhatsApp opens with a message ready, you press Send, and we reply with a short sample chat for %(project)s from our own number. Nothing is connected to your number or your ads.

[button] Try the demo on WhatsApp | %(wa)s

Regards,
IV Infotech""" % {"tone": lead["tone"], "greeting": greeting, "opening": opening, "project": project, "hook": lead["hook"], "banner": banner, "page": page, "wa": wa}


def body_v2(cfg, lead, followup=False):
    """Offer-first copy (owner's point, 2026-10-19: we sell WhatsApp automation, the video only explains it). The subject and the first paragraph say WHAT WE DO; the video
    is the explainer. Soft wording ("can get a reply in about a minute"), no "free", no "your ads" (we do not know who runs them). A lead can add `email_source`
    (where the address came from, said after the intro) and `email_saw` (what exactly we saw) in leads.json."""
    slug, project = lead["slug"], lead["project"]
    page = "%s/campaign/%s" % (SITE, slug)
    banner = "%s/assets/campaign/%s/email_banner.jpg" % (SITE, slug)
    wa = "https://wa.me/%s?text=%s" % (cfg["wa_number"], urllib.parse.quote("Yes, send the demo for " + project))
    greeting = lead.get("email_greeting") or "Hello %s team," % lead["brand"]
    source = (" " + lead["email_source"]) if lead.get("email_source") else ""
    saw = lead.get("email_saw") or ("We saw ads for %s" % project)
    if followup:
        # touch 2 for a lead who already got the first email: no address-source line again, no "we saw ads" again, and it says so openly
        intro = "A short follow-up to our note from last week. We are IV Infotech, Mehsana."
        middle = "The short video we made for %s shows how this could work for it." % project
    else:
        intro = "We are IV Infotech, Mehsana.%s" % source
        middle = "%s, so we made a short video that shows how this could work for it." % saw
    return """[theme: %(tone)s]

%(greeting)s

%(intro)s We help real-estate developers so that every WhatsApp enquiry can get a reply in about a minute: the brochure goes out, three quick questions are asked, a site-visit slot is offered, and your team sees every enquiry in one list.

%(middle)s

[image] %(banner)s | %(page)s | %(project)s - watch the video

[button] Watch the video | %(page)s

Want to see it answer on WhatsApp? Tap the button below. WhatsApp opens with a message ready, you press Send, and we reply with a short sample chat for %(project)s from our own number. Nothing is connected to your number.

[button] Try the demo on WhatsApp | %(wa)s

Regards,
IV Infotech""" % {"tone": lead["tone"], "greeting": greeting, "intro": intro, "middle": middle, "project": project, "banner": banner, "page": page, "wa": wa}


def body_v3(cfg, lead):
    """Wave-2 first touch (QA 2026-10-19, two passes): paragraph 1 = who we are, what we build and what we saw at THIS lead (`email_intro`), paragraph 2 = the video, its length and what
    it shows (`email_video`), the address-source sentence lives in the grey footer, a certain-and-opt-out-able line says a WhatsApp message with the same note follows later today,
    and a plain "reply to this email" line. No "your ads", no "free", no "instant", no personal names. Optional `email_after` = one closing line (e.g. a non-affiliation sentence)."""
    slug, project = lead["slug"], lead["project"]
    page = "%s/campaign/%s" % (SITE, slug)
    banner = "%s/assets/campaign/%s/email_banner.jpg" % (SITE, slug)
    wa = "https://wa.me/%s?text=%s" % (cfg["wa_number"], urllib.parse.quote("Yes, send the demo for " + project))
    greeting = lead.get("email_greeting") or "Hello %s team," % lead["brand"]
    after = ("\n\n" + lead["email_after"]) if lead.get("email_after") else ""
    return """[theme: %(tone)s]

%(greeting)s

%(intro)s

%(video)s

[image] %(banner)s | %(page)s | %(project)s - watch the video

[button] %(vbtn)s | %(page)s

We may also send this same note on WhatsApp, to the number published for %(wa_for)s, so open whichever is easier. If you would rather not get it, reply "stop" to this email and we will not send it.

Want to see it answer on WhatsApp? Tap the button below. WhatsApp opens with a message ready, you press Send, and our automatic assistant replies with a short sample chat for %(project)s from our own number. Nothing is connected to your number.

[button] Try the demo on WhatsApp | %(wa)s

If it looks useful, just reply to this email and we will walk you through it.%(after)s

Regards,
IV Infotech""" % {"tone": lead["tone"], "greeting": greeting, "intro": lead["email_intro"], "video": lead["email_video"], "project": project, "banner": banner, "page": page, "wa": wa,
                  "wa_for": lead.get("contact_for") or project, "after": after, "vbtn": lead.get("email_button") or "Watch the video (under 40 seconds)"}


def main():
    cfg = json.loads((HERE / "leads.json").read_text(encoding="utf-8"))
    v3 = "--copy" in sys.argv and sys.argv[sys.argv.index("--copy") + 1:][:1] == ["v3"]       # v3 = wave-2 first touch (only leads that have `email_intro`)
    v2 = "--copy" in sys.argv and sys.argv[sys.argv.index("--copy") + 1:][:1] == ["v2"]
    followup = v2 and "--followup" in sys.argv                             # v2 + --followup = touch-2 wording for leads who already got the first email
    only = sys.argv[sys.argv.index("--only") + 1].split(",") if "--only" in sys.argv else None
    outname = sys.argv[sys.argv.index("--out-name") + 1] if "--out-name" in sys.argv else None
    out = OUT.with_name(outname) if outname else OUT.with_name("campaign1_v3") if v3 else (OUT.with_name("campaign1_v2f" if followup else "campaign1_v2") if v2 else OUT)      # v2 = offer-first copy, written to its own folder: the v1 files stay as they were sent
    out.mkdir(parents=True, exist_ok=True)
    for lead in cfg["leads"]:
        if v3 and not lead.get("email_intro"):
            continue
        if only and lead["key"] not in only:
            continue
        body = body_v3(cfg, lead) if v3 else (body_v2(cfg, lead, followup) if v2 else body_for(cfg, lead))
        assert not any(b in body for b in FORBIDDEN)
        theme, blocks = ET.parse(body)                                    # markup galat ho to yahin fail
        to = first_email(lead)
        subject = lead["email_subject"] if v3 else (("Automatic WhatsApp replies for %s enquiries" if v2 else "A short video for %s") % lead["project"])
        (out / ("email_%s.txt" % lead["key"])).write_text(body, encoding="utf-8", newline="\n")
        (out / ("email_%s.to.txt" % lead["key"])).write_text(to + "\n", encoding="utf-8", newline="\n")
        (out / ("email_%s.subject.txt" % lead["key"])).write_text(subject + "\n", encoding="utf-8", newline="\n")
        if v3:        # the address-source line lives in the footer in v3
            lines = ["IV Infotech, Mehsana, Gujarat. www.ivinfotech.com", '%s If you would rather not hear from us, just reply "stop" and we will not write again.' % lead["email_source"]]
        else:
            lines = ["IV Infotech", 'If you would rather not hear from us, just reply "stop" and we will not write again.']
        html = ET.render_html(blocks, theme, lines, title=subject)
        local = ASSETS / lead["slug"]                                     # preview me hosted images ki jagah local files (abhi deploy nahi hui)
        html = html.replace("%s/assets/campaign/%s/" % (SITE, lead["slug"]), local.as_uri() + "/")
        (out / ("email_%s.preview.html" % lead["key"])).write_text(html, encoding="utf-8", newline="\n")
        print("%-7s to=%-32s theme=%-9s blocks=%d" % (lead["key"], to or "(no email)", theme, len(blocks)))


if __name__ == "__main__":
    main()
