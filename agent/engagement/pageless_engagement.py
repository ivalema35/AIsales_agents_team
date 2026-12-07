# -*- coding: utf-8 -*-
"""pageless_engagement.py - the Journey card for leads that have NO landing page (detailing studios, owner-added leads ...).  Runs on the VPS (cron, every 5 minutes).

engagement_sync.py only knows leads with a /campaign/<slug> page. This script does the same job for every other lead, keyed by the lead's own console key (stored on the lead
as `engagement_key`, which leads_view.slug_of reads). It only READS the CRM database and WRITES `engagement` entries (and the `engagement_key` field on a lead). It never touches
lead status, activity lines or campaign totals (those stay with the owner's manual updates / engagement_sync), and it never deletes anything.

A WhatsApp template send is attributed to a lead only when the last 4 digits of the receiver (the CRM masks the rest) match one of the lead's published numbers; our own test
sends ("owner test") never count. Delivery / read / failed come from the same wamid; replies, taps and automatic greetings come from agent_inbound_feed by the lead's number.

  python3 pageless_engagement.py [--dry]
"""
import importlib.util
import json
import re
import sqlite3
import sys
from datetime import datetime, timezone
from pathlib import Path

HERE = Path("/opt/agent-console/engagement_sync.py")
spec = importlib.util.spec_from_file_location("es", str(HERE))
es = importlib.util.module_from_spec(spec)
spec.loader.exec_module(es)


def numbers_of(data):
    out = set()
    for c in data.get("contacts") or []:
        if isinstance(c, dict) and c.get("kind") in ("whatsapp", "phone", "mobile"):
            for m in re.findall(r"\+?\d[\d \-]{8,16}\d", str(c.get("value") or "")):
                n = es.first_number(m)
                if n:
                    out.add(n)
    return out


def summarise(key, name, numbers, activity, feed, now):
    last4 = {n[-4:] for n in numbers}
    sends = []
    for row in activity:
        if row["kind"] != "template_sent" or es._is_test_label(row["lead_ref"]):
            continue
        payload = es._payload(row)
        seen4 = es._last4(row.get("summary"))
        if payload.get("wamid") and seen4 and seen4 in last4:
            sends.append((row, payload))
    if not sends:
        return None
    wamids = {p["wamid"] for _, p in sends}
    times = sorted(es.iso(es.parse_iso(r["ts"])) for r, _ in sends)
    info = {"slug": key, "lead": name, "lead_key": key, "sent_at": times[0], "wa_sent_at": times[0], "wa_sent_times": times, "sends": len(sends),
            "delivered_at": None, "read_at": None, "failed": None, "taps": [], "demo": None, "handoff": False, "stopped": False, "updated": es.iso(now)}
    for row in activity:
        payload = es._payload(row)
        if row["kind"] in ("wa_delivered", "wa_read", "wa_failed") and payload.get("wamid") in wamids:
            when = es.iso(es.parse_iso(row["ts"]))
            if row["kind"] == "wa_delivered" and not info["delivered_at"]:
                info["delivered_at"] = when
            if row["kind"] == "wa_read" and not info["read_at"]:
                info["read_at"] = when
            if row["kind"] == "wa_failed" and not info["failed"]:
                info["failed"] = {"at": when, "code": payload.get("error_code"), "text": payload.get("error") or "failed"}
    first = es.parse_iso(times[0])
    for row in feed:
        received = es.parse_iso(row["received_at"])
        if row["sender"] in numbers and received and received >= first:
            if row["intent"] == "STOP":
                info["stopped"] = True
            if row["intent"] == "AUTO_REPLY":
                continue
            if es.looks_like_business_greeting(row["text"]):
                info.setdefault("auto_greetings", []).append(es.iso(received))
                continue
            label = str(row["text"] or "")[:60]
            if label and not label.startswith("[reaction"):
                info["taps"].append({"at": es.iso(received), "label": label.replace("[button] ", "")})
    return info


def same(a, b):
    drop = lambda d: {k: v for k, v in (d or {}).items() if k != "updated"}      # noqa: E731
    return drop(a) == drop(b)


def main():
    dry = "--dry" in sys.argv
    now = datetime.now(timezone.utc)
    status, out = es.console_call("GET", "/v1/entries?type=lead&limit=%d" % es.LEAD_LIMIT)
    if status != 200:
        print("could not read the console leads (HTTP %s)" % status)
        return 1
    leads = out.get("items", [])
    conn = sqlite3.connect("file:%s?mode=ro" % (es.BACKEND / "sales_system.db"), uri=True, timeout=10)
    try:
        activity = es._rows(conn, "SELECT ts, lead_ref, kind, payload_json, summary FROM agent_activity WHERE kind IN ('template_sent','wa_delivered','wa_read','wa_failed') ORDER BY id")
        feed = es._rows(conn, "SELECT sender, kind, text, intent, received_at FROM agent_inbound_feed ORDER BY id")
    finally:
        conn.close()
    status, existing = es.console_call("GET", "/v1/entries?type=engagement&limit=500")
    have = {e["key"]: e for e in (existing.get("items") or [])} if status == 200 else {}
    keyed = patched = written = sent_leads = 0
    for e in leads:
        data, key = e.get("data") or {}, e.get("key") or ""
        if re.search(r"/campaign/([a-z0-9-]+)", str(data.get("page_url") or data.get("page_slug") or "")):
            continue                                                   # a page lead: engagement_sync owns it
        if not re.match(r"^[a-z0-9][a-z0-9-]{5,60}$", key):
            continue
        if data.get("engagement_key") != key:
            keyed += 1
            if not dry:
                s, _ = es.console_call("PATCH", "/v1/entries/%s" % e["id"], {"data": {"engagement_key": key}})
                patched += 1 if s == 200 else 0
        info = summarise(key, data.get("name") or key, numbers_of(data), activity, feed, now)
        if info is None:
            continue
        sent_leads += 1
        if key in have and same(have[key].get("data"), info):
            continue
        written += 1
        if not dry:
            es.console_call("POST", "/v1/entries", {"type": "engagement", "key": key, "data": info})
    print("%s leads=%d keyed=%d (patched %d) | leads with a send=%d | engagement written=%d%s" % (
        now.strftime("%Y-%m-%d %H:%M:%S"), len(leads), keyed, patched, sent_leads, written, " (dry run)" if dry else ""))
    return 0


if __name__ == "__main__":
    sys.exit(main())
