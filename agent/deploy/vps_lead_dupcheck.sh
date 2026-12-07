# Server par (vps_run.sh se, ek *.entries.json ke saath): upload ki lead entries console me pehle se to nahi (number ya naam se). Sirf padhta hai; upload hui file baad me hat jaati hai.
set -e
python3 - <<'PY'
import glob, json, re, sqlite3
new = []
for f in glob.glob("/root/*.entries.json"):
    new += [e for e in json.load(open(f, encoding="utf-8")) if e.get("type") == "lead"]
db = sqlite3.connect("file:/opt/agent-console/data/console.db?mode=ro", uri=True)
rows = [(k, json.loads(d)) for k, d in db.execute("SELECT key, data FROM entries WHERE type='lead' AND deleted_at IS NULL")]
digits = lambda d: {re.sub(r"\D", "", m)[-10:] for c in (d.get("contacts") or []) if isinstance(c, dict) and c.get("kind") in ("phone", "mobile", "whatsapp")
                    for m in re.findall(r"\+?\d[\d \-]{8,16}\d", str(c.get("value") or ""))}
norm = lambda s: re.sub(r"[^a-z0-9]", "", str(s or "").lower())
hits = 0
for e in new:
    for key, d in rows:
        why = [w for w, ok in (("key", key == e["key"]), ("number", bool(digits(d) & digits(e["data"]))), ("name", norm(d.get("name")) == norm(e["data"]["name"]))) if ok]
        if why:
            hits += 1
            print("ALREADY THERE:", e["data"]["name"], "->", key, "(" + ", ".join(why) + ")")
print("checked", len(new), "new against", len(rows), "in the CRM; matches:", hits)
c = db.execute("SELECT data FROM entries WHERE type='campaign' AND key='online-presence-local-business-2026-11' AND deleted_at IS NULL").fetchone()
d = json.loads(c[0]) if c else {}
print("campaign now:", {k: d.get(k) for k in ("leads", "sent", "delivered", "failed", "replies", "status")})
PY
rm /root/*.entries.json
