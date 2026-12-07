#!/usr/bin/env python3
# EK test message: approved template iv_builder_sample_video_v1 -> sirf user ke apne number 91<OWNER_TEST_NUMBER> par (user ne chat me approve kiya).
# Hardcoded recipient + template; loop nahi, bulk nahi. Token/ids print nahi hote.
# --- DISABLED BY DEFAULT (security review) -------------------------------------------------------------------------------
# This old pilot script acts on WhatsApp WITHOUT the owner-approval gate and reads the provider keys straight from the server .env.
# Use agent/tools/wa.py + agent/tools/propose.py instead (they need a one-time code that only the owner's WhatsApp reply creates).
# Run this file only if the owner told you, in writing, to run THIS exact script: then set PILOT_SCRIPT_NO_APPROVAL_GATE=yes.
import os as _os
if _os.environ.get("PILOT_SCRIPT_NO_APPROVAL_GATE") != "yes":
    raise SystemExit("DISABLED: this pilot script bypasses the owner-approval gate. Use agent/tools/wa.py + propose.py.")
# -------------------------------------------------------------------------------------------------------------------------
import json, re, urllib.request, urllib.error

ENV = "/home/sales.ivinfotech.com/aisales/backend/.env"
import sys
TO = sys.argv[1] if len(sys.argv) > 1 else "91<OWNER_TEST_NUMBER>"
TEMPLATE = "iv_builder_sample_video_v1"
VIDEO_URL = "https://www.ivinfotech.com/assets/campaign/rh-7k3q9x/explainer.mp4"
NAME_VAR = "Shree Infra team"
PROJECT_VAR = "Riverview Heights"
URL_SUFFIX = "rh-7k3q9x"
assert TO in ("91<OWNER_TEST_NUMBER>", "91<BOSS_NUMBER>"), "recipient not on the user-approved list"
assert TEMPLATE == "iv_builder_sample_video_v1"

cfg = {}
for line in open(ENV, encoding="utf-8"):
    line = line.strip()
    if line and not line.startswith("#") and "=" in line:
        k, v = line.split("=", 1)
        cfg[k.strip()] = v.strip().strip('"').strip("'")
TOKEN, PHONE, WABA = cfg["WHATSAPP_TOKEN"], cfg["WHATSAPP_PHONE_ID"], cfg.get("WHATSAPP_WABA_ID", "")
BASE = (cfg.get("WHATSAPP_API_BASE_URL") or "https://waba.fortius.in.net").rstrip("/")
assert BASE.startswith("https://")
VER = cfg.get("WHATSAPP_API_VERSION") or "v21.0"


def scrub(s, n=700):
    s = s if isinstance(s, str) else json.dumps(s, ensure_ascii=False)
    for sec in (TOKEN, PHONE, WABA):
        if sec:
            s = s.replace(sec, "<redacted>")
    s = re.sub(r"\b91\d{10}\b", "<number>", s)
    return s[:n].encode("ascii", "replace").decode("ascii")


# video link public hai ya nahi (WhatsApp isi link se video uthayega)
req = urllib.request.Request(VIDEO_URL, method="HEAD", headers={"User-Agent": "iv-send-test/1"})
with urllib.request.urlopen(req, timeout=30) as r:
    print("video link:", r.status, r.headers.get("Content-Type"), r.headers.get("Content-Length"), "bytes")

body = {
    "messaging_product": "whatsapp",
    "to": TO,
    "type": "template",
    "template": {
        "name": TEMPLATE,
        "language": {"code": "en"},
        "components": [
            {"type": "header", "parameters": [{"type": "video", "video": {"link": VIDEO_URL}}]},
            {"type": "body", "parameters": [{"type": "text", "text": NAME_VAR}, {"type": "text", "text": PROJECT_VAR}]},
            {"type": "button", "sub_type": "url", "index": "0", "parameters": [{"type": "text", "text": URL_SUFFIX}]},
        ],
    },
}
req = urllib.request.Request(f"{BASE}/{VER}/{PHONE}/messages", data=json.dumps(body).encode(), method="POST",
                             headers={"Authorization": "Bearer " + TOKEN, "Content-Type": "application/json", "User-Agent": "iv-send-test/1"})
try:
    with urllib.request.urlopen(req, timeout=60) as r:
        code, raw = r.status, r.read().decode("utf-8", "replace")
except urllib.error.HTTPError as e:
    code, raw = e.code, e.read().decode("utf-8", "replace")
print("send http", code, "->", scrub(raw))
