#!/usr/bin/env python3
# READ-ONLY: sirf GET. 2 templates (naya video+URL wala aur purana test) ka status. Token/ids print nahi hote.
import json, re, urllib.request, urllib.error

ENV = "/home/sales.ivinfotech.com/aisales/backend/.env"
cfg = {}
for line in open(ENV, encoding="utf-8"):
    line = line.strip()
    if line and not line.startswith("#") and "=" in line:
        k, v = line.split("=", 1)
        cfg[k.strip()] = v.strip().strip('"').strip("'")
TOKEN, WABA = cfg["WHATSAPP_TOKEN"], cfg["WHATSAPP_WABA_ID"]
BASE = (cfg.get("WHATSAPP_API_BASE_URL") or "https://waba.fortius.in.net").rstrip("/")
assert BASE.startswith("https://")
VER = cfg.get("WHATSAPP_API_VERSION") or "v21.0"


def get(url):
    req = urllib.request.Request(url, headers={"Authorization": "Bearer " + TOKEN, "User-Agent": "iv-status/1"})
    try:
        with urllib.request.urlopen(req, timeout=40) as r:
            return json.loads(r.read().decode())
    except Exception as e:
        return {"_error": str(e)[:120].replace(TOKEN, "<x>").replace(WABA, "<x>")}


url, rows, pages = f"{BASE}/{VER}/{WABA}/message_templates?limit=100", [], 0
while url and pages < 6:
    d = get(url)
    rows += [r for r in d.get("data", []) if isinstance(r, dict)]
    nxt = (d.get("paging") or {}).get("next") if isinstance(d.get("paging"), dict) else None
    url = nxt if (isinstance(nxt, str) and nxt.startswith(BASE)) else None
    pages += 1
print("total templates:", len(rows))
for r in rows:
    if str(r.get("name")) in ("iv_builder_sample_video_v1", "ivtest_video_header_20261009"):
        hdr = next((c for c in r.get("components", []) if isinstance(c, dict) and c.get("type") == "HEADER"), {})
        print(r.get("name"), "|", r.get("status"), "|", r.get("category"), "| header:", hdr.get("format"),
              "| quality:", (r.get("quality_score") or {}).get("score") if isinstance(r.get("quality_score"), dict) else None,
              "| rejected_reason:", str(r.get("rejected_reason"))[:160])
from collections import Counter
print("all statuses:", dict(Counter(r.get("status") for r in rows)))
