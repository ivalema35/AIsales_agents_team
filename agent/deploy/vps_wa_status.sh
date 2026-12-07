# Server par chalta hai (vps_run.sh se): SIRF PADHTA HAI (sqlite read-only). Agent ke WhatsApp template sends ka haal: template_sent / wa_delivered / wa_read / wa_failed rows
# (Meta ke callbacks, wa_tracking.py ne rakhe). Phone masked (lead_ref + summary me pehle se masked), payload ka chhota hissa: error code (131049 / 131026 ...) yahin dikhta hai.
#   bash agent/deploy/vps_run.sh agent/deploy/vps_wa_status.sh
DB=/home/sales.ivinfotech.com/aisales/backend/sales_system.db
echo "== last 14 template / delivery rows (UTC times)"
sqlite3 -separator ' | ' "file:$DB?mode=ro" "select id, substr(ts,1,19), kind, substr(lead_ref,1,22), substr(summary,1,70), substr(payload_json,1,260) from agent_activity where kind in ('template_sent','wa_delivered','wa_read','wa_failed') order by id desc limit 14;" 2>&1 | head -40
