# Server par chalta hai (vps_run.sh se). CRM me WhatsApp DEMO RESPONDER lagata hai. Mode OFF rehta hai (kuch bhi nahi bhejta) jab tak
# owner khud apne WhatsApp se "DEMO TEST" / "DEMO ON" na bheje.
#   package banana: tar --force-local -czf agent/state/crm_demo_pkg.tgz -C backend services/demo_responder.py services/demo_projects.json services/wa_tracking.py services/wa_tracking.py
#   chalana:        bash agent/deploy/vps_run.sh agent/deploy/vps_crm_demo.sh agent/state/crm_demo_pkg.tgz agent/deploy/crm_demo_patch.py
# Sequence: backup (DB + 5 files + .env) -> patch ek TEMP copy par aazmao -> live par lagao -> import check -> migrate (naye tables, additive)
# -> sirf bos-api restart (webhook wahi chalata hai) -> health -> koi bhi dikkat ho to apne aap rollback.
set -u
B=/home/sales.ivinfotech.com/aisales/backend
TS=$(date +%Y%m%d_%H%M%S)
K=/root/backups/sales_crm_demo_$TS
PKG=/root/crm_demo_pkg.tgz
PATCH=/root/crm_demo_patch.py
FILES="api/inbound.py services/owner_channel.py database/models.py database/schema.sql config.py"
NEW="services/demo_responder.py services/demo_projects.json services/wa_tracking.py"

rollback() {
  echo "!! FAILED -> ROLLING BACK"
  cd "$B" && tar -xzf "$K/code_before.tgz" && cp -p "$K/env.backup" "$B/.env"
  rm -f services/demo_responder.py services/demo_projects.json services/wa_tracking.py
  systemctl restart bos-api; sleep 4
  echo "  bos-api: $(systemctl is-active bos-api)"
  echo "rolled back. New empty tables (demo_sessions, demo_seen) may remain in the DB; they are harmless. DB backup: $K/sales_system.db"
  exit 1
}

echo "== 1. inputs"
[ -f "$PKG" ] && [ -f "$PATCH" ] || { echo "upload missing: $PKG or $PATCH"; exit 1; }
cd "$B" || exit 1
for f in $FILES; do [ -f "$f" ] || { echo "missing live file $f - aborting"; exit 1; }; done
echo "package sha256: $(sha256sum $PKG | cut -d' ' -f1)"

echo "== 2. backup -> $K"
mkdir -p "$K" || exit 1
tar -czf "$K/code_before.tgz" $FILES || { echo "backup of code failed"; exit 1; }
cp -p .env "$K/env.backup"
./venv/bin/python - <<PY || { echo "DB backup failed"; exit 1; }
import sqlite3
db = None
for line in open(".env", encoding="utf-8", errors="replace"):
    if line.startswith("DB_PATH="):
        db = line.split("=", 1)[1].strip().strip('"').strip("'")
db = db or "sales_system.db"
src = sqlite3.connect(db)
dst = sqlite3.connect("$K/sales_system.db")
src.backup(dst)
dst.close(); src.close()
print("db backed up:", db)
PY

echo "== 3. try the patch on a TEMP copy first (live untouched)"
T=/tmp/crm_demo_try_$TS
rm -rf "$T" && mkdir -p "$T/api" "$T/services" "$T/database" || exit 1
for f in $FILES; do cp "$f" "$T/$f"; done
tar -xzf "$PKG" -C "$T" || { echo "bad package"; exit 1; }
CRM_DIR="$T" python3 "$PATCH" || { echo "patch failed on the temp copy - live untouched"; rm -rf "$T"; exit 1; }
for f in $FILES $NEW; do case "$f" in *.py) ./venv/bin/python -m py_compile "$T/$f" || { echo "compile failed: $f - live untouched"; rm -rf "$T"; exit 1; };; esac; done
echo "temp copy patched and compiled"
rm -rf "$T"

echo "== 4. apply to live"
OWN=$(stat -c %U:%G app.py)
tar -xzf "$PKG" -C "$B" || rollback
CRM_DIR="$B" python3 "$PATCH" || rollback
chown $OWN $NEW $FILES 2>/dev/null
./venv/bin/python -c "import app, api.inbound, services.demo_responder, services.wa_tracking, services.owner_channel; print('import ok')" || rollback

echo "== 5. migrate (additive CREATE TABLE IF NOT EXISTS)"
./venv/bin/python migrate.py 2>&1 | tail -3
./venv/bin/python - <<'PY' || rollback
import sqlite3
db = None
for line in open(".env", encoding="utf-8", errors="replace"):
    if line.startswith("DB_PATH="):
        db = line.split("=", 1)[1].strip().strip('"').strip("'")
db = db or "sales_system.db"
c = sqlite3.connect(db)
names = {r[0] for r in c.execute("select name from sqlite_master where type='table'")}
need = {"demo_sessions", "demo_seen"}
print("demo tables present:", sorted(need & names), "| missing:", sorted(need - names))
print("integrity:", c.execute("pragma integrity_check").fetchone()[0], "| leads:", c.execute("select count(*) from leads").fetchone()[0])
raise SystemExit(1 if need - names else 0)
PY

echo "== 6. restart bos-api (the webhook runs there)"
systemctl restart bos-api; sleep 5
st=$(systemctl is-active bos-api); echo "  bos-api: $st"
[ "$st" = "active" ] || rollback

echo "== 7. health"
KEY=$(grep '^AGENT_API_KEY=' .env | tail -1 | cut -d= -f2- | tr -d '\r\n')
for i in 1 2 3 4 5 6; do
  OUT=$(curl -s -m 10 -H "Authorization: Bearer $KEY" http://127.0.0.1:5005/api/v1/agent/health) && echo "$OUT" | grep -q '"ok"' && break
  sleep 3
done
echo "  agent health: $OUT"
echo "$OUT" | grep -q '"ok"' || rollback
echo "  POST without ?k  -> HTTP $(curl -s -o /dev/null -w '%{http_code}' -m 10 -X POST -H 'Content-Type: application/json' -d '{}' http://127.0.0.1:5005/api/v1/inbound/whatsapp)  (expect 403)"
echo "  webhook handshake wrong token -> HTTP $(curl -s -o /dev/null -w '%{http_code}' -m 10 'http://127.0.0.1:5005/api/v1/inbound/whatsapp?hub.mode=subscribe&hub.verify_token=wrong&hub.challenge=1')  (expect 403)"
echo "  site front page -> HTTP $(curl -s -o /dev/null -w '%{http_code}' -m 15 https://sales.ivinfotech.com/)"
WK=$(grep '^WHATSAPP_WEBHOOK_SECRET=' .env | tail -1 | cut -d= -f2- | tr -d '\r\n' | sed "s/[\"']//g")
EMPTY='{"entry":[]}'
echo "  verified EMPTY webhook batch -> HTTP $(curl -s -o /dev/null -w '%{http_code}' -m 10 -X POST -H 'Content-Type: application/json' -d "$EMPTY" "http://127.0.0.1:5005/api/v1/inbound/whatsapp?k=$WK")  (expect 200)"
echo "--- bos-api log since restart (only real problems):"
J=$(journalctl -u bos-api --since "-2min" --no-pager 2>/dev/null | grep -i -E "traceback|Exception|ImportError|NameError|SyntaxError|OperationalError" | head -5); echo "${J:-none}"
[ -n "$J" ] && rollback
echo "demo mode flag now: $(./venv/bin/python - <<'PY'
import sqlite3
db = None
for line in open(".env", encoding="utf-8", errors="replace"):
    if line.startswith("DB_PATH="):
        db = line.split("=", 1)[1].strip().strip('"').strip("'")
c = sqlite3.connect(db or "sales_system.db")
r = c.execute("select value from agent_flags where key='demo_mode'").fetchone()
print(r[0] if r else "(not set = OFF)")
PY
)"
echo
echo "DEPLOYED. Demo responder mode is shown above (the owner changes it with DEMO TEST / DEMO ON / DEMO OFF from his own WhatsApp); delivered/read callbacks of agent templates are now stored."
echo "Rollback by hand: cd $B && tar -xzf $K/code_before.tgz && cp -p $K/env.backup .env && rm -f $NEW && systemctl restart bos-api"
