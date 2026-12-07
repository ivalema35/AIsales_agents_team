# Server par (vps_run.sh se): SIRF PADHTA HAI. CRM redesign ke liye: live code ke md5, entries ka data (number / email chhupa kar) aur
# template_sent record me kya-kya likha hai. Koi secret nahi chhapta.
set -e
cd /opt/agent-console/app
echo "== MD5"
md5sum *.py static/*.js static/*.css templates/* 2>/dev/null
echo "== DUMP"
python3 - <<'PY'
import base64, gzip, json, re, sqlite3
def mask(v, k=""):
    if isinstance(v, dict):
        return {kk: mask(x, kk) for kk, x in v.items()}
    if isinstance(v, list):
        return [mask(x, k) for x in v]
    if isinstance(v, str):
        v = re.sub(r"[A-Za-z0-9._%+\-]+@([A-Za-z0-9.\-]+\.[A-Za-z]{2,})", r"x@\1", v)
        v = re.sub(r"wamid\.[A-Za-z0-9+/=]+", "wamid.x", v)
        if re.match(r"^\d{4}-\d{2}-\d{2}", v):
            return v
        return re.sub(r"\+?\d[\d \-()]{7,}\d", "+91 90000 00000", v)
    return v
db = sqlite3.connect("file:/opt/agent-console/data/console.db?mode=ro", uri=True)
out = []
for i, t, key, data, tags, c, u in db.execute("SELECT id,type,key,data,tags,created_at,updated_at FROM entries WHERE deleted_at IS NULL AND type IN ('lead','campaign','activity','engagement','product','event','handoff')"):
    out.append({"id": i, "type": t, "key": key, "data": mask(json.loads(data or "{}")), "tags": json.loads(tags or "[]"), "created_at": c, "updated_at": u})
print(base64.b64encode(gzip.compress(json.dumps(out, ensure_ascii=False).encode())).decode())
print("== SALES")
s = sqlite3.connect("file:/home/sales.ivinfotech.com/aisales/backend/sales_system.db?mode=ro", uri=True)
print("kinds:", s.execute("SELECT kind, COUNT(*) FROM agent_activity GROUP BY kind").fetchall())
print("columns:", [r[1] for r in s.execute("PRAGMA table_info(agent_activity)")])
for kind in ("template_sent", "wa_delivered", "reply", "inbound", "wa_inbound"):
    r = s.execute("SELECT ts, lead_ref, payload_json FROM agent_activity WHERE kind=? ORDER BY id DESC LIMIT 2", (kind,)).fetchall()
    for ts, ref, p in r:
        print(kind, "|", ts, "|", ref, "|", json.dumps(mask(json.loads(p or "{}")), ensure_ascii=False)[:700])
PY
echo "== SYNC"
ls /opt/agent-console/*.py 2>/dev/null; crontab -l 2>/dev/null | grep -i engagement | sed -E 's/(key|secret|token)=[^ ]+/\1=x/Ig' | head -3
