# Server par chalta hai (vps_run.sh se):  bash agent/deploy/vps_run.sh agent/deploy/vps_console_summary.sh
# Sirf padhta hai: Agent Console (sales.ivinfotech.com) me abhi kaun si entries hain - type ke hisaab se ginti, har lead ka status/contacted/page_url,
# activity ki aakhri entries, engagement keys, campaigns. API key /opt/agent-console/.env se padhi jaati hai aur kabhi print nahi hoti.
python3 - <<'PY'
import json, re, urllib.request
env = open("/opt/agent-console/.env", encoding="utf-8").read()
key = re.search(r"^CONSOLE_API_KEY=(.+)$", env, re.M).group(1).strip().strip('"').strip("'")
def get(t, limit=200):
    req = urllib.request.Request("http://127.0.0.1:5010/v1/entries?type=%s&limit=%d" % (t, limit), headers={"Authorization": "Bearer " + key})
    return json.load(urllib.request.urlopen(req, timeout=15)).get("items", [])
types = ["campaign", "lead", "activity", "engagement", "handoff", "approval", "event", "product", "email_event"]
data = {t: get(t) for t in types}
print("== entries per type:", {t: len(v) for t, v in data.items()})
print("== campaigns")
for e in data["campaign"]:
    d = e["data"]
    print("  ", e.get("key"), "| status:", d.get("status"), "| start:", d.get("start"), "| end:", d.get("end"), "| fields:", sorted(d.keys())[:14])
print("== leads (status / contacted / page_url / engagement entry?)")
eng = {e.get("key") for e in data["engagement"]}
for e in data["lead"]:
    d = e["data"]
    m = re.search(r"/campaign/([a-z0-9-]+)", str(d.get("page_url") or ""))
    slug = m.group(1) if m else ""
    print("  %-34s status=%-11s contacted=%-6s page=%s engagement=%s updated=%s" % (str(d.get("name"))[:34], d.get("status"), d.get("contacted"), "yes" if slug else "NO", "yes" if slug in eng else "no", e.get("updated_at")))
print("== newest 10 activity entries")
for e in data["activity"][:10]:
    d = e["data"]
    print("  ", e.get("created_at"), d.get("kind"), "|", str(d.get("summary") or d.get("text") or "")[:90])
print("== newest 8 email events from the Resend webhook (address masked)")
for e in data["email_event"][:8]:
    d = e["data"]
    to = str(d.get("to") or "")
    print("  ", d.get("at"), d.get("type"), "|", (to[:2] + "***@" + to.split("@")[-1]) if "@" in to else "?", "|", str(d.get("subject") or "")[:50])
print("== handoffs / approvals")
for t in ("handoff", "approval"):
    for e in data[t][:5]:
        print("  ", t, e.get("created_at"), json.dumps(e["data"])[:120])
PY
