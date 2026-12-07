# Server par chalta hai (vps_run.sh se):
#   bash agent/deploy/vps_run.sh agent/deploy/vps_console_patch.sh agent/state/console_patch.json
# Console ki entries me CHHOTA badlav (shallow merge, baaki fields jaise ke taise): console.py push poori entry badal deta hai, ye nahi.
# /root/console_patch.json = [{"type": "lead", "name_contains": "Rivanta Heritage", "data": {"page_url": "https://..."}}]
# Har item ke liye EXACTLY ek entry milni chahiye (naam ka hissa, chhote-bade akshar ka fark nahi), warna wo item chhod diya jaata hai aur bata deta hai. Kuch delete nahi hota.
# Kaam hone par file /root/pushed/<ts>/ me rakh di jaati hai (dobara kabhi nahi chalegi). API key /opt/agent-console/.env se padhi jaati hai, print nahi hoti.
python3 - <<'PY'
import json, os, re, shutil, time, urllib.request
src = "/root/console_patch.json"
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
    out = call("PATCH", "/v1/entries/%d" % hits[0]["id"], {"data": it["data"]})
    print("patched %s (id %d): %s" % (it["type"], hits[0]["id"], ", ".join(sorted(it["data"]))))
    done += 1
arch = "/root/pushed/" + time.strftime("%Y%m%d_%H%M%S")
os.makedirs(arch, exist_ok=True)
shutil.move(src, arch + "/console_patch.json")
print("%d of %d item(s) applied; file archived in %s" % (done, len(items), arch))
PY
