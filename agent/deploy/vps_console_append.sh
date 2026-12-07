# Server par chalta hai (vps_run.sh se):  bash agent/deploy/vps_run.sh agent/deploy/vps_console_append.sh agent/state/console_append.json
# Console lead entries me "ek history line jodo + chhote fields set karo" (history list ko REPLACE nahi karta, purani lines rehti hain; vps_console_patch.sh list badal deta hai).
# /root/console_append.json = [{"type": "lead", "name_contains": "Shyamal Park Lane", "set": {"status": "contacted", "contacted": true, "next_step": "..."}, "history_add": {"date": "2026-10-22", "text": "..."}}]
# Har item ke liye EXACTLY ek entry milni chahiye, warna item chhoda jaata hai aur bata deta hai. Kuch delete nahi hota. Kaam hone par file /root/pushed/<ts>/ me rakh di jaati hai.
python3 - <<'PY'
import json, os, re, shutil, time, urllib.request
src = "/root/console_append.json"
if not os.path.exists(src):
    raise SystemExit("upload missing: " + src)
env = open("/opt/agent-console/.env", encoding="utf-8").read()
key = re.search(r"^CONSOLE_API_KEY=(.+)$", env, re.M).group(1).strip().strip('"').strip("'")
H = {"Authorization": "Bearer " + key, "Content-Type": "application/json"}
def call(method, path, body=None):
    req = urllib.request.Request("http://127.0.0.1:5010" + path, method=method, headers=H, data=json.dumps(body).encode() if body is not None else None)
    with urllib.request.urlopen(req, timeout=15) as r:
        return json.load(r)
items = json.load(open(src, encoding="utf-8"))
done = 0
for it in items:
    rows = call("GET", "/v1/entries?type=%s&limit=500" % it["type"])["items"]
    hits = [r for r in rows if it["name_contains"].lower() in str((r["data"] or {}).get("name", "")).lower()]
    if len(hits) != 1:
        print("SKIPPED %r: %d matches (need exactly 1)" % (it["name_contains"], len(hits)))
        continue
    row = hits[0]
    data = dict(it.get("set") or {})
    if it.get("history_add"):
        data["history"] = list((row["data"] or {}).get("history") or []) + [it["history_add"]]
    call("PATCH", "/v1/entries/%d" % row["id"], {"data": data})
    print("updated %s (id %d): %s" % (it["type"], row["id"], ", ".join(sorted(data))))
    done += 1
arch = "/root/pushed/" + time.strftime("%Y%m%d_%H%M%S")
os.makedirs(arch, exist_ok=True)
shutil.move(src, arch + "/console_append.json")
print("%d of %d item(s) applied; file archived in %s" % (done, len(items), arch))
PY
