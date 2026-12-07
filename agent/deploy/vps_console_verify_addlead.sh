# Server par chalta hai (vps_run.sh se): Add lead form deploy ke baad sirf PADHTA hai (kuch likhta nahi).
echo "== routes (no login: /leads/new must redirect to login = 302; unsigned POST must also redirect, never 500)"
curl -s -o /dev/null -w "%{http_code} GET /leads/new\n" -m 10 http://127.0.0.1:5010/leads/new
curl -s -o /dev/null -w "%{http_code} POST /leads/new\n" -m 10 -X POST -d 'name=x' http://127.0.0.1:5010/leads/new
echo "== static files"
curl -s -o /dev/null -w "%{http_code} lead_form.js\n" -m 10 http://127.0.0.1:5010/static/lead_form.js
curl -s -m 10 http://127.0.0.1:5010/static/app.css | grep -c "form-card" | sed 's/^/form-card rules in app.css: /'
echo "== public through LiteSpeed"
curl -s -o /dev/null -w "%{http_code} https://sales.ivinfotech.com/leads/new (302 expected)\n" -m 15 https://sales.ivinfotech.com/leads/new
echo "== entries unchanged"
python3 - <<'PY'
import sqlite3
c = sqlite3.connect("file:/opt/agent-console/data/console.db?mode=ro", uri=True)
print(dict(c.execute("SELECT type, COUNT(*) FROM entries WHERE deleted_at IS NULL GROUP BY type").fetchall()))
PY
echo "== errors in the last 5 minutes"
journalctl -u agent-console --since "5 min ago" --no-pager 2>/dev/null | grep -i -E "traceback|error|exception" | head -5 || true
echo "(none above = clean)"
echo "== dashboard: files carry the new Add lead button"
curl -s -m 10 http://127.0.0.1:5010/static/lead_calendar.js | grep -c "lc-add" | sed 's/^/lead_calendar.js mentions lc-add: /'
grep -c 'id="f-date"' /opt/agent-console/app/templates/lead_new.html | sed 's/^/lead_new.html has the day field: /'
grep -c 'id="lc-add"' /opt/agent-console/app/templates/overview.html | sed 's/^/overview.html has the button: /'
