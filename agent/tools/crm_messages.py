#!/usr/bin/env python3
"""crm_messages.py - build CRM `message` entries: the exact words of every WhatsApp template we sent (shown as a chat bubble on the Leads page).

  python crm_messages.py --crm-entries DUMP.json --out messages.entries.json [--since 2026-11-30]

Reads only local files and writes one JSON file; it sends nothing and does not touch the CRM (push the output with console.py).
Words come from the template spec (state/outreach/*_spec.json) plus the values filled in at send time (`body_params` in state/sends.jsonl,
or state/outreach/sent_values.json for sends made before 30 Nov 2026). A send whose values are unknown is skipped: nothing is guessed.
The CRM lead is found by matching the send time with the lead's `engagement` entry, then by name.
"""
import argparse
import hashlib
import json
import os
import re
from datetime import datetime
from pathlib import Path

STATE = Path(os.environ.get("AGENT_STATE_DIR") or Path(__file__).resolve().parents[1] / "state")


def when(text):
    return datetime.fromisoformat(str(text).replace("Z", "+00:00"))


def norm(text):
    return re.sub(r"[^a-z0-9]", "", str(text or "").lower())


def load_json(path, default):
    try:
        return json.loads(Path(path).read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return default


def render(spec, values):
    body = spec.get("body", "")
    for i, value in enumerate(values, 1):
        body = body.replace("{{%d}}" % i, str(value))
    return None if re.search(r"\{\{\d+\}\}", body) else body


def build(sends, specs, values_by_wamid, crm, since=""):
    leads = {e["key"]: e["data"] for e in crm if e.get("type") == "lead" and e.get("key")}
    names = {norm(d.get("name")): k for k, d in leads.items()}
    sent_at = []                                     # (time, lead key) from engagement entries
    for e in crm:
        if e.get("type") == "engagement":
            key = e["data"].get("lead_key") or next((k for k, d in leads.items() if e.get("key") and e["key"] in str(d.get("page_url") or d.get("page_slug") or "")), None)
            sent_at += [(when(t), key) for t in e["data"].get("wa_sent_times") or [] if key in leads]
    out, skipped = [], []
    for s in sends:
        if s.get("channel") != "whatsapp_template" or not s.get("wamid") or str(s.get("ts", "")) < since:
            continue
        label = str(s.get("lead") or "")
        if re.match(r"(?i)^(owner|boss|test)\b", label):
            continue
        spec = specs.get(s.get("template"))
        values = s.get("body_params") or values_by_wamid.get(s["wamid"])
        body = render(spec, values) if spec and values else None
        moment = when(s["ts"])
        near = sorted((abs((t - moment).total_seconds()), k) for t, k in sent_at)
        same_name = names.get(norm(label))
        if not same_name and len(norm(label)) >= 10:                       # CRM name is longer ("... & Academy"): only if exactly one fits
            longer = [k for n, k in names.items() if n.startswith(norm(label))]
            same_name = longer[0] if len(longer) == 1 else None
        if same_name and any(d <= 180 and k == same_name for d, k in near):
            key = same_name
        elif near and near[0][0] <= 15 and (len(near) == 1 or near[1][0] > 15 or near[1][1] == near[0][1]):
            key = near[0][1]
        else:
            key = same_name
        if not body or not key:
            skipped.append((s.get("template"), str(s.get("ts"))[:10], "no words" if not body else "no CRM lead"))
            continue
        head = spec.get("header") or {}
        out.append({"type": "message", "key": "msg-" + hashlib.sha1(s["wamid"].encode()).hexdigest()[:20], "data": {
            "lead_key": key, "lead": leads[key].get("name"), "at": moment.isoformat(), "template": s["template"],
            "header": head.get("format") or "", "header_text": head.get("text") or "", "body": body, "footer": spec.get("footer") or "",
            "buttons": [b.get("text") for b in spec.get("buttons") or [] if b.get("text")]}, "tags": ["whatsapp"]})
    return out, skipped


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--crm-entries", required=True, help="JSON list of CRM entries (types lead and engagement at least)")
    ap.add_argument("--out", required=True)
    ap.add_argument("--since", default="")
    a = ap.parse_args()
    specs = {d["name"]: d for d in (load_json(p, {}) for p in (STATE / "outreach").glob("*_spec.json")) if d.get("name")}
    sends = [json.loads(x) for x in (STATE / "sends.jsonl").read_text(encoding="utf-8").splitlines() if x.strip()]
    values = load_json(STATE / "outreach" / "sent_values.json", {})
    crm = load_json(a.crm_entries, [])
    crm = crm.get("items", []) if isinstance(crm, dict) else crm
    out, skipped = build(sends, specs, values, crm, a.since)
    Path(a.out).write_text(json.dumps(out, ensure_ascii=False, indent=1), encoding="utf-8")
    print("messages built: %d | skipped: %d %s" % (len(out), len(skipped), sorted(set(skipped))[:8]))


if __name__ == "__main__":
    main()
