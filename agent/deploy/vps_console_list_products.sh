# Server par (vps_run.sh se), SIRF PADHTA HAI: console me jitne product entries hain (naam, tagline, buyers).
python3 - <<'PY'
import json, re, urllib.request
env = open("/opt/agent-console/.env", encoding="utf-8").read()
key = re.search(r"^CONSOLE_API_KEY=(.+)$", env, re.M).group(1).strip().strip('"').strip("'")
req = urllib.request.Request("http://127.0.0.1:5010/v1/entries?type=product&limit=50", headers={"Authorization": "Bearer " + key})
for e in json.load(urllib.request.urlopen(req, timeout=20))["items"]:
    d = e["data"] or {}
    print("-", e.get("key"), "|", d.get("name"), "|", d.get("tagline"), "|", str(d.get("buyers"))[:220])
PY
