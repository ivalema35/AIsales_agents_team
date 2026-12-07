# Server par chalta hai (vps_run.sh se):  bash agent/deploy/vps_run.sh agent/deploy/vps_activity_cleanup.sh        (DRY: sirf dikhata hai)
#                                         CLEANUP_APPLY=1 bash agent/deploy/vps_run.sh agent/deploy/vps_activity_cleanup.sh   (env server tak nahi jaata: neeche apply flag file se)
# Ek baar ka safai kaam (2026-10-17): engagement_sync ne pehle activity keys "eng-<slug>-<kind>-<10 hex hash>" me banayi thi; ab keys "eng-<slug>-<kind>" (sends ke liye + 14 digit samay) hain,
# isliye feed me ek hi fact do baar dikh raha hai. Ye script purane-format wali ENGAGEMENT-SYNC ki activity rows (source = engagement_sync) hatati hai. Dusri kisi entry ko haath nahi lagata.
# Apply karne ke liye server par /root/CLEANUP_APPLY file honi chahiye (ye script use khud nahi banati: vps_activity_cleanup_apply.sh banata hai).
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
print("activity entries:", len(items), "| old-format engagement_sync rows:", len(old))
apply = os.path.exists("/root/CLEANUP_APPLY")
for e in old:
    print(("DELETE " if apply else "would delete "), e["key"], "|", (e["data"].get("text") or "")[:70])
    if apply:
        call("DELETE", "/v1/entries/%d" % e["id"])
if apply:
    os.remove("/root/CLEANUP_APPLY")
    print("done; flag removed")
else:
    print("(dry run: create /root/CLEANUP_APPLY on the server to apply)")
PY
