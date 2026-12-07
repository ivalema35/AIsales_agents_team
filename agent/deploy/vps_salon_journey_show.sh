# Server par (vps_run.sh se): salon leads ka journey data aur lead page par kya dikhta hai. Sirf padhta hai; page check ek COPY database par hota hai (copy baad me hat jaati hai).
set -e
D=/tmp/salonj_$$; mkdir -p $D
/opt/agent-console/venv/bin/python - <<PY
import sqlite3
src = sqlite3.connect("file:/opt/agent-console/data/console.db?mode=ro", uri=True); dst = sqlite3.connect("$D/console.db"); src.backup(dst); dst.close()
PY
cd /opt/agent-console/app
CONSOLE_DATA_DIR=$D CONSOLE_PASSWORD=copy-check-pass-1 CONSOLE_API_KEY=copy-check-api-key-0123456789abcd CONSOLE_INSECURE_COOKIES=1 CONSOLE_AUTOSTART=0 /opt/agent-console/venv/bin/python - <<'PY'
import json, os, re, sqlite3
import app as m
import leads_view as lv
a = m.create_app(); c = a.test_client()
tok = re.search(r'name="csrf" value="([^"]+)"', c.get("/login").get_data(as_text=True)).group(1)
c.post("/login", data={"password": "copy-check-pass-1", "csrf": tok})
db = sqlite3.connect(os.environ["CONSOLE_DATA_DIR"] + "/console.db")
leads = db.execute("SELECT id, key, data FROM entries WHERE type='lead' AND deleted_at IS NULL AND key LIKE 'salon-%' ORDER BY id").fetchall()
eng = {k: json.loads(d) for k, d in db.execute("SELECT key, data FROM entries WHERE type='engagement' AND deleted_at IS NULL AND key LIKE 'salon-%'")}
for i, key, raw in leads:
    d, e = json.loads(raw), eng.get(key)
    ticks = " ".join(t["ch"] + "=" + t["title"].split(": ", 1)[1] for t in lv.journey(e)["ticks"] if t["ch"] == "WA") if e else "no journey data"
    html = c.get("/leads?lead=%d" % i).get_data(as_text=True)
    print("%-22s status=%-10s sends=%s slug=%s card=%s %s" % (key, d.get("status"), (e or {}).get("sends", 0), "ok" if lv.slug_of(d) == key else "missing",
          "yes" if "No message has gone to this lead yet" not in html and "jstep" in html else "no", ticks))
PY
rm -r "$D"
