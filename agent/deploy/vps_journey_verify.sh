# Server par chalta hai (vps_run.sh se): Journey card ka check, ek COPY database par (asli data aur asli password ko haath nahi lagata; copy baad me hat jaati hai).
set -e
D=/tmp/jcheck_$$; mkdir -p $D
/opt/agent-console/venv/bin/python - <<PY
import sqlite3
src = sqlite3.connect("file:/opt/agent-console/data/console.db?mode=ro", uri=True); dst = sqlite3.connect("$D/console.db"); src.backup(dst); dst.close()
PY
cd /opt/agent-console/app
CONSOLE_DATA_DIR=$D CONSOLE_PASSWORD=copy-check-pass-1 CONSOLE_API_KEY=copy-check-api-key-0123456789abcd CONSOLE_INSECURE_COOKIES=1 CONSOLE_AUTOSTART=0 /opt/agent-console/venv/bin/python - <<'PY'
import re, sqlite3, json, os
import app as m
a = m.create_app(); c = a.test_client()
page = c.get("/login").get_data(as_text=True)
tok = re.search(r'name="csrf" value="([^"]+)"', page).group(1)
c.post("/login", data={"password": "copy-check-pass-1", "csrf": tok})
db = sqlite3.connect(os.environ["CONSOLE_DATA_DIR"] + "/console.db")
rows = db.execute("SELECT id, key, data FROM entries WHERE type='lead' AND deleted_at IS NULL").fetchall()
eng = {r[0] for r in db.execute("SELECT key FROM entries WHERE type='engagement' AND deleted_at IS NULL")}
def show(label, pick):
    r = pick()
    if not r:
        print(label, "-> (none found)"); return
    html = c.get("/leads?lead=%d" % r[0]).get_data(as_text=True)
    print("%-34s %-40s journey card=%s | steps=%s | placeholder=%s | status=%s" % (label, r[1][:40], "Journey" in html and 'class="tile glass journey"' in html, "jgroups" in html and "jstep" in html, "No message has gone to this lead yet" in html, "ok"))
sent = [r for r in rows if r[1] in eng and not json.loads(r[2]).get("page_slug") and not json.loads(r[2]).get("page_url")]
unsent = [r for r in rows if r[1] not in eng and not json.loads(r[2]).get("page_slug") and not json.loads(r[2]).get("page_url")]
page_leads = [r for r in rows if json.loads(r[2]).get("page_slug") or json.loads(r[2]).get("page_url")]
show("messaged, no page (new type)", lambda: sent[0] if sent else None)
show("never messaged", lambda: unsent[0] if unsent else None)
show("old lead with a page", lambda: page_leads[0] if page_leads else None)
print("messaged page-less leads with a card:", len(sent), "| never messaged:", len(unsent), "| page leads:", len(page_leads))
for path in ("/leads", "/", "/campaigns", "/leads/new"):
    print(path, c.get(path).status_code)
PY
rm -rf $D
