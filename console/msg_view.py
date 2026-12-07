# -*- coding: utf-8 -*-
"""Lead ke saath "kya hua" (koi Flask / DB nahi, sirf data). Leads page aur Campaign page dono yahin se padhte hain, isliye ginti hamesha barabar rehti hai.

Input: lead entry ka data, uski `engagement` entry ka data (WhatsApp / email status), uski `activity` entries (haath se bheje msg bhi) aur `message` entries
(bheje gaye msg ke asli shabd: key = msg-..., data = {lead_key, lead, at, template, header, header_text, body, footer, buttons}).
"""
import re
from datetime import timezone

import leads_view as lv

SENT_KINDS = {"sent", "email_sent", "wa_sent", "whatsapp_sent", "template_sent"}
REPLY_KINDS = {"reply", "reply_received", "lead_reply"}
STOP_RE = re.compile(r"(?i)^\s*(stop|unsubscribe)\b")

# Filter ke chips: (key, label). "messaged / delivered / seen" jama (cumulative) hain: seen wali lead delivered me bhi ginti hai.
MSG_FILTERS = [("all", "All"), ("new", "Not messaged"), ("messaged", "Message sent"), ("delivered", "Delivered"), ("seen", "Seen"),
               ("replied", "Replied"), ("noreply", "No reply yet"), ("failed", "Not delivered"), ("stop", "Said STOP")]


def _when(value):
    return lv.parse_time(value) if value else None


def _data(entry):
    d = entry.get("data") if isinstance(entry, dict) else None
    return d if isinstance(d, dict) else {}


def by_lead(entries):
    """activity / message entries -> {lead name (lowercase) ya lead_key: [entry, ...]}"""
    out = {}
    for e in entries:
        d = _data(e)
        for ref in {str(d.get("lead_key") or "").strip().lower(), str(d.get("lead") or "").strip().lower()}:
            if ref:
                out.setdefault(ref, []).append(e)
    return out


def of_lead(index, key, name):
    seen, out = set(), []
    for ref in (str(key or "").strip().lower(), str(name or "").strip().lower()):
        for e in index.get(ref, []):
            if e["id"] not in seen:
                seen.add(e["id"])
                out.append(e)
    return out


def facts(lead_data, eng, acts, messages=()):
    """Ek lead ke asli events (samay ke saath). Jo record me nahi, wo None: andaaza kabhi nahi."""
    eng = eng if isinstance(eng, dict) else {}
    email = eng.get("email") if isinstance(eng.get("email"), dict) else {}
    wa = [t for t in (_when(x) for x in (eng.get("wa_sent_times") or [])) if t]
    mail = [t for t in (_when(x) for x in (email.get("sent_times") or ([email.get("sent_at")] if email.get("sent_at") else []))) if t]
    manual, reply_acts = [], []
    for a in acts:
        d = _data(a)
        t = _when(d.get("at")) or _when(a.get("created_at"))
        kind = d.get("kind")
        if not t:
            continue
        if kind in SENT_KINDS:
            manual.append(t)
        elif kind in REPLY_KINDS and not STOP_RE.match(str(d.get("text") or "").split(": ")[-1].replace("Tapped or wrote", "")):
            reply_acts.append(t)
    msg_times = [t for t in (_when(_data(m).get("at")) for m in messages) if t]
    sent = list(wa + mail)
    for t in manual + msg_times:                                   # wahi send dobara na gino (activity / message entry aur engagement ka samay thoda alag hota hai)
        if not any(abs((t - s).total_seconds()) < 300 for s in sent):
            sent.append(t)
    sent.sort()
    taps = []
    stopped = bool(eng.get("stopped")) or str((lead_data or {}).get("status") or "").lower() == "stopped"
    for tap in eng.get("taps") or []:
        if isinstance(tap, dict):
            label = str(tap.get("label") or "")
            if STOP_RE.match(label):
                stopped = True
            taps.append((_when(tap.get("at")), label, bool(STOP_RE.match(label))))
    greetings = [t for t in (_when(x) for x in (eng.get("auto_greetings") or [])) if t]
    reply_acts = [t for t in reply_acts if not any(abs((t - g).total_seconds()) < 120 for g in greetings)]      # business ka automatic greeting jawab nahi
    replies = sorted([t for t, _l, stop in taps if t and not stop] or reply_acts)
    failed = eng.get("failed") if isinstance(eng.get("failed"), dict) else None
    delivered = _when(eng.get("delivered_at")) or _when(email.get("delivered_at"))
    read = _when(eng.get("read_at"))
    if replies and not read and wa:                                # jawab aaya hai to msg dikha hi hoga
        read = replies[0]
    delivered = delivered or read
    status = str((lead_data or {}).get("status") or "").lower()
    messaged = bool(sent) or status in ("contacted", "replied")
    replied = bool(replies) or status == "replied"
    fail = bool(failed and not delivered) or (email.get("status") in ("bounced", "failed") and not wa)
    return {"sent": sent, "wa": wa, "mail": mail, "delivered": delivered, "read": read, "replies": replies, "taps": taps, "failed": failed,
            "fail": fail, "stopped": stopped, "messaged": messaged, "replied": replied,
            "greetings": greetings}


def matches(f, key):
    if key == "new":
        return not f["messaged"]
    if key == "messaged":
        return f["messaged"]
    if key == "delivered":
        return bool(f["delivered"])
    if key == "seen":
        return bool(f["read"])
    if key == "replied":
        return f["replied"]
    if key == "noreply":
        return f["messaged"] and not f["replied"] and not f["fail"] and not f["stopped"]
    if key == "failed":
        return f["fail"]
    if key == "stop":
        return f["stopped"]
    return True


def clock(t, tz, long=False):
    if not t:
        return ""
    t = t.astimezone(tz)
    hm = "%d:%02d %s" % (t.hour % 12 or 12, t.minute, "pm" if t.hour >= 12 else "am")
    return "%d %s, %s" % (t.day, t.strftime("%b"), hm) if long else hm


def day_label(d):
    return "%d %s %d" % (d.day, d.strftime("%b"), d.year)


def short_state(f, tz):
    """List row: (css class, tick glyph, shabd, kab)."""
    if f["stopped"]:
        return {"cls": "bad", "tick": "x", "label": "Said STOP", "when": ""}
    if f["replied"]:
        return {"cls": "ok", "tick": "2blue", "label": "Replied", "when": clock(f["replies"][-1], tz, True) if f["replies"] else ""}
    if f["fail"]:
        return {"cls": "bad", "tick": "x", "label": "Not delivered", "when": clock(f["sent"][-1], tz, True) if f["sent"] else ""}
    if f["read"]:
        return {"cls": "seen", "tick": "2blue", "label": "Seen, no reply", "when": clock(f["read"], tz, True)}
    if f["delivered"]:
        return {"cls": "neutral", "tick": "2", "label": "Delivered, not seen", "when": clock(f["delivered"], tz, True)}
    if f["messaged"]:
        return {"cls": "neutral", "tick": "1", "label": "Message sent", "when": clock(f["sent"][-1], tz, True) if f["sent"] else ""}
    return {"cls": "idle", "tick": "", "label": "Not messaged yet", "when": ""}


def steps(f, tz, found_on=None):
    """Found -> Sent -> Delivered -> Seen -> Replied. state: done | wait | fail."""
    out = [{"label": "Lead found", "state": "done", "when": day_label(found_on) if found_on else ""}]
    sent_when = clock(f["sent"][0], tz, True) if f["sent"] else ""
    out.append({"label": "Message sent", "state": "done" if f["messaged"] else "wait", "when": sent_when})
    if f["fail"]:
        why = lv.WA_FAIL_REASON.get((f["failed"] or {}).get("code"))
        out.append({"label": "Not delivered", "state": "fail", "when": clock(_when((f["failed"] or {}).get("at")), tz, True), "why": why if isinstance(why, str) else ""})
    else:
        out.append({"label": "Delivered", "state": "done" if f["delivered"] else "wait", "when": clock(f["delivered"], tz, True)})
    out.append({"label": "Seen", "state": "done" if f["read"] else "wait", "when": clock(f["read"], tz, True)})
    out.append({"label": "Replied", "state": "done" if f["replied"] else "wait", "when": clock(f["replies"][0], tz, True) if f["replies"] else ""})
    if f["stopped"]:
        out.append({"label": "Said STOP", "state": "fail", "when": ""})
    return out


def chat(f, messages, tz):
    """WhatsApp jaisi chat: hamare msg (out), unke jawab (in), unka automatic greeting (auto). Din badalne par 'day' line.
    Jis send ke shabd record me nahi, uske liye body = '' (page saaf likhta hai ki words save nahi hue)."""
    items, known = [], []
    for m in messages:
        d = _data(m)
        t = _when(d.get("at"))
        if not t:
            continue
        known.append(t)
        items.append({"t": t, "dir": "out", "channel": "WhatsApp", "header": str(d.get("header") or "").upper(), "header_text": str(d.get("header_text") or ""),
                      "body": str(d.get("body") or ""), "footer": str(d.get("footer") or ""),
                      "buttons": [str(b) for b in (d.get("buttons") or []) if isinstance(b, str)][:5]})
    for t in f["sent"]:
        if not any(abs((t - k).total_seconds()) < 300 for k in known):
            channel = "Email" if any(abs((t - x).total_seconds()) < 5 for x in f["mail"]) else "WhatsApp"
            items.append({"t": t, "dir": "out", "channel": channel, "header": "", "header_text": "", "body": "", "footer": "", "buttons": []})
    for t, label, _stop in f["taps"]:
        if t:
            items.append({"t": t, "dir": "in", "body": label})
    for t in f["greetings"]:
        items.append({"t": t, "dir": "auto", "body": "Their automatic greeting (not a person)"})
    items.sort(key=lambda i: i["t"])
    wa_out = [i for i in items if i["dir"] == "out" and i["channel"] == "WhatsApp"]
    for i in wa_out:
        i["tick"] = "1"
    for stamp, glyph in ((f["delivered"], "2"), (f["read"], "2blue")):      # status us aakhri msg ko milta hai jo us samay se pehle gaya tha
        if stamp:
            before = [i for i in wa_out if i["t"] <= stamp] or wa_out[:1]
            if before:
                before[-1]["tick"] = glyph
    if f["fail"] and wa_out:
        wa_out[-1]["tick"] = "x"
    out, last_day = [], None
    for i in items:
        day = i["t"].astimezone(tz).date()
        if day != last_day:
            out.append({"dir": "day", "body": day_label(day)})
            last_day = day
        i["time"] = clock(i.pop("t"), tz)
        out.append(i)
    return out


def campaign_days(rows, tz):
    """rows = [(lead info, found date | None, facts)] -> {date: {"found": [...], "sent": [...], "seen": [...], "reply": [...]}} (ek lead ek din me ek hi baar)."""
    days = {}

    def add(day, bucket, lead):
        box = days.setdefault(day, {"found": {}, "sent": {}, "seen": {}, "reply": {}})
        box[bucket][lead["id"]] = lead

    for lead, found_on, f in rows:
        if found_on:
            add(found_on, "found", lead)
        for t in f["sent"]:
            add(t.astimezone(tz).date(), "sent", lead)
        if f["read"]:
            add(f["read"].astimezone(tz).date(), "seen", lead)
        for t in f["replies"]:
            add(t.astimezone(tz).date(), "reply", lead)
    return {d: {k: sorted(v.values(), key=lambda x: x["name"].lower()) for k, v in box.items()} for d, box in days.items()}


def totals(facts_list):
    return {key: sum(1 for f in facts_list if matches(f, key)) for key, _label in MSG_FILTERS}


UTC = timezone.utc
