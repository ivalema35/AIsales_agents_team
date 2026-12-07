# Server par chalta hai (vps_run.sh se): SIRF PADHTA HAI - pichhle 30 ghante ke inbound WhatsApp/email messages (sender ke aakhri 4 digit), kind, intent, text ka shuru. Kuch badalta nahi.
DB=/home/sales.ivinfotech.com/aisales/backend/sales_system.db
sqlite3 "file:$DB?mode=ro" "select received_at, channel, '...'||substr(coalesce(sender,''), -4), kind, coalesce(intent,'-'), replace(substr(coalesce(text,''),1,260), char(10), ' / ') from agent_inbound_feed where received_at >= strftime('%Y-%m-%dT%H:%M:%SZ','now','-30 hours') order by id desc limit 40;" 2>&1
echo "== demo sessions in the last 30 h"
sqlite3 "file:$DB?mode=ro" "select created_at, '...'||substr(phone,-4), project_name, status, step, source from demo_sessions where created_at >= strftime('%Y-%m-%dT%H:%M:%SZ','now','-30 hours') order by id desc limit 20;" 2>&1
