# Server par (vps_run.sh se): SIRF PADHTA HAI. CRM leads ki ginti status aur campaign ke hisaab se. Koi naam/number nahi chhapta.
set -e
python3 - <<'PY'
import collections, json, sqlite3
db = sqlite3.connect("file:/opt/agent-console/data/console.db?mode=ro", uri=True)
rows = [(json.loads(d), json.loads(t or "[]")) for d, t in db.execute("SELECT data, tags FROM entries WHERE type='lead' AND deleted_at IS NULL")]
by = collections.Counter((str(d.get("campaign") or "(no campaign)")[:70], str(d.get("status") or "(no status)")) for d, t in rows)
print("total leads", len(rows))
for (campaign, status), n in sorted(by.items()):
    print(n, "|", status, "|", campaign)
PY
