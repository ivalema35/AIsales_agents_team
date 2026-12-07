#!/bin/bash
# Deploys the agent-API change to the sales CRM on the VPS, with automatic rollback on any failure.
# Run as root ON THE SERVER:  bash deploy_crm.sh      (package + env additions are uploaded to $W first)
# Prepared 2026-10-15. Backup dir $K must already exist (DB online backup, code_before.tgz, env.backup).
set -u
B=/home/sales.ivinfotech.com/aisales/backend
W=/root/deploy_agent_20261015
K=/root/backups/sales_crm_20261015
SERVICES="bos-api bos-poller bos-worker bos-scheduler bos-scraper"

rollback() {
  echo "!! FAILED -> ROLLING BACK"
  cd "$B" && tar -xzf "$K/code_before.tgz" && cp -p "$K/env.backup" "$B/.env"
  # new files from the package are harmless if left, but remove the ones that did not exist before
  rm -f api/agent.py services/agent_service.py services/owner_channel.py services/whatsapp_message.py
  for s in $SERVICES; do systemctl restart "$s"; done
  sleep 3
  for s in $SERVICES; do echo "  $s: $(systemctl is-active $s)"; done
  echo "rolled back (new empty tables may remain in the DB; they are harmless). DB backup: $K/sales_system.db"
  exit 1
}

test -d "$K" && test -f "$K/code_before.tgz" || { echo "no backup found at $K - aborting before touching anything"; exit 1; }
cd "$B" || exit 1

echo "== 1. copy new code (tests are NOT copied)"
tar -xzf "$W/crm_deploy.tgz" --exclude=tests || rollback

echo "== 2. import check (loads the app module only, starts nothing)"
./venv/bin/python -c "import app, api.agent, services.owner_channel, services.agent_service; print('import ok')" || rollback

echo "== 3. migrate (additive CREATE TABLE IF NOT EXISTS + backfill)"
./venv/bin/python migrate.py 2>&1 | tail -4
./venv/bin/python - <<'PY' || rollback
import sqlite3, os, re
db = None
for line in open(".env", encoding="utf-8", errors="replace"):
    if line.startswith("DB_PATH="):
        db = line.split("=", 1)[1].strip().strip('"').strip("'")
db = db or "sales_system.db"
c = sqlite3.connect(db)
names = {r[0] for r in c.execute("select name from sqlite_master where type='table'")}
need = {"owner_inbox", "agent_approvals", "agent_flags", "agent_activity", "agent_handoffs", "agent_inbound_feed"}
miss = need - names
print("new tables present:", sorted(need & names), "| missing:", sorted(miss))
print("integrity:", c.execute("pragma integrity_check").fetchone()[0], "| leads:", c.execute("select count(*) from leads").fetchone()[0])
raise SystemExit(1 if miss else 0)
PY

echo "== 4. env additions (agent key + owner number) - only if not there yet"
# the additions file was written on Windows: strip carriage returns (a trailing \r made the key an invalid HTTP header)
if ! grep -q '^AGENT_API_KEY=' .env; then printf '\n' >> .env; tr -d '\r' < "$W/server_env_additions" >> .env; fi
grep -c '^AGENT_API_KEY=' .env | sed 's/^/  AGENT_API_KEY lines: /'

echo "== 5. restart services one by one"
for s in $SERVICES; do
  systemctl restart "$s"; sleep 3
  st=$(systemctl is-active "$s"); echo "  $s: $st"
  [ "$st" = "active" ] || rollback
done

echo "== 6. health checks"
sleep 3
KEY=$(grep '^AGENT_API_KEY=' .env | tail -1 | cut -d= -f2- | tr -d '\r\n')
for i in 1 2 3 4 5 6; do
  OUT=$(curl -s -m 10 -H "Authorization: Bearer $KEY" http://127.0.0.1:5005/api/v1/agent/health) && echo "$OUT" | grep -q '"ok"' && break
  sleep 3
done
echo "  agent health: $OUT"
echo "$OUT" | grep -q '"ok"' || rollback
echo "  wrong key -> HTTP $(curl -s -o /dev/null -w '%{http_code}' -m 10 -H 'Authorization: Bearer wrong' http://127.0.0.1:5005/api/v1/agent/health)  (expect 401)"
echo "  no key    -> HTTP $(curl -s -o /dev/null -w '%{http_code}' -m 10 http://127.0.0.1:5005/api/v1/agent/health)  (expect 401)"
echo "  webhook GET handshake with a wrong token -> HTTP $(curl -s -o /dev/null -w '%{http_code}' -m 10 'http://127.0.0.1:5005/api/v1/inbound/whatsapp?hub.mode=subscribe&hub.verify_token=wrong&hub.challenge=123')  (expect 403)"
echo "  site front page   -> HTTP $(curl -s -o /dev/null -w '%{http_code}' -m 15 https://sales.ivinfotech.com/)"
echo "DONE: deployed. Rollback if ever needed: cd $B && tar -xzf $K/code_before.tgz && cp -p $K/env.backup .env && (restart the 5 bos-* services; remove the 4 new files)"
