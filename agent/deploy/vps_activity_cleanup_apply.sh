# Server par chalta hai (vps_run.sh se):  bash agent/deploy/vps_run.sh agent/deploy/vps_activity_cleanup_apply.sh
# vps_activity_cleanup.sh ko "apply" mode me ek baar chalata hai: flag file banata hai, cleanup chalata hai (wo flag hata deti hai). Sirf purane-format engagement_sync rows hatti hain.
touch /root/CLEANUP_APPLY
python3 - <<'PY'
import json, os, re, urllib.request
env = open("/opt/agent-console/.env", encoding="utf-8").read()
key = re.search(r"^CONSOLE_API_KEY=(.+)$", env, re.M).group(1).strip().strip('"').strip("'")
H = {"Authorization": "Bearer " + key, "Content-Type": "application/json"}
def call(method, path):
    req = urllib.request.Request("http://127.0.0.1:5010" + path, method=method, headers=H)
    with urllib.request.urlopen(req, timeout=15) as r:
        return json.load(r)
items = call("GET", "/v1/entries?type=activity&limit=500")["items"]
old = [e for e in items if re.match(r"^eng-.+-[0-9a-f]{10}$", e.get("key") or "") and not re.search(r"-\d{14}$", e.get("key") or "") and (e.get("data") or {}).get("source") == "engagement_sync"]
print("old-format engagement_sync rows to delete:", len(old))
for e in old:
    print("DELETE", e["key"], "|", (e["data"].get("text") or "")[:70])
    call("DELETE", "/v1/entries/%d" % e["id"])
print("done")
PY
rm -f /root/CLEANUP_APPLY
