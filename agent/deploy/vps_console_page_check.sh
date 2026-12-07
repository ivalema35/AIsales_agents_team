# Server par (vps_run.sh se): live CRM ke pages ki jaanch. Database ki ek temporary COPY par chalta hai (live data ko haath nahi lagata);
# sirf HTTP code aur ginti chhapta hai, koi naam / number nahi.
set -e
tmp=$(mktemp -d /tmp/console_check.XXXXXX)
trap 'rm -rf "$tmp"' EXIT
python3 -c "import sqlite3,sys; s=sqlite3.connect('file:/opt/agent-console/data/console.db?mode=ro', uri=True); d=sqlite3.connect(sys.argv[1]); s.backup(d); d.close()" "$tmp/c.db"
cd /opt/agent-console/app
CHECK_DB="$tmp/c.db" PYTHONDONTWRITEBYTECODE=1 /opt/agent-console/venv/bin/python - <<'PY'
import os, re
import app as A
application = A.create_app({"DB_PATH": os.environ["CHECK_DB"], "API_KEY": "k" * 32, "SECRET_KEY": "x" * 40, "TESTING": True})
c = application.test_client()
with c.session_transaction() as s:
    s["owner"] = True
def get(url):
    r = c.get(url)
    return r.status_code, r.get_data(as_text=True)
for url in ("/", "/campaigns", "/leads", "/leads?msg=seen&sort=recent", "/leads?msg=replied", "/leads/new", "/products"):
    code, html = get(url)
    print(code, url, "| lead rows:", html.count('class="lead-item"') if url.startswith("/leads") else "-")
code, html = get("/campaigns")
for cid in sorted(set(re.findall(r'href="/campaigns/(\d+)"', html))):
    code, page = get("/campaigns/" + cid)
    print(code, "/campaigns/" + cid, re.findall(r'<strong class="num">(\d+)</strong><span>([^<]+)</span>', page)[:5])
code, html = get("/leads?msg=messaged&sort=recent")
ids = re.findall(r'lead=(\d+)', html)
bad = chats = words = 0
for lid in list(dict.fromkeys(ids))[:80]:
    code, page = get("/leads?lead=" + lid)
    bad += code != 200
    chats += 'class="wa-chat"' in page
    words += 'class="wa-text"' in page
print("messaged leads opened:", len(list(dict.fromkeys(ids))[:80]), "| errors:", bad, "| with chat:", chats, "| with real words:", words)
PY
curl -s -m 10 https://sales.ivinfotech.com/static/app.css | grep -c "wa-chat" | sed 's/^/public stylesheet has new chat styles (lines): /'
journalctl -u agent-console --since "10 min ago" --no-pager 2>/dev/null | grep -c -i "traceback" | sed 's/^/server errors in last 10 min: /'
