# Server par (vps_run.sh se), SIRF PADHTA HAI: console ke campaign / handoff / approval / event entries (kaun si fields, kaisi values). Koi contact/secret print nahi hota.
python3 - <<'PY'
import json, re, urllib.request
env = open("/opt/agent-console/.env", encoding="utf-8").read()
key = re.search(r"^CONSOLE_API_KEY=(.+)$", env, re.M).group(1).strip().strip('"').strip("'")
def get(t, n=200):
    req = urllib.request.Request("http://127.0.0.1:5010/v1/entries?type=%s&limit=%d" % (t, n), headers={"Authorization": "Bearer " + key})
    return json.load(urllib.request.urlopen(req, timeout=20))["items"]
for t in ("campaign", "handoff", "approval", "event"):
    items = get(t)
    print("==", t, len(items))
    for e in items:
        d = e["data"] or {}
        print(" id=%s key=%s created=%s updated=%s" % (e["id"], e.get("key"), e["created_at"][:16], e["updated_at"][:16]))
        print("   ", json.dumps(d, ensure_ascii=False)[:3500])
PY
