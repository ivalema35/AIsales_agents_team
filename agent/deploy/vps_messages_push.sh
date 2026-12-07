# Server par (vps_run.sh se, agent/state/messages.entries.json ke saath):
#   bash agent/deploy/vps_run.sh agent/deploy/vps_messages_push.sh agent/state/messages.entries.json
# Sirf `message` type ki entries upsert karta hai (bheje gaye WhatsApp msg ke shabd, Leads page ki chat ke liye). Baaki koi entry nahi chhuta, kuch delete nahi.
set -e
python3 - <<'PY'
import importlib.util, json
spec = importlib.util.spec_from_file_location("es", "/opt/agent-console/engagement_sync.py")
es = importlib.util.module_from_spec(spec)
spec.loader.exec_module(es)
items = json.load(open("/root/messages.entries.json", encoding="utf-8"))
assert all(i.get("type") == "message" and i.get("key") for i in items), "only message entries are allowed here"
new = updated = bad = 0
for it in items:
    status, _out = es.console_call("POST", "/v1/entries", it)
    new += status == 201
    updated += status == 200
    bad += status not in (200, 201)
print("message entries: new %d, updated %d, failed %d" % (new, updated, bad))
raise SystemExit(1 if bad else 0)
PY
