# Server par (vps_run.sh se), SIRF PADHTA HAI: console ki activity entries ka SHAPE (kaun si fields hoti hain, kind-wise ginti) + ek engagement entry ke top-level keys. Koi number/address print nahi hota.
python3 - <<'PY'
import json, re, urllib.request, collections
env = open("/opt/agent-console/.env", encoding="utf-8").read()
key = re.search(r"^CONSOLE_API_KEY=(.+)$", env, re.M).group(1).strip().strip('"').strip("'")
def get(t, n=500):
    req = urllib.request.Request("http://127.0.0.1:5010/v1/entries?type=%s&limit=%d" % (t, n), headers={"Authorization": "Bearer " + key})
    return json.load(urllib.request.urlopen(req, timeout=20))["items"]
acts = get("activity")
print("activity entries:", len(acts))
print("by kind:", dict(collections.Counter((a["data"] or {}).get("kind") for a in acts)))
print("field names used:", sorted({k for a in acts for k in (a["data"] or {})}))
for a in acts[:4]:
    d = dict(a["data"] or {}); d.pop("text", None)
    print(a["created_at"], a.get("key"), json.dumps(d)[:200], "|", str((a["data"] or {}).get("text"))[:90])
eng = get("engagement", 3)
print("engagement keys:", [sorted((e["data"] or {}).keys()) for e in eng][:2])
leads = get("lead", 2000)
print("leads:", len(leads), "| created_at range:", min(l["created_at"] for l in leads)[:10], "..", max(l["created_at"] for l in leads)[:10])
print("lead created per day:", dict(sorted(collections.Counter(l["created_at"][:10] for l in leads).items())))
PY
