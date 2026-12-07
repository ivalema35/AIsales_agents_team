#!/usr/bin/env python3
# Sales project ke BSP par EK real template Meta approval ke liye submit karta hai: VIDEO header + body (2 variables) + URL button + quick replies.
# Koi message SEND nahi hota, kuch delete nahi hota. Token/phone id/WABA id kabhi print nahi hote.
# Usage (server par): python3 - /path/to/video.mp4   (script stdin se aati hai)
# --- DISABLED BY DEFAULT (security review) -------------------------------------------------------------------------------
# This old pilot script acts on WhatsApp WITHOUT the owner-approval gate and reads the provider keys straight from the server .env.
# Use agent/tools/wa.py + agent/tools/propose.py instead (they need a one-time code that only the owner's WhatsApp reply creates).
# Run this file only if the owner told you, in writing, to run THIS exact script: then set PILOT_SCRIPT_NO_APPROVAL_GATE=yes.
import os as _os
if _os.environ.get("PILOT_SCRIPT_NO_APPROVAL_GATE") != "yes":
    raise SystemExit("DISABLED: this pilot script bypasses the owner-approval gate. Use agent/tools/wa.py + propose.py.")
# -------------------------------------------------------------------------------------------------------------------------
import json, re, sys, urllib.request, urllib.error, urllib.parse
from pathlib import Path

ENV = "/home/sales.ivinfotech.com/aisales/backend/.env"
NAME = "iv_builder_sample_video_v1"
assert re.fullmatch(r"[a-z0-9_]{5,60}", NAME)
VIDEO = Path(sys.argv[1])
assert VIDEO.exists() and VIDEO.stat().st_size < 16 * 1024 * 1024, "video missing or >16MB"

cfg = {}
for line in open(ENV, encoding="utf-8"):
    line = line.strip()
    if line and not line.startswith("#") and "=" in line:
        k, v = line.split("=", 1)
        cfg[k.strip()] = v.strip().strip('"').strip("'")
TOKEN, WABA, PHONE = cfg.get("WHATSAPP_TOKEN", ""), cfg.get("WHATSAPP_WABA_ID", ""), cfg.get("WHATSAPP_PHONE_ID", "")
assert TOKEN and WABA
BASE = (cfg.get("WHATSAPP_API_BASE_URL") or "https://waba.fortius.in.net").rstrip("/")
assert BASE.startswith("https://")
VER = cfg.get("WHATSAPP_API_VERSION") or "v21.0"
SECRETS = [s for s in (TOKEN, WABA, PHONE) if s]


def scrub(x, limit=700):
    s = x if isinstance(x, str) else json.dumps(x, ensure_ascii=False)
    for sec in SECRETS:
        s = s.replace(sec, "<redacted>")
    s = re.sub(r"[A-Za-z0-9+/=_:-]{40,}", "<redacted-long>", s)
    return s[:limit].encode("ascii", "replace").decode("ascii")


class NoRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, *a, **k):
        return None


OPENER = urllib.request.build_opener(NoRedirect)


def call(method, url, body=None, headers=None, data=None):
    h = {"Authorization": "Bearer " + TOKEN, "User-Agent": "iv-tpl-submit/1"}
    if headers:
        h.update(headers)
    if body is not None:
        data = json.dumps(body).encode()
        h["Content-Type"] = "application/json"
    req = urllib.request.Request(url, data=data, method=method, headers=h)
    try:
        with OPENER.open(req, timeout=90) as r:
            raw, code = r.read().decode("utf-8", "replace"), r.status
    except urllib.error.HTTPError as e:
        raw, code = e.read().decode("utf-8", "replace"), e.code
    except Exception as e:
        return 0, {"_error": scrub(str(e), 200)}
    try:
        return code, json.loads(raw)
    except Exception:
        return code, {"_raw": scrub(raw, 300)}


def all_templates():
    url, rows, pages = f"{BASE}/{VER}/{WABA}/message_templates?limit=100", [], 0
    while url and pages < 6:
        code, d = call("GET", url)
        if not isinstance(d, dict):
            break
        rows += [r for r in d.get("data", []) if isinstance(r, dict)] if isinstance(d.get("data"), list) else []
        nxt = (d.get("paging") or {}).get("next") if isinstance(d.get("paging"), dict) else None
        url = nxt if (isinstance(nxt, str) and nxt.startswith(BASE)) else None
        pages += 1
    return rows


print("== 1. duplicate check")
existing = [r for r in all_templates() if str(r.get("name")) == NAME]
if existing:
    print("  ABORT: template already exists:", scrub([(r.get("name"), r.get("status")) for r in existing]))
    sys.exit(0)
print("  ok, name is free")

print("== 2. video upload (resumable)")
code, app = call("GET", f"{BASE}/{VER}/app?fields=id")
app_id = app.get("id") if isinstance(app, dict) else None
assert app_id and re.fullmatch(r"[A-Za-z0-9_]+", str(app_id)), "app id not found"
SECRETS.append(str(app_id))
blob = VIDEO.read_bytes()
q = urllib.parse.urlencode({"file_length": len(blob), "file_type": "video/mp4", "file_name": "iv_builder_sample.mp4"})
code, up = call("POST", f"{BASE}/{VER}/{app_id}/uploads?{q}")
sid = up.get("id") if isinstance(up, dict) else None
assert sid and re.fullmatch(r"upload:[A-Za-z0-9+/=_:?&.%-]+", str(sid)), "upload session failed: " + scrub(up, 200)
SECRETS.append(str(sid))
code, fin = call("POST", f"{BASE}/{VER}/{sid}", data=blob, headers={"file_offset": "0", "Content-Type": "application/octet-stream"})
handle = fin.get("h") if isinstance(fin, dict) else None
assert handle, "handle not returned: " + scrub(fin, 200)
SECRETS.append(str(handle))
print(f"  uploaded {len(blob)//1024} KB -> handle received")

print("== 3. create template (MARKETING, en)")
body = {
    "name": NAME, "language": "en", "category": "MARKETING",
    "components": [
        {"type": "HEADER", "format": "VIDEO", "example": {"header_handle": [handle]}},
        {"type": "BODY",
         "text": "Hi {{1}}, if enquiries for {{2}} arrive on WhatsApp, a project page and a simple lead board can keep every one of them on track. The video above shows the idea, and your personal sample page is linked below. Want us to build it free? Tap YES.",
         "example": {"body_text": [["Shree Infra team", "Riverview Heights"]]}},
        {"type": "FOOTER", "text": "Reply STOP to opt out"},
        {"type": "BUTTONS", "buttons": [
            {"type": "URL", "text": "View your sample", "url": "https://www.ivinfotech.com/campaign/{{1}}", "example": ["https://www.ivinfotech.com/campaign/rh-7k3q9x"]},
            {"type": "QUICK_REPLY", "text": "Yes, send the sample"},
            {"type": "QUICK_REPLY", "text": "No, thanks"},
        ]},
    ],
}
code, res = call("POST", f"{BASE}/{VER}/{WABA}/message_templates", body=body)
print("  http", code, "->", scrub(res, 500))
ok = 200 <= code < 300 and isinstance(res, dict) and res.get("id")

print("== 4. status")
for r in all_templates():
    if str(r.get("name")) == NAME:
        hdr = next((c for c in r.get("components", []) if isinstance(c, dict) and c.get("type") == "HEADER"), {})
        btn = next((c for c in r.get("components", []) if isinstance(c, dict) and c.get("type") == "BUTTONS"), {})
        print("  ", scrub(str(r.get("name")), 60), "|", scrub(str(r.get("status")), 20), "|", scrub(str(r.get("category")), 20), "| header:", scrub(str(hdr.get("format")), 12),
              "| buttons:", [b.get("type") for b in btn.get("buttons", [])], "| rejected_reason:", scrub(str(r.get("rejected_reason")), 120))
print("DONE" if ok else "NOT CREATED - see error above", "(koi message send nahi hua, kuch delete nahi hua)")
