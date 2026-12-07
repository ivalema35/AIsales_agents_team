# Server par chalta hai (vps_run.sh se):  bash agent/deploy/vps_run.sh agent/deploy/vps_console_dump_campaign.sh
# SIRF PADHTA HAI: console ke saare "campaign" entries ka poora JSON dikhata hai (naya campaign banane se pehle format dekhne ke liye). API key /opt/agent-console/.env se padhi jaati hai, kabhi print nahi hoti.
python3 - <<'PY'
import json, re, urllib.request
env = open("/opt/agent-console/.env", encoding="utf-8").read()
key = re.search(r"^CONSOLE_API_KEY=(.+)$", env, re.M).group(1).strip().strip('"').strip("'")
req = urllib.request.Request("http://127.0.0.1:5010/v1/entries?type=campaign&limit=50", headers={"Authorization": "Bearer " + key})
with urllib.request.urlopen(req, timeout=15) as r:
    out = json.load(r)
for e in out.get("items", []):
    print("KEY:", e.get("key"), "| tags:", e.get("tags"), "| created:", e.get("created_at"))
    print(json.dumps(e.get("data"), ensure_ascii=False, indent=1)[:6000])
PY
