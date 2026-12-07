#!/usr/bin/env python3
# EK real message: approved template iv_builder_sample_video_v1 -> Shree Infra (RERA project id 32450) ke RERA-listed mobile par.
# Number sirf temp CSV se padha jata hai (chat/log me print nahi hota, sirf masked). Pehle suppression check. Loop/bulk nahi.
# Usage: python3 - <csv_path> <project_id>
# --- DISABLED BY DEFAULT (security review) -------------------------------------------------------------------------------
# This old pilot script acts on WhatsApp WITHOUT the owner-approval gate and reads the provider keys straight from the server .env.
# Use agent/tools/wa.py + agent/tools/propose.py instead (they need a one-time code that only the owner's WhatsApp reply creates).
# Run this file only if the owner told you, in writing, to run THIS exact script: then set PILOT_SCRIPT_NO_APPROVAL_GATE=yes.
import os as _os
if _os.environ.get("PILOT_SCRIPT_NO_APPROVAL_GATE") != "yes":
    raise SystemExit("DISABLED: this pilot script bypasses the owner-approval gate. Use agent/tools/wa.py + propose.py.")
# -------------------------------------------------------------------------------------------------------------------------
import csv, glob, json, re, sqlite3, sys, urllib.request, urllib.error

CSV_PATH, PROJECT_ID = sys.argv[1], sys.argv[2]
assert PROJECT_ID == "32450"
TEMPLATE = "iv_builder_sample_video_v1"
VIDEO_URL = "https://www.ivinfotech.com/assets/campaign/rh-7k3q9x/explainer.mp4"
NAME_VAR, PROJECT_VAR, URL_SUFFIX = "Shree Infra team", "Riverview Heights", "rh-7k3q9x"
ENV = "/home/sales.ivinfotech.com/aisales/backend/.env"

rows = [r for r in csv.DictReader(open(CSV_PATH, encoding="utf-8")) if r.get("id") == PROJECT_ID]
assert len(rows) == 1 and rows[0]["promoter"].strip().upper() == "SHREE INFRA", "recipient row mismatch"
digits = re.sub(r"\D", "", rows[0]["mobile"])
digits = digits[-10:]
assert len(digits) == 10 and digits[0] in "6789", "mobile invalid"
TO = "91" + digits
MASK = "+91 ******" + digits[-4:]

# suppression (opt-out) check, read-only
blocked = False
for db in glob.glob("/home/sales.ivinfotech.com/aisales/backend/*.db"):
    try:
        c = sqlite3.connect("file:" + db + "?mode=ro", uri=True)
        for (t,) in c.execute("select name from sqlite_master where type='table' and lower(name) like '%suppress%'"):
            cols = [x[1] for x in c.execute(f"pragma table_info({t})")]
            if "identifier" in cols:
                hit = c.execute(f"select count(*) from {t} where identifier in (?,?,?,?)", (digits, "91" + digits, "+91" + digits, "+91" + digits[-10:])).fetchone()[0]
                blocked = blocked or hit > 0
    except Exception:
        pass
print("recipient:", MASK, "| suppressed:", blocked)
if blocked:
    print("ABORT: number is on the suppression list")
    sys.exit(0)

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


def scrub(s, n=600):
    s = s if isinstance(s, str) else json.dumps(s, ensure_ascii=False)
    for sec in (TOKEN, PHONE, WABA, TO, digits):
        if sec:
            s = s.replace(sec, "<redacted>")
    s = re.sub(r"\b91\d{10}\b", "<number>", s)
    return s[:n].encode("ascii", "replace").decode("ascii")


with urllib.request.urlopen(urllib.request.Request(VIDEO_URL, method="HEAD", headers={"User-Agent": "iv-send-lead/1"}), timeout=30) as r:
    print("video link:", r.status, r.headers.get("Content-Type"))

body = {
    "messaging_product": "whatsapp", "to": TO, "type": "template",
    "template": {"name": TEMPLATE, "language": {"code": "en"}, "components": [
        {"type": "header", "parameters": [{"type": "video", "video": {"link": VIDEO_URL}}]},
        {"type": "body", "parameters": [{"type": "text", "text": NAME_VAR}, {"type": "text", "text": PROJECT_VAR}]},
        {"type": "button", "sub_type": "url", "index": "0", "parameters": [{"type": "text", "text": URL_SUFFIX}]},
    ]},
}
req = urllib.request.Request(f"{BASE}/{VER}/{PHONE}/messages", data=json.dumps(body).encode(), method="POST",
                             headers={"Authorization": "Bearer " + TOKEN, "Content-Type": "application/json", "User-Agent": "iv-send-lead/1"})
try:
    with urllib.request.urlopen(req, timeout=60) as r:
        code, raw = r.status, r.read().decode("utf-8", "replace")
except urllib.error.HTTPError as e:
    code, raw = e.code, e.read().decode("utf-8", "replace")
print("send http", code, "->", scrub(raw))
