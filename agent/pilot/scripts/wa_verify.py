#!/usr/bin/env python3
# Sales project ke WhatsApp BSP ka READ-ONLY check: sirf GET calls. Token/phone/WABA id kabhi print nahi hota.
# Kuch bhi create/send/delete nahi karta.
import json, os, re, sys, urllib.request, urllib.error

ENV = "/home/sales.ivinfotech.com/aisales/backend/.env"
cfg = {}
for line in open(ENV, encoding="utf-8"):
    line = line.strip()
    if not line or line.startswith("#") or "=" not in line:
        continue
    k, v = line.split("=", 1)
    cfg[k.strip()] = v.strip().strip('"').strip("'")

need = ["WHATSAPP_TOKEN", "WHATSAPP_PHONE_ID", "WHATSAPP_WABA_ID"]
print("present:", {k: bool(cfg.get(k)) for k in need + ["WHATSAPP_API_BASE_URL", "WHATSAPP_API_VERSION"]})
base = (cfg.get("WHATSAPP_API_BASE_URL") or "https://waba.fortius.in.net").rstrip("/")
ver = cfg.get("WHATSAPP_API_VERSION") or "v21.0"
print("base host:", re.sub(r"^https?://", "", base), "| version:", ver)


def get(path, params=""):
    url = f"{base}/{ver}/{path}{params}"
    req = urllib.request.Request(url, headers={"Authorization": "Bearer " + cfg["WHATSAPP_TOKEN"], "User-Agent": "iv-readonly-check/1"})
    try:
        with urllib.request.urlopen(req, timeout=20) as r:
            return r.status, json.loads(r.read().decode("utf-8", "replace") or "{}")
    except urllib.error.HTTPError as e:
        body = e.read().decode("utf-8", "replace")[:300]
        return e.code, {"_error": body}
    except Exception as e:  # network etc.
        return 0, {"_error": str(e)[:200]}


# 1) phone number health (sirf quality/tier, number print nahi)
st, d = get(cfg["WHATSAPP_PHONE_ID"], "?fields=verified_name,quality_rating,messaging_limit_tier,name_status,status,platform_type")
print("\n[phone] http", st, {k: v for k, v in d.items() if k in ("verified_name", "quality_rating", "messaging_limit_tier", "name_status", "status", "platform_type", "_error")})

# 2) templates list (pages follow karte hain, max 3 pages)
st, d = get(cfg["WHATSAPP_WABA_ID"] + "/message_templates", "?limit=100")
print("\n[templates] http", st, "keys:", list(d.keys())[:6])
rows = d.get("data", [])
pages = 1
nxt = (d.get("paging") or {}).get("next")
while nxt and pages < 3:
    try:
        req = urllib.request.Request(nxt, headers={"Authorization": "Bearer " + cfg["WHATSAPP_TOKEN"]})
        with urllib.request.urlopen(req, timeout=20) as r:
            dd = json.loads(r.read().decode())
        rows += dd.get("data", [])
        nxt = (dd.get("paging") or {}).get("next")
        pages += 1
    except Exception as e:
        print("paging stop:", str(e)[:100]); break
print("total templates:", len(rows))
from collections import Counter
print("by status:", dict(Counter(r.get("status") for r in rows)))
print("by category:", dict(Counter(r.get("category") for r in rows)))
hdr = Counter()
for r in rows:
    comps = r.get("components") or []
    h = next((c for c in comps if c.get("type") == "HEADER"), None)
    hdr[(h or {}).get("format", "NONE") if h else "NONE"] += 1
print("header formats:", dict(hdr))
print("\nsample (name | status | category | lang | header | buttons):")
for r in rows[:25]:
    comps = r.get("components") or []
    h = next((c for c in comps if c.get("type") == "HEADER"), None)
    b = next((c for c in comps if c.get("type") == "BUTTONS"), None)
    print(" ", r.get("name"), "|", r.get("status"), "|", r.get("category"), "|", r.get("language"), "|", (h or {}).get("format", "-"), "|", len((b or {}).get("buttons", [])))
# ek IMAGE-header template ka header component shape (example handle ka type dekhne ke liye; URL/handle values truncate)
for r in rows:
    for c in r.get("components") or []:
        if c.get("type") == "HEADER" and c.get("format") in ("IMAGE", "VIDEO", "DOCUMENT"):
            ex = json.dumps(c.get("example"))
            print("\nheader example shape for", r.get("name"), c.get("format"), "->", re.sub(r"[A-Za-z0-9+/=_-]{25,}", "<redacted-long-token>", ex)[:260])
            raise SystemExit(0)
