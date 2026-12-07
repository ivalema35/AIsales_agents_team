# Server par (vps_run.sh se, ek *.patch.json ke saath): CRM ki maujooda entry me sirf diye gaye fields badalta hai (PATCH = merge, baaki data waisa hi). Kuch delete nahi.
# patch file: [{"type": "lead", "key": "...", "data": {badalne wale fields}}]. Purani values print hoti hain (wapas karne ke liye).
set -e
python3 - <<'PY'
import glob, importlib.util, json
spec = importlib.util.spec_from_file_location("es", "/opt/agent-console/engagement_sync.py")
es = importlib.util.module_from_spec(spec)
spec.loader.exec_module(es)
bad = 0
for f in glob.glob("/root/*.patch.json"):
    for it in json.load(open(f, encoding="utf-8")):
        status, out = es.console_call("GET", "/v1/entries?type=%s&limit=500" % it["type"])
        hit = [e for e in out.get("items", []) if e.get("key") == it["key"]] if status == 200 else []
        if len(hit) != 1:
            print("NOT FOUND, nothing changed:", it["type"], it["key"])
            bad += 1
            continue
        old = {k: hit[0]["data"].get(k) for k in it["data"]}
        s, _ = es.console_call("PATCH", "/v1/entries/%s" % hit[0]["id"], {"data": it["data"]})
        bad += s != 200
        print("patched" if s == 200 else "FAILED %s" % s, it["type"], it["key"], "| was:", json.dumps(old, ensure_ascii=False)[:300])
raise SystemExit(1 if bad else 0)
PY
rm /root/*.patch.json
