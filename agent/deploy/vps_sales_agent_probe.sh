# Server par chalta hai (vps_run.sh se): sales agent ki asli halat dikhata hai (READ-ONLY; kuch nahi badalta, kuch nahi bhejta).
#   bash agent/deploy/vps_run.sh agent/deploy/vps_sales_agent_probe.sh
B=/home/sales.ivinfotech.com/aisales/backend
cd $B || exit 1
./venv/bin/python - <<'PY'
import sqlite3
db = None
for line in open(".env", encoding="utf-8", errors="replace"):
    if line.startswith("DB_PATH="):
        db = line.split("=", 1)[1].strip().strip('"').strip("'")
c = sqlite3.connect(db or "sales_system.db")
print("flags:")
for r in c.execute("select key, value, updated_at, updated_by from agent_flags where key in ('sales_agent_mode','demo_responder_mode','paused') order by key"):
    print("  ", r)
print("last owner messages (text clipped, newest first):")
for r in c.execute("select received_at, substr(text,1,60) from owner_inbox order by received_at desc limit 6"):
    print("  ", r)
print("sales_agent_messages (last 10):")
for r in c.execute("select id, ts, phone, direction, status, substr(coalesce(text,''),1,50) from sales_agent_messages order by id desc limit 10"):
    print("  ", r)
print("sales_agent_state:")
for r in c.execute("select phone, stage, replies_total, owner_test, processing_since from sales_agent_state order by updated_at desc limit 10"):
    print("  ", r)
print("sales_agent_log (last 10):")
for r in c.execute("select ts, phone, model, tools, tokens, outcome, substr(coalesce(error,''),1,60) from sales_agent_log order by id desc limit 10"):
    print("  ", r)
PY
echo "--- env keys the agent reads (names only, never values):"
for k in SALES_AGENT_TEST_NUMBERS DEMO_TEST_NUMBERS OWNER_WHATSAPP_NUMBERS OPENAI_API_KEY; do
  if grep -q "^$k=" .env; then v=$(grep "^$k=" .env | tail -1 | cut -d= -f2- | tr -d '\r\n"'"'"); echo "  $k set (length ${#v})"; else echo "  $k NOT set"; fi
done
echo "--- bos-api / bos-poller:"; systemctl is-active bos-api bos-poller
echo "--- sales agent alerts to the owner (agent_activity kind=sales_agent_alert, newest first; phone refs are hashes):"
DB=/home/sales.ivinfotech.com/aisales/backend/sales_system.db
sqlite3 "file:$DB?mode=ro" "select ts, direction, substr(summary,1,110), substr(coalesce(payload_json,''),1,160) from agent_activity where kind='sales_agent_alert' order by id desc limit 12;" 2>&1
echo "--- wa_* receipts of the last 3 hours (any recipient, masked lead_ref):"
sqlite3 "file:$DB?mode=ro" "select ts, kind, substr(lead_ref,1,6), substr(summary,1,90) from agent_activity where kind in ('wa_delivered','wa_read','wa_failed') and ts >= strftime('%Y-%m-%dT%H:%M:%SZ','now','-3 hours') order by id desc limit 15;" 2>&1
echo "--- journal: sales agent / errors since 17:20 IST (11:50Z) in bos-api and bos-poller (messages clipped, no message bodies are logged):"
journalctl -u bos-api -u bos-poller --since "2026-10-19 11:50:00" --no-pager 2>/dev/null | grep -i -E "sales agent|sales-agent|Traceback|ERROR|CRITICAL" | cut -c1-220 | tail -25
echo "(end of journal lines)"
