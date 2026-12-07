# -*- coding: utf-8 -*-
"""engagement_sync.py - har lead ke liye "bhejne ke baad kya hua" ka ek summary banata hai aur Agent Console me `engagement` entry likhta hai.
Server par (VPS) chalta hai, cron se har 5 minute. Sirf standard library, Python 3.9+. Kuch bhi bhejta nahi; sirf padhta aur console me likhta hai.

Kahan se kya aata hai:
  * hamara bheja template: CRM ka agent_activity (kind template_sent: wamid + project), uski delivery/read/failed (wa_delivered / wa_read / wa_failed)
  * hamari bheji email: PC se aane wali email_status.json (Resend ka sent/delivered/bounced/opened/clicked; agent/tools/email_status.py --push), lead ke published email address se match
  * lead ne button dabaya / likha: CRM ka agent_inbound_feed (lead ke number se)
  * demo: CRM ka demo_sessions (+ agent_handoffs agar "Yes, contact me" / PERSON)
  * landing page / video: web server ka access log (har lead ka apna alag /campaign/<slug>) + first-party beacons e.gif?e=play|p25|p50|p75|end|cta_*|calc|faq
Sirf lead ko bhejne ke BAAD ki activity gini jaati hai (hamare apne test visits pehle ke hote hain). Bots (Meta ka video fetch, link-preview, crawlers) insaan nahi gine jaate.
IP kahin save nahi hota. Console me ek entry per lead: type `engagement`, key = lead ka page slug.
Owner jo pages dekhta hai unko bhi yahin se live rakha jaata hai (2026-10-17: pehle sirf card update hota tha, baaki pages khaali / purane the):
  * lead entry ka status/contacted (pehle se aage badhta hai, peeche kabhi nahi: researched -> contacted -> replied; stopped -> lost; won/lost/meeting ko haath nahi)
  * type `activity` entries (har send / delivery / bounce / reply / page open ki ek line, asli samay ke saath) -> Overview ke "Messages sent", "Replies" aur feed
  * campaign entry ke `sent`, `replies` (+ delivered / failed / page_opens) -> Campaigns table
  * jis lead ko ab koi message gaya hi nahi (galat attribution se bani purani card) uski engagement entry hata di jaati hai

Galat attribution se bachav (2026-10-16): template send lead se tabhi jodta hai jab receiver ke last 4 digits lead ke published numbers me hon (sirf project ka naam kaafi nahi:
boss/owner ke test sends usi project ke content se jaate hain), aur "owner test" / "boss test" label wale sends kabhi nahi gine jaate. Hamare apne page visits ke liye optional
engagement_ignore.json: [{"slug": ..., "from": ISO, "to": ISO, "why": ...}] - us window ke web events us lead ke liye ginti me nahi aate.

  python3 engagement_sync.py [--dry] [--log PATH] [--crm-db PATH] [--projects PATH] [--now ISO] [--email-status PATH] [--ignore PATH]
"""
from __future__ import annotations

import argparse
import hashlib
import json
import os
import re
import sqlite3
import sys
import urllib.error
import urllib.request
from datetime import datetime, timedelta, timezone
from pathlib import Path

IST = timezone(timedelta(hours=5, minutes=30))
BACKEND = Path(os.environ.get("CRM_BACKEND", "/home/sales.ivinfotech.com/aisales/backend"))
LOG_DEFAULT = os.environ.get("IV_WEB_LOG", "/home/ivinfotech.com/logs/ivinfotech.com.access_log")
CONSOLE_URL = (os.environ.get("CONSOLE_URL") or "http://127.0.0.1:5010").rstrip("/")
CONSOLE_ENV = os.environ.get("CONSOLE_ENV_FILE", "/opt/agent-console/.env")
BEACONS = {"play", "play_button", "p25", "p50", "p75", "end", "cta_hero", "cta_final", "cta_sticky", "calc", "faq"}
EMAIL_STATUS_DEFAULT = os.environ.get("IV_EMAIL_STATUS", "/opt/agent-console/email_status.json")
IGNORE_DEFAULT = os.environ.get("IV_ENGAGEMENT_IGNORE", "/opt/agent-console/engagement_ignore.json")
TEST_LABELS = ("owner test", "boss test", "test ")        # lead_ref labels of our own test sends: never a lead's engagement
EMAIL_GOOD = ("delivered", "opened", "clicked")
LEAD_LIMIT = 500                                          # the console API's maximum page; a full page means "maybe more leads than we saw"
OPEN_GAP_SECONDS = 120                                    # reloads within 2 minutes are one "open"
VIDEO_PLAY_BYTES = 700000                                 # preload=metadata fetches ~300-400 KB without playing; more than this = played

LOG_RE = re.compile(r'^(\S+) \S+ \S+ \[([^\]]+)\] "(\S+) (\S+)[^"]*" (\d{3}) (\d+|-) "([^"]*)" "([^"]*)"')
BOT_RE = re.compile(r"bot|crawl|spider|preview|facebookexternalhit|whatsapp/|slurp|curl|python|headless|monitor|httpclient|okhttp|scanner|go-http|wget|apache", re.I)


# =====================================================================================================================
# pure helpers
# =====================================================================================================================
def iso(moment):
    return moment.astimezone(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def parse_iso(text):
    if not text:
        return None
    text = str(text).replace("Z", "+00:00")
    try:
        moment = datetime.fromisoformat(text)
    except ValueError:
        try:
            moment = datetime.strptime(text[:19], "%Y-%m-%d %H:%M:%S")
        except ValueError:
            return None
    return moment if moment.tzinfo else moment.replace(tzinfo=timezone.utc)


def norm_name(text):
    return re.sub(r"[^a-z0-9]", "", str(text or "").lower())


def first_number(text):
    """The FIRST phone number inside a text ('+91 98... (wa.me/91...)' has two) as 12 digits starting 91, or ''."""
    found = re.search(r"\+?\d[\d \-]{8,16}\d", str(text or ""))
    digits = re.sub(r"\D", "", found.group(0)) if found else ""
    if len(digits) == 10:
        digits = "91" + digits
    return digits if len(digits) == 12 and digits.startswith("91") else ""


def is_bot(user_agent):
    return not user_agent or user_agent == "-" or bool(BOT_RE.search(user_agent))


def parse_log(lines, slugs):
    """Access-log lines -> events for OUR pages only: {ts, slug, kind: page|video|beacon, name, bytes, mobile, in_whatsapp, ua, key}.
    `key` = (ip, user agent) held in memory only, to group one visitor; it is never written anywhere."""
    wanted = set(slugs)
    out = []
    for line in lines:
        m = LOG_RE.match(line)
        if not m:
            continue
        ip, stamp, method, path, status, size, _ref, ua = m.groups()
        if method != "GET" or status not in ("200", "206"):
            continue
        slug, kind, name = None, None, None
        hit = re.match(r"^/campaign/([a-z0-9-]+)/?(\?.*)?$", path)
        if hit:
            slug, kind = hit.group(1), "page"
        else:
            hit = re.match(r"^/assets/campaign/([a-z0-9-]+)/(video\.mp4|e\.gif)(\?.*)?$", path)
            if hit:
                slug = hit.group(1)
                if hit.group(2) == "video.mp4":
                    kind = "video"
                else:
                    kind = "beacon"
                    q = re.search(r"[?&]e=([A-Za-z0-9_]+)", hit.group(3) or "")
                    name = q.group(1) if q and q.group(1) in BEACONS else None
                    if not name:
                        continue
        if not slug or slug not in wanted:
            continue
        try:
            ts = datetime.strptime(stamp, "%d/%b/%Y:%H:%M:%S %z")
        except ValueError:
            continue
        out.append({"ts": ts.astimezone(timezone.utc), "slug": slug, "kind": kind, "name": name, "bytes": int(size) if size.isdigit() else 0,
                    "bot": is_bot(ua), "mobile": bool(re.search(r"Mobi|Android|iPhone", ua)), "in_whatsapp": "WA4A" in ua or ("WhatsApp" in ua and "whatsapp/" not in ua.lower()),
                    "key": (ip, ua)})
    return out


SCANNER_WEB_SECS = 30        # a page opened within 30 s of a send is a mail/link scanner, not the lead (seen 2026-10-19: 6 s after an email left, user agent looked like a browser)


def drop_scanner_visits(events, info):
    """Web events of ONE slug minus those that happened within SCANNER_WEB_SECS after any email / template send of that lead (info = the lead's crm facts)."""
    times = list((info.get("email") or {}).get("sent_times") or []) + list(info.get("wa_sent_times") or [])
    times = [t for t in (parse_iso(x) for x in times) if t]
    return [e for e in events if not any(0 <= (e["ts"] - t).total_seconds() <= SCANNER_WEB_SECS for t in times)]


def summarise_web(events, since):
    """Human page opens, video and beacon facts for ONE slug, only after `since` (datetime, or None = everything)."""
    humans = [e for e in events if not e["bot"] and (since is None or e["ts"] >= since)]
    pages = sorted((e for e in humans if e["kind"] == "page"), key=lambda e: e["ts"])
    opens, last_by_key = [], {}
    for e in pages:
        previous = last_by_key.get(e["key"])
        if previous is None or (e["ts"] - previous).total_seconds() > OPEN_GAP_SECONDS:
            opens.append(e)
        last_by_key[e["key"]] = e["ts"]
    video_bytes = sum(e["bytes"] for e in humans if e["kind"] == "video")
    beacons = {}
    for e in sorted((e for e in humans if e["kind"] == "beacon"), key=lambda e: e["ts"]):
        slot = beacons.setdefault(e["name"], {"count": 0, "first": e["ts"], "last": e["ts"]})
        slot["count"] += 1
        slot["last"] = e["ts"]
    return {
        "opens": len(opens), "first_open": iso(opens[0]["ts"]) if opens else None, "last_open": iso(opens[-1]["ts"]) if opens else None,
        "mobile": any(e["mobile"] for e in opens), "in_whatsapp": any(e["in_whatsapp"] for e in opens),
        "video_bytes": video_bytes, "video_played": "play" in beacons or "play_button" in beacons or video_bytes >= VIDEO_PLAY_BYTES,
        "video_p25": "p25" in beacons, "video_p50": "p50" in beacons, "video_p75": "p75" in beacons, "video_end": "end" in beacons,
        "cta": sorted(n for n in beacons if n.startswith("cta_")), "cta_at": iso(min((b["first"] for n, b in beacons.items() if n.startswith("cta_")), default=None)) if any(n.startswith("cta_") for n in beacons) else None,
        "calc": "calc" in beacons, "faq": "faq" in beacons,
    }


def level_of(d):
    """One word for the lead's state, hottest first."""
    demo = d.get("demo") or {}
    email = d.get("email") or {}
    if d.get("stopped") or demo.get("result") == "stopped" or email.get("status") == "complained":
        return "stopped"
    if _all_channels_dead(d):
        return "failed"
    if demo.get("result") in ("yes", "person") or d.get("cta_clicked") or d.get("handoff"):
        return "hot"
    # An email OPEN alone never raises the level (Gmail / Apple Mail fetch the tracking image by themselves, often within seconds of delivery); an email CLICK is "engaged"
    # (a link scanner can click too, a real page visit or reply is what makes a lead hot). Both still show in the journey with a note.
    if demo or d.get("taps") or (d.get("web") or {}).get("opens") or (d.get("web") or {}).get("video_played") or email.get("status") == "clicked":
        return "engaged"
    if d.get("read_at"):
        return "read"
    if d.get("delivered_at") or email.get("status") in EMAIL_GOOD:
        return "delivered"
    return "sent" if d.get("sent_at") else "none"


def _all_channels_dead(d):
    """True when we tried at least one channel and EVERY channel we tried failed (WhatsApp failed / email bounced). One working channel is enough."""
    email = d.get("email") or {}
    if not email:
        return bool(d.get("failed"))                       # WhatsApp only (the original rule)
    tried_wa = bool(d.get("wa_sent_at"))
    wa_dead = bool(d.get("failed")) and not d.get("delivered_at")
    email_dead = email.get("status") in ("bounced", "failed")
    return email_dead and (wa_dead or not tried_wa)


def headline_of(d):
    web, demo, level = d.get("web") or {}, d.get("demo") or {}, d.get("level")
    if level == "stopped":
        return "Asked to stop. Do not contact again."
    if level == "failed":
        email = d.get("email") or {}
        if email and (d.get("wa_sent_at") or d.get("failed")):
            return "Neither the WhatsApp message nor the email could be delivered."
        if email:
            return "The email bounced: that address does not accept mail."
        return "The message could not be delivered."
    bits = []
    if demo.get("result") in ("yes", "person"):
        bits.append("asked for a person" if demo.get("result") == "person" else "finished the demo and said yes")
    elif demo.get("result") in ("done", "later", "unclear"):
        bits.append("went through the demo" if demo.get("reached_cta") else "started the demo")
    elif demo:
        bits.append("is in the demo (%s)" % demo.get("step", "?"))
    if web.get("opens"):
        bits.append("opened the page %s" % ("once" if web["opens"] == 1 else "%d times" % web["opens"]))
    if web.get("video_end"):
        bits.append("watched the whole video")
    elif web.get("video_p50"):
        bits.append("watched half the video")
    elif web.get("video_played"):
        bits.append("played the video")
    if d.get("taps") and not demo:
        bits.append("tapped a button")
    email_status = (d.get("email") or {}).get("status")
    if email_status == "clicked":
        bits.append("clicked a link in the email")
    elif email_status == "opened" and not bits:
        return "Email shows as opened (mail apps often open emails by themselves). No other reaction yet."
    if not bits:
        email = d.get("email") or {}
        if d.get("failed") and email.get("status") in EMAIL_GOOD:
            return "The WhatsApp message was not delivered, but the email was. No reaction yet."
        if email.get("status") in EMAIL_GOOD and not d.get("wa_sent_at"):
            return "Email delivered. No reaction yet."
        if email.get("status") in EMAIL_GOOD and level == "delivered":
            if d.get("wa_sent_at") and not d.get("delivered_at"):          # Meta has not confirmed the template (Elenza 16 Oct, Swagat 19 Oct): do not claim WhatsApp delivery
                return "Email delivered. The WhatsApp template was sent but Meta has not confirmed delivery (no receipt yet)."
            return "Delivered on WhatsApp and by email, not read yet."
        return {"read": "Read the message, nothing else yet.", "delivered": "Delivered, not read yet.", "sent": "Sent, waiting for delivery."}.get(level, "No activity yet.")
    return (bits[0][0].upper() + bits[0][1:] + ("; " + "; ".join(bits[1:]) if len(bits) > 1 else "") + ".")


# What Meta's delivery-failure codes mean for a follow-up (plain words; the codes are Meta's)
FAIL_NEXT = {
    131049: "Meta did not deliver this marketing message (code 131049: the person has not engaged with business messages recently). Do not retry the template today. "
            "Send the email with the page link and the WhatsApp button, so they can start the chat themselves (then the demo answers).",
    131026: "This number could not receive it (not on WhatsApp, or an old app). Use the phone number or the email instead.",
    131050: "They have opted out of marketing messages from us. Do not message again.",
    131047: "The 24 hour reply window is closed. Only a template can reach them now.",
    130429: "WhatsApp rate limit: wait before sending more.",
}


def next_step_of(d, now):
    web, demo, level = d.get("web") or {}, d.get("demo") or {}, d.get("level")
    if level == "stopped":
        return "Do not message again."
    if level == "failed":
        code = (d.get("failed") or {}).get("code")
        if (d.get("email") or {}).get("status") in ("bounced", "failed") and d.get("failed"):
            return "Both channels failed (WhatsApp code %s, email bounced). Only the phone number or a different published address is left: ask the owner." % (code or "?")
        if (d.get("email") or {}).get("status") in ("bounced", "failed"):
            return "The email bounced. Use the WhatsApp number or the phone number instead (one approved template, one lead at a time)."
        if code in FAIL_NEXT:
            return FAIL_NEXT[code]
        return "WhatsApp could not deliver (%s). Try the email or the phone number instead." % ((d.get("failed") or {}).get("text") or "unknown reason")
    if demo.get("result") in ("yes", "person"):
        return "They asked for a person: reply on WhatsApp now (the 24 hour window closes %s IST)." % (d.get("reply_by") or "within a day")
    if demo.get("reached_cta") or demo.get("result") in ("done", "later"):
        return "Finished the demo without a yes: a short voice note tomorrow, thanking them and offering a call."
    if demo:
        return "Started the demo and stopped at '%s': a short voice note tomorrow." % demo.get("step", "?")
    if web.get("opens") or web.get("video_played"):
        return "Looked at the page but did not tap: wait until tomorrow, then a short voice note."
    if d.get("failed") and (d.get("email") or {}).get("status") in EMAIL_GOOD:
        code = (d.get("failed") or {}).get("code")
        why = {131049: "Meta withheld it, code 131049: do not retry the template today",
               131026: "that number cannot receive WhatsApp messages, code 131026",
               131050: "they opted out of marketing messages, code 131050: do not message again"}.get(code, "code %s" % (code or "?"))
        return ("WhatsApp did not go through (%s). The email was delivered: wait until tomorrow, "
                "then a short voice note or a call if the owner agrees." % why)
    if (d.get("email") or {}).get("status") == "clicked":
        return "Clicked a link in the email but did not open the page or reply: a short human follow-up (a call or a WhatsApp from the company line) is the next step."
    if (d.get("email") or {}).get("status") in EMAIL_GOOD and not d.get("wa_sent_at"):
        return "Email delivered, no reaction: wait until tomorrow, then one short follow-up (a WhatsApp template only with the owner's OK)."
    if level == "read":
        return "Read it and did nothing yet: wait until tomorrow, then a short voice note."
    if level == "delivered":
        return "Delivered, not read: wait until tomorrow morning; then the email backup."
    return "Waiting for delivery."


def build_signals(d):
    """Plain-English timeline lines [(iso, text)] from whatever is known, oldest first."""
    web, demo = d.get("web") or {}, d.get("demo") or {}
    rows = []

    def add(when, text, kind=None, exact=False):
        if when:
            rows.append((when, text, kind, exact))
    email = d.get("email") or {}
    if email.get("sent_at"):
        for when in email.get("sent_times") or [email["sent_at"]]:
            add(when, "Email sent (page link + WhatsApp demo button)", "email_sent", exact=True)          # the send time is always a real time
        if email.get("status") in EMAIL_GOOD:
            add(email.get("delivered_at") or email["sent_at"], "Email delivered", "email_delivered", exact=bool(email.get("delivered_at")))
        if email.get("status") == "opened":
            add(email.get("event_at") or email["sent_at"], "Email opened", "email_opened", exact=bool(email.get("event_at")))
        if email.get("status") == "clicked":
            add(email.get("event_at") or email["sent_at"], "Clicked a link in the email", "email_clicked", exact=bool(email.get("event_at")))
        if email.get("status") in ("bounced", "failed"):
            add(email.get("event_at") or email["sent_at"], "Email bounced (that address does not accept mail)", "email_bounced", exact=bool(email.get("event_at")))
        if email.get("status") == "complained":
            add(email.get("event_at") or email["sent_at"], "Marked our email as spam", "email_complained", exact=bool(email.get("event_at")))
    wa_sent = d["wa_sent_at"] if "wa_sent_at" in d else (d.get("sent_at") if not email else None)
    for when in (d.get("wa_sent_times") or ([wa_sent] if wa_sent else [])):
        add(when, "Template message sent (video + page link + demo buttons)", "template_sent")
    if d.get("failed"):
        add(d["failed"].get("at"), "WhatsApp could not deliver it (Meta code %s)" % (d["failed"].get("code") or "?"), "wa_failed")
    add(d.get("delivered_at"), "Reached their phone", "wa_delivered")
    add(d.get("read_at"), "They opened the message", "wa_read")
    for when in d.get("auto_greetings") or []:
        add(when, "Their business WhatsApp answered with its automatic greeting (a ready-made message, not a person)", "wa_autoreply")
    for t in d.get("taps") or []:
        stop = bool(re.match(r"(?i)^\s*(stop|unsubscribe)\b(?:\s+(?:sending|messaging|messages?|texting|contacting|emailing|please|now|all|it|this)\b.*|[\s.!]*)$", str(t.get("label") or "")))           # a STOP is not a reply we count (the lead card still lists it)
        add(t.get("at"), "Tapped or wrote: %s" % t.get("label", "?"), None if stop else "lead_reply")
    add(demo.get("started_at"), "Started the demo", "demo_started")
    if demo.get("answers"):
        add(demo.get("updated_at") or demo.get("started_at"), "Demo answers: " + ", ".join("%s" % v for v in demo["answers"].values()))
    if demo.get("result"):
        add(demo.get("finished_at") or demo.get("updated_at"), {"yes": "Demo finished: they said yes, contact me", "person": "Asked to talk to a person", "stopped": "Asked to stop",
                                                                 "later": "Said not now", "done": "Demo finished", "unclear": "Demo ended (unclear answers)"}.get(demo["result"], "Demo ended"),
            "demo_yes" if demo["result"] in ("yes", "person") else "demo_finished")
    add(web.get("first_open"), "Opened the landing page" + (" (from WhatsApp)" if web.get("in_whatsapp") else ""), "page_opened")
    if web.get("opens", 0) > 1:
        add(web.get("last_open"), "Opened the page again (%d times in total)" % web["opens"])
    if web.get("video_played"):
        add(web.get("first_open"), "Played the video" + (" to the end" if web.get("video_end") else " (halfway)" if web.get("video_p50") else ""), "video_played")
    if web.get("calc"):
        add(web.get("last_open") or web.get("first_open"), "Used the calculator", "calculator_used")
    if web.get("cta"):
        add(web.get("cta_at"), "Clicked the WhatsApp button on the page", "cta_clicked")
    rows.sort(key=lambda r: r[0])
    return [dict({"at": at, "text": text}, **({"kind": kind} if kind else {}), **({"exact": True} if exact and kind in NO_BACKDATE else {})) for at, text, kind, exact in rows]


# =====================================================================================================================
# reading the CRM and the console
# =====================================================================================================================
def _rows(conn, sql, args=()):
    conn.row_factory = sqlite3.Row
    return [dict(r) for r in conn.execute(sql, args).fetchall()]


def _last4(text):
    """The last 4 digits of the masked receiver number in an activity summary ('... sent to +91 ******6361'), or ''."""
    found = re.search(r"\*{3,}\s*(\d{4})", str(text or ""))
    return found.group(1) if found else ""


def _is_test_label(label):
    low = str(label or "").strip().lower()
    return any(low.startswith(t) for t in TEST_LABELS)


# The usual wording of a WhatsApp Business greeting / away message. Deliberately NOT here: "will get back to you" / "our team will call" (a person says those too).
_GREETING_RE = re.compile(r"(?i)\b(?:thank(?:s| you) for (?:contacting|reaching|messaging|writing to|getting in touch|your (?:message|enquiry|inquiry|interest))|"
                          r"how (?:can|may|could) (?:we|i) (?:help|assist)|let us know how we can|(?:currently|right now) (?:away|unavailable|closed|busy)|"
                          r"out of (?:the )?office|automated (?:message|reply|response)|auto[- ]?reply|(?:our )?business hours|welcome to)\b")


def looks_like_business_greeting(text):
    """A WhatsApp Business app answers a message by itself with its greeting / away text. Two shapes seen so far: (1) a long, multi-line ready-made block with the project,
    units, price and address (Parshwanath Emerald, 2026-10-19 15:50 IST) and (2) a short stock line ('Thank you for contacting Swagat Builders! Please let us know how we
    can help you.', 2026-10-19 19:29 IST, sent the moment our template finally reached their phone). Both made the card say 'Tapped a button'; neither is a person."""
    t = str(text or "")
    if len(t) >= 100 and t.count(chr(10)) >= 3:
        return True
    return len(t) <= 400 and bool(_GREETING_RE.search(t))


def _email_summary(rows):
    """One summary for a lead's email(s) from Resend's last_event values (sent, delivered, delivery_delayed, opened, clicked, bounced, complained, failed)."""
    status_of = {"delivered": "delivered", "opened": "opened", "clicked": "clicked", "bounced": "bounced", "complained": "complained", "failed": "failed"}
    best_good = {"clicked": 3, "opened": 2, "delivered": 1}
    statuses = [(status_of.get(str(r.get("last_event") or "").lower(), "sent"), r) for r in rows]
    sent = min(parse_iso(r.get("sent_at")) for _, r in statuses if parse_iso(r.get("sent_at")))
    if any(st == "complained" for st, _ in statuses):
        chosen = "complained"
    elif any(st in best_good for st, _ in statuses):
        chosen = max((st for st, _ in statuses if st in best_good), key=lambda st: best_good[st])
    elif all(st in ("bounced", "failed") for st, _ in statuses):
        chosen = statuses[0][0]
    else:
        chosen = "sent"
    event_at = next((r.get("event_at") for st, r in statuses if st == chosen and r.get("event_at")), None)
    delivered = [parse_iso(r.get("delivered_at")) for _, r in statuses if parse_iso(r.get("delivered_at"))]
    return {"sent_at": iso(sent), "status": chosen, "event_at": event_at, "delivered_at": iso(min(delivered)) if delivered else None, "count": len(rows),
            "sent_times": sorted(iso(parse_iso(r["sent_at"])) for _, r in statuses)}


def read_crm(db_path, projects_by_slug, numbers_by_slug, now, emails_by_slug=None, email_status=None):
    """Per slug: send / status / taps / demo facts from the CRM database (opened read-only) + the lead's email facts (email_status rows matched by address)."""
    conn = sqlite3.connect("file:%s?mode=ro" % db_path, uri=True, timeout=10)
    try:
        activity = _rows(conn, "SELECT ts, lead_ref, kind, payload_json, summary FROM agent_activity WHERE kind IN ('template_sent','wa_delivered','wa_read','wa_failed') ORDER BY id")
        feed = _rows(conn, "SELECT sender, kind, text, intent, received_at FROM agent_inbound_feed ORDER BY id")
        demos = _rows(conn, "SELECT id, phone, project_name, step, answers, status, source, created_at, updated_at FROM demo_sessions WHERE source != 'owner' ORDER BY id")
        handoffs = _rows(conn, "SELECT contact, status, ts FROM agent_handoffs ORDER BY id")
        events = _rows(conn, "SELECT ts, lead_ref, kind FROM agent_activity WHERE kind IN ('demo_yes','demo_person','demo_stopped','demo_no','demo_later','demo_unclear') ORDER BY id")
    finally:
        conn.close()
    result = {}
    for slug, project in projects_by_slug.items():
        want = norm_name(project)
        sends = []
        lead_numbers = numbers_by_slug.get(slug) or set()
        known_last4 = {n[-4:] for n in lead_numbers}
        for row in activity:
            if row["kind"] != "template_sent" or _is_test_label(row["lead_ref"]):
                continue
            payload = _payload(row)
            if norm_name(payload.get("project")) != want or not payload.get("wamid"):
                continue
            seen4 = _last4(row.get("summary"))
            if known_last4 and seen4 and seen4 not in known_last4:
                continue                  # sent to somebody else's number (our own / the boss's test) with this project's content: not this lead
            sends.append((row, payload))
        lead_emails = (emails_by_slug or {}).get(slug) or set()
        email_rows = [e for e in (email_status or []) if str(e.get("to") or "").strip().lower() in lead_emails and parse_iso(e.get("sent_at"))]
        if not sends and not email_rows:
            result[slug] = None
            continue
        wa_first = min(parse_iso(r["ts"]) for r, _ in sends) if sends else None
        email_first = min(parse_iso(e["sent_at"]) for e in email_rows) if email_rows else None
        first_send = min(t for t in (wa_first, email_first) if t)
        wamids = {p["wamid"] for _, p in sends}
        info = {"sent_at": iso(first_send), "wa_sent_at": iso(wa_first) if wa_first else None, "wa_sent_times": sorted(iso(parse_iso(r["ts"])) for r, _ in sends),
                "sends": len(sends), "delivered_at": None, "read_at": None,
                "failed": None, "taps": [], "demo": None, "handoff": False, "stopped": False}
        if email_rows:
            info["email"] = _email_summary(email_rows)
        for row in activity:
            payload = _payload(row)
            if row["kind"] in ("wa_delivered", "wa_read", "wa_failed") and payload.get("wamid") in wamids:
                when = iso(parse_iso(row["ts"]))
                if row["kind"] == "wa_delivered" and not info["delivered_at"]:
                    info["delivered_at"] = when
                if row["kind"] == "wa_read" and not info["read_at"]:
                    info["read_at"] = when
                if row["kind"] == "wa_failed" and not info["failed"]:
                    info["failed"] = {"at": when, "code": payload.get("error_code"), "text": payload.get("error") or "failed"}
        numbers = numbers_by_slug.get(slug, set())
        for row in feed:
            if row["sender"] in numbers and parse_iso(row["received_at"]) and parse_iso(row["received_at"]) >= first_send:
                if row["intent"] == "STOP":
                    info["stopped"] = True
                if row["intent"] == "AUTO_REPLY":
                    continue                                   # an out-of-office / auto-answer is not a person replying (review 2026-10-19)
                if looks_like_business_greeting(row["text"]):
                    info.setdefault("auto_greetings", []).append(iso(parse_iso(row["received_at"])))
                    continue                                   # their business app's ready-made greeting, not a person (2026-10-19, Parshwanath)
                label = str(row["text"] or "")[:60]
                if label and not label.startswith("[reaction"):
                    info["taps"].append({"at": iso(parse_iso(row["received_at"])), "label": label.replace("[button] ", "")})
        mine = [d for d in demos if d["phone"] in numbers and parse_iso(d["created_at"]) and parse_iso(d["created_at"]) >= first_send]
        if mine:
            d = mine[-1]
            try:
                answers = {k: v for k, v in json.loads(d["answers"] or "{}").items() if not k.startswith("_")}
            except ValueError:
                answers = {}
            result_word = {"handed_off": "person", "done": "done", "stopped": "stopped", "active": None, "expired": None}.get(d["status"])
            demo_events = [e for e in events if str(e["lead_ref"]).startswith("demo:") and parse_iso(e["ts"]) and parse_iso(e["ts"]) >= parse_iso(d["created_at"])]
            if any(e["kind"] == "demo_yes" for e in demo_events):
                result_word = "yes"
            elif any(e["kind"] == "demo_later" for e in demo_events) and d["status"] == "done":
                result_word = "later"
            elif any(e["kind"] == "demo_unclear" for e in demo_events):
                result_word = "unclear"
            info["demo"] = {"started_at": iso(parse_iso(d["created_at"])), "updated_at": iso(parse_iso(d["updated_at"])), "step": d["step"], "status": d["status"],
                            "answers": answers, "result": result_word, "reached_cta": d["step"] == "cta" or "slot" in answers,
                            "finished_at": iso(parse_iso(d["updated_at"])) if d["status"] != "active" else None}
            info["reply_by"] = (parse_iso(d["updated_at"]) + timedelta(hours=24)).astimezone(IST).strftime("%H:%M")
            if info["demo"]["result"] == "stopped":
                info["stopped"] = True
        info["handoff"] = any(("+" + n) == h["contact"] and h["status"] == "open" for h in handoffs for n in numbers)
        result[slug] = info
    return result


def _payload(row):
    try:
        data = json.loads(row.get("payload_json") or "{}")
        return data if isinstance(data, dict) else {}
    except ValueError:
        return {}


def console_key():
    key = (os.environ.get("CONSOLE_API_KEY") or "").strip()
    if key:
        return key
    try:
        for line in Path(CONSOLE_ENV).read_text(encoding="utf-8").splitlines():
            if line.startswith("CONSOLE_API_KEY="):
                return line.split("=", 1)[1].strip().strip('"').strip("'")
    except OSError:
        pass
    return ""


def console_call(method, path, body=None):
    data = json.dumps(body).encode("utf-8") if body is not None else None
    req = urllib.request.Request(CONSOLE_URL + path, data=data, method=method,
                                 headers={"Authorization": "Bearer " + console_key(), "Content-Type": "application/json"})
    try:
        with urllib.request.urlopen(req, timeout=20) as r:
            return r.status, json.loads(r.read().decode("utf-8") or "{}")
    except urllib.error.HTTPError as e:
        return e.code, {}


def load_json_list(path, key=None):
    """A JSON file the PC pushes (email_status.json = {"emails": [...]}) or we keep (engagement_ignore.json = [...]); missing / unreadable = empty list."""
    try:
        data = json.loads(Path(path).read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return []
    if key and isinstance(data, dict):
        data = data.get(key)
    return [x for x in data if isinstance(x, dict)] if isinstance(data, list) else []


SCANNER_CLICK_SECS = 60       # mail security scanners open every link seconds after delivery (seen 2026-10-19: a "click" in the same minute as the send): that is not a person


EVENT_RANK = {"email.complained": 6, "email.bounced": 5, "email.failed": 5, "email.clicked": 4, "email.opened": 3, "email.delivered": 2, "email.delivery_delayed": 1, "email.sent": 0}


def rows_from_events(events):
    """Console `email_event` entries (one per Resend webhook call) -> one row per email in the shape email_status rows have, with REAL event times:
    {id, to, sent_at, last_event, event_at, delivered_at}. The strongest event wins (complained > bounced > clicked > opened > delivered > sent)."""
    by_id = {}
    for e in events:
        d = e.get("data") or {}
        eid, kind, at = str(d.get("email_id") or ""), str(d.get("type") or ""), d.get("at")
        if not eid or kind not in EVENT_RANK or not parse_iso(at) or not d.get("to"):
            continue
        row = by_id.setdefault(eid, {"id": eid, "to": str(d["to"]).lower(), "sent_at": None, "last_event": "sent", "event_at": None, "delivered_at": None, "_rank": -1, "_first": at, "_clicks": [], "_opens": []})
        if kind == "email.clicked":
            row["_clicks"].append(at)
        if kind == "email.opened":
            row["_opens"].append(at)
        if parse_iso(at) < parse_iso(row["_first"]):
            row["_first"] = at
        if kind == "email.sent":
            row["sent_at"] = min(filter(None, [row["sent_at"], at]), key=parse_iso)
        if kind == "email.delivered":
            row["delivered_at"] = min(filter(None, [row["delivered_at"], at]), key=parse_iso)
        if EVENT_RANK[kind] > row["_rank"]:
            row["_rank"], row["last_event"] = EVENT_RANK[kind], kind.split(".", 1)[1].replace("delivery_delayed", "sent")
            row["event_at"] = at if kind not in ("email.sent", "email.delivered") else row["event_at"]
    out = []
    for row in by_id.values():
        if row["last_event"] == "clicked":                                      # a click within SCANNER_CLICK_SECS of delivery is a link scanner: only a later click counts as a person
            ref = parse_iso(row["delivered_at"] or row["sent_at"] or row["_first"])
            human = sorted((c for c in row["_clicks"] if (parse_iso(c) - ref).total_seconds() > SCANNER_CLICK_SECS), key=parse_iso)
            if human:
                row["event_at"] = human[0]
            else:
                row["last_event"], row["scanner_click"] = "opened", True
                row["event_at"] = min(row["_opens"], key=parse_iso) if row["_opens"] else None
        row["first_event_at"] = row["_first"]                                   # no "sent" event seen: merge_email_rows falls back to the first event we saw
        out.append({k: v for k, v in row.items() if not k.startswith("_")})
    return out


def _status_rank(last_event):
    return EVENT_RANK.get("email." + str(last_event or "sent"), 0)


def read_all_events():
    """ALL email_event entries, 500 per request (the console caps a page at 500): the list, or None when any request fails or there are more than 50 000 (then nothing
    destructive happens). A shifting offset can repeat an entry: harmless, rows_from_events keeps the strongest event per email id."""
    items, offset = [], 0
    for _ in range(100):
        status, out = console_call("GET", "/v1/entries?type=email_event&limit=500&offset=%d" % offset)
        if status != 200:
            return None
        page = out.get("items", [])
        items += page
        if len(page) < 500:
            return items
        offset += 500
    return None


def merge_email_rows(file_rows, event_rows):
    """The pushed file is the history (it has emails from before the webhook existed); events are newer and exact. Same email id: the event row wins field by field."""
    merged = {str(r.get("id")): dict(r) for r in file_rows if r.get("id")}
    for r in event_rows:
        old = merged.get(r["id"], {})
        row = dict(old)
        row.update({k: v for k, v in r.items() if v and k not in ("sent_at", "first_event_at")})
        row["sent_at"] = r.get("sent_at") or old.get("sent_at") or r.get("first_event_at")      # a real "sent" event, else the file's real send time, else the first event seen
        if old.get("last_event") and not r.get("scanner_click") and _status_rank(old["last_event"]) > _status_rank(r.get("last_event")):
            row["last_event"], row["event_at"] = old["last_event"], old.get("event_at")           # the file knew a stronger fact (clicked): a later weaker event (opened) must not erase it
        merged[r["id"]] = row
    return list(merged.values())


def json_file_ok(path):
    """True when the file exists and parses (an empty list is fine); False when it is missing or broken: then nothing destructive is done based on its content."""
    try:
        json.loads(Path(path).read_text(encoding="utf-8"))
        return True
    except (OSError, ValueError):
        return False


def drop_ignored(events, windows):
    """Remove web events that fall inside a window we marked as our own visit (owner tests): [{"slug", "from", "to"}]."""
    spans = []
    for w in windows:
        a, b = parse_iso(w.get("from")), parse_iso(w.get("to"))
        if w.get("slug") and a and b:
            spans.append((w["slug"], a, b))
    return [e for e in events if not any(e["slug"] == slug and a <= e["ts"] <= b for slug, a, b in spans)]


def slug_info_from_console():
    """slug -> (project name, set of the lead's numbers) from the console's lead entries (their page_url holds the slug)."""
    status, out = console_call("GET", "/v1/entries?type=lead&limit=%d" % LEAD_LIMIT)
    if status != 200:
        raise SystemExit("could not read the console leads (HTTP %s)" % status)
    info = {}
    for e in out.get("items", []):
        data = e.get("data") or {}
        m = re.search(r"/campaign/([a-z0-9-]+)", str(data.get("page_url") or data.get("page_slug") or ""))
        if not m:
            continue
        numbers = {n for n in (first_number(c.get("value")) for c in (data.get("contacts") or []) if isinstance(c, dict) and c.get("kind") in ("whatsapp", "phone")) if n}
        emails = {str(c.get("value") or "").strip().lower() for c in (data.get("contacts") or []) if isinstance(c, dict) and c.get("kind") == "email"}
        info[m.group(1)] = {"lead": data.get("name") or e.get("key"), "numbers": numbers, "emails": {x for x in emails if "@" in x}, "lead_key": e.get("key"),
                            "entry_id": e.get("id"), "status": str(data.get("status") or "").lower().replace(" ", "_"), "contacted": data.get("contacted"),
                            "campaign_key": data.get("campaign_key") or "", "last_touch": data.get("last_touch"), "next_step": data.get("next_step")}
    return info, len(out.get("items", [])) < LEAD_LIMIT


# =====================================================================================================================
# main
# =====================================================================================================================
# order of the lead stages the console knows (leads_view.STATUS_CHIP); a status that is NOT in this list (hold, rejected, do_not_contact, lost, anything the agent invented)
# is never touched by the sync
RANK = {"": 0, "new": 0, "researched": 1, "ready": 2, "queued": 2, "approved": 2, "contacted": 3, "sent": 3, "replied": 4, "interested": 5, "meeting": 6, "won": 7}
ACTIVITY_KINDS = {"email_sent", "email_delivered", "email_opened", "email_clicked", "email_bounced", "email_complained", "template_sent", "wa_failed", "wa_delivered", "wa_read",
                  "lead_reply", "demo_started", "demo_yes", "demo_finished", "page_opened", "video_played", "calculator_used", "cta_clicked"}
PER_SEND_KINDS = {"email_sent", "template_sent"}                    # one row per send (key holds the send time); every other kind is one row per lead
NO_BACKDATE = {"email_delivered", "email_opened", "email_clicked", "email_bounced", "email_complained"}   # Resend gives no event time: the row gets the time we first saw it
NEXT_STEP_MAX = 158                                                # the Leads page clips next_step at 160 characters


def real_reply(data):
    """A reply we can answer: the lead wrote / tapped (not STOP), finished the demo with yes / person, or a hand-off is open. A page click or an email click is NOT a reply."""
    demo = data.get("demo") or {}
    return bool(data.get("handoff") or demo.get("result") in ("yes", "person") or any(s.get("kind") == "lead_reply" for s in data.get("signals") or []))


def clip_next(text):
    text = " ".join(str(text or "").split())
    if len(text) <= NEXT_STEP_MAX:
        return text
    cut = text[:NEXT_STEP_MAX].rsplit(" ", 1)[0]
    return cut.rstrip(",;:") + "..."


def lead_patch(lead, data):
    """The change to the lead entry (shallow-merged by the console) or None. The stage only moves FORWARD along RANK: researched -> contacted -> replied (a real reply only);
    a STOP / spam complaint -> do_not_contact. Nothing is set when every channel failed (they were not reached). Unknown or later human-set statuses are never touched."""
    status = str(lead.get("status") or "")
    patch = {}
    if data.get("level") == "stopped":
        if status in RANK and status not in ("won", "meeting"):
            patch.update({"status": "do_not_contact", "contacted": True})
    elif status in RANK:
        target = "replied" if real_reply(data) else (None if data.get("level") == "failed" else "contacted")
        if target and RANK[target] > RANK[status]:
            patch.update({"status": target, "contacted": True})
    if data.get("sent_at") and lead.get("last_touch") != data["sent_at"]:
        patch["last_touch"] = data["sent_at"]
    nxt = clip_next(data.get("next"))
    if nxt and lead.get("next_step") != nxt:
        patch["next_step"] = nxt
    return patch or None


def activity_rows(slug, lead_name, campaign_name, data):
    """The activity entries for the lead's timeline: [{"key", "created_at" (or None), "data"}]. Keys are stable (slug + kind, plus the send time for sends), so a rerun
    changes nothing and a fact that grows (watched more of the video) is not added again."""
    out, seen = [], set()
    for sig in data.get("signals") or []:                          # oldest first: the first signal of a kind wins
        kind = sig.get("kind")
        if kind not in ACTIVITY_KINDS or not sig.get("at"):
            continue
        key = "eng-%s-%s" % (slug, kind)
        if kind in PER_SEND_KINDS:
            key += "-" + re.sub(r"\D", "", sig["at"])
        if key in seen:
            continue
        seen.add(key)
        out.append({"key": key, "created_at": None if (kind in NO_BACKDATE and not sig.get("exact")) else sig["at"],
                    "data": {"kind": kind, "text": "%s: %s" % (lead_name, sig["text"]), "campaign": campaign_name, "lead": lead_name, "at": sig["at"], "source": "engagement_sync"}})
    return out


def campaign_totals(results):
    """Numbers for the Campaigns table: sent (every email + template that went to a lead), replies (LEADS that really wrote, not button taps), and the rest."""
    t = {"sent": 0, "delivered": 0, "failed": 0, "replies": 0, "page_opens": 0}
    for d in results:
        email = d.get("email") or {}
        t["sent"] += int(d.get("sends") or 0) + int(email.get("count") or 0)
        ok = bool(d.get("delivered_at")) or email.get("status") in EMAIL_GOOD
        t["delivered"] += 1 if ok else 0
        t["failed"] += (1 if d.get("failed") else 0) + (1 if email.get("status") in ("bounced", "failed") else 0)
        t["replies"] += 1 if any(s.get("kind") == "lead_reply" for s in d.get("signals") or []) else 0
        t["page_opens"] += int((d.get("web") or {}).get("opens") or 0)
    return t


def assemble(slug, lead, crm, web, now):
    d = dict(crm)
    d["web"] = web
    d["cta_clicked"] = bool(web.get("cta"))
    d["level"] = level_of(d)
    d["headline"] = headline_of(d)
    d["next"] = next_step_of(d, now)
    d["signals"] = build_signals(d)
    d.update({"slug": slug, "lead": lead.get("lead"), "lead_key": lead.get("lead_key"), "updated": iso(now)})
    return d


def resolve_campaign(lead, campaigns):
    """The ONE campaign entry a lead belongs to: its campaign_key, else the only active campaign; otherwise None (we never guess between several)."""
    hit = campaigns.get(lead.get("campaign_key"))
    if hit:
        return hit
    active = [c for c in campaigns.values() if (c.get("data") or {}).get("status") == "active"]
    return active[0] if len(active) == 1 else None


def push_to_pages(slugs, leads, summaries, allow_delete=True, leads_complete=True):
    """Lead status, activity feed, campaign Sent / Replies and stale-card cleanup, all through the console API (bearer key). Idempotent: reruns change nothing.
    allow_delete=False (the email file was missing or unreadable) and leads_complete=False (the lead list hit the API limit) turn the destructive parts OFF: no card is
    deleted and no campaign total is overwritten from a partial picture."""
    removed = 0
    if allow_delete and leads_complete:
        status, existing = console_call("GET", "/v1/entries?type=engagement&limit=500")
        for e in (existing.get("items") or []) if status == 200 else []:
            if e.get("key") in slugs and e.get("key") not in summaries:      # a lead that is NOT messaged must not keep an old card (the boss's test once made Pride 'Delivered')
                if console_call("DELETE", "/v1/entries/%s" % e["id"])[0] == 200:
                    removed += 1
    patched = 0
    for slug, data in summaries.items():
        lead = leads[slug]
        patch = lead_patch(lead, data)
        if patch and lead.get("entry_id") and console_call("PATCH", "/v1/entries/%s" % lead["entry_id"], {"data": patch})[0] == 200:
            patched += 1
    st, camp = console_call("GET", "/v1/entries?type=campaign&limit=100")
    campaigns = {c.get("key"): c for c in (camp.get("items") or [])} if st == 200 else {}
    status, acts = console_call("GET", "/v1/entries?type=activity&limit=500")
    have = {e.get("key") for e in (acts.get("items") or [])} if status == 200 else None
    added = 0
    for slug, data in summaries.items():
        camp_entry = resolve_campaign(leads[slug], campaigns)
        camp_name = ((camp_entry or {}).get("data") or {}).get("name") or ""
        for row in activity_rows(slug, leads[slug].get("lead") or slug, camp_name, data):
            if have is None or row["key"] in have:
                continue                                                    # (if the list could not be read we add nothing rather than guess)
            st1, one = console_call("GET", "/v1/entries?type=activity&key=%s&limit=1" % row["key"])
            if st1 != 200 or one.get("items"):
                continue                                                    # past the list window an old row is still there: never rewrite it
            body = {"type": "activity", "key": row["key"], "data": row["data"]}
            if row["created_at"]:
                body["created_at"] = row["created_at"]
            if console_call("POST", "/v1/entries", body)[0] in (200, 201):
                added += 1
    totals_written = 0
    if leads_complete:
        groups = {}
        for slug, data in summaries.items():
            camp_entry = resolve_campaign(leads[slug], campaigns)
            if camp_entry:
                groups.setdefault(camp_entry["id"], (camp_entry, []))[1].append(data)
        for _cid, (camp_entry, rows) in groups.items():
            totals = campaign_totals(rows)
            if any((camp_entry.get("data") or {}).get(k) != v for k, v in totals.items()):
                if console_call("PATCH", "/v1/entries/%s" % camp_entry["id"], {"data": totals})[0] == 200:
                    totals_written += 1
    print("pages: %d stale card(s) removed, %d lead(s) updated, %d activity line(s) added, %d campaign total(s) updated" % (removed, patched, added, totals_written))


def stable(data):
    """The entry minus its own 'updated' stamp, for a change check (so an unchanged lead is not rewritten every 5 minutes)."""
    return json.dumps({k: v for k, v in data.items() if k != "updated"}, sort_keys=True, ensure_ascii=False)


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--dry", action="store_true")
    ap.add_argument("--log", default=LOG_DEFAULT)
    ap.add_argument("--crm-db", default=None)
    ap.add_argument("--projects", default=str(BACKEND / "services" / "demo_projects.json"))
    ap.add_argument("--now", default=None)
    ap.add_argument("--email-status", default=EMAIL_STATUS_DEFAULT)
    ap.add_argument("--ignore", default=IGNORE_DEFAULT)
    a = ap.parse_args(argv)
    now = parse_iso(a.now) or datetime.now(timezone.utc)
    db_path = a.crm_db
    if not db_path:
        db_path = "sales_system.db"
        try:
            for line in (BACKEND / ".env").read_text(encoding="utf-8", errors="replace").splitlines():
                if line.startswith("DB_PATH="):
                    db_path = line.split("=", 1)[1].strip().strip('"').strip("'")
        except OSError:
            pass
        if not os.path.isabs(db_path):
            db_path = str(BACKEND / db_path)
    projects = json.loads(Path(a.projects).read_text(encoding="utf-8"))
    project_by_slug = {v["slug"]: v["name"] for v in projects.values() if isinstance(v, dict) and v.get("slug")}
    leads, leads_complete = slug_info_from_console()
    slugs = [s for s in project_by_slug if s in leads]
    all_events = read_all_events()
    events_ok = all_events is not None
    email_rows = merge_email_rows(load_json_list(a.email_status, "emails"), rows_from_events(all_events) if events_ok else [])
    crm = read_crm(db_path, {s: project_by_slug[s] for s in slugs}, {s: leads[s]["numbers"] for s in slugs}, now,
                   emails_by_slug={s: leads[s].get("emails", set()) for s in slugs}, email_status=email_rows)
    with open(a.log, encoding="utf-8", errors="replace") as handle:
        events = drop_ignored(parse_log(handle, slugs), load_json_list(a.ignore))
    written = skipped = 0
    summaries = {}
    for slug in slugs:
        if crm.get(slug) is None:
            continue                                         # not messaged yet: nothing to show
        sent_at = parse_iso(crm[slug]["sent_at"])
        web = summarise_web(drop_scanner_visits([e for e in events if e["slug"] == slug], crm[slug]), sent_at)
        data = assemble(slug, leads[slug], crm[slug], web, now)
        summaries[slug] = data
        if a.dry:
            print(json.dumps(data, indent=1, ensure_ascii=False))
            continue
        status, existing = console_call("GET", "/v1/entries?type=engagement&key=%s&limit=1" % slug)
        old = (existing.get("items") or [{}])[0].get("data") if status == 200 else None
        if old and stable(old) == stable(data):
            skipped += 1
            continue
        status, _ = console_call("POST", "/v1/entries", {"type": "engagement", "key": slug, "data": data})
        written += 1 if status in (200, 201) else 0
        print("%s engagement/%s (%s)" % ("updated" if status in (200, 201) else "FAILED %s" % status, slug, data["level"]))
    print("engagement sync: %d written, %d unchanged, %d lead(s) not messaged yet" % (written, skipped, sum(1 for s in slugs if crm.get(s) is None)))
    if not a.dry:
        try:
            push_to_pages(slugs, leads, summaries, allow_delete=(json_file_ok(a.email_status) and events_ok), leads_complete=leads_complete)
        except Exception as exc:  # noqa: BLE001 - the cards are already written; a failure here must not make cron noisy or stop the next run
            print("page sync failed: %s: %s" % (type(exc).__name__, str(exc)[:160]))
    return 0


if __name__ == "__main__":
    sys.exit(main())
