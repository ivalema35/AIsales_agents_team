# Server par chalta hai (vps_run.sh se):  bash agent/deploy/vps_run.sh agent/deploy/vps_console_add_activity.sh agent/state/console_activity.json
# Console me "activity" entries daalta hai WAQT ke saath (created_at = jab wo asal me hua). console.py push created_at nahi bhejta, isliye ye alag script hai.
# Use: owner ke apne WhatsApp se bheje messages jaise kaam jinka koi automatic record nahi banta, taaki Overview ka "Outreached" unhe bhi ginle.
# /root/console_activity.json = [{"type": "activity", "key": "manual-wa-...", "created_at": "2026-10-22T05:46:00+00:00", "data": {"kind": "whatsapp_sent", "lead": "...", "text": "..."}}]
# Har key ek hi baar banti hai (dobara chalao to "updated", duplicate nahi). Kuch delete nahi hota. Kaam hone par file /root/pushed/<ts>/ me rakh di jaati hai.
python3 - <<'PY'
import json, os, re, shutil, time, urllib.request
src = "/root/console_activity.json"
if not os.path.exists(src):
    raise SystemExit("upload missing: " + src)
env = open("/opt/agent-console/.env", encoding="utf-8").read()
key = re.search(r"^CONSOLE_API_KEY=(.+)$", env, re.M).group(1).strip().strip('"').strip("'")
items = json.load(open(src, encoding="utf-8"))
for it in items:
    assert it.get("type") == "activity" and it.get("key") and isinstance(it.get("data"), dict), "bad item: %r" % (it.get("key"),)
    body = {k: it[k] for k in ("type", "key", "data", "tags", "created_at") if k in it}
    req = urllib.request.Request("http://127.0.0.1:5010/v1/entries", method="POST", data=json.dumps(body).encode(),
                                 headers={"Authorization": "Bearer " + key, "Content-Type": "application/json"})
    with urllib.request.urlopen(req, timeout=15) as r:
        print({201: "created", 200: "updated"}.get(r.status, r.status), it["key"], it.get("created_at", ""))
arch = "/root/pushed/" + time.strftime("%Y%m%d_%H%M%S")
os.makedirs(arch, exist_ok=True)
shutil.move(src, arch + "/console_activity.json")
print("%d item(s) done; file archived in %s" % (len(items), arch))
PY
