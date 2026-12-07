# Server par chalta hai (vps_run.sh se):  bash agent/deploy/vps_run.sh agent/deploy/vps_inbound_probe.sh
# Sirf padhta hai (CRM database read-only): kisne hamare business number par kya likha / kaunsa button dabaya, aur kaun si demo sessions chali.
# Phone numbers masked (pehle 4 + aakhri 3 digit). Message ka text 60 character tak. Kuch likhta ya bhejta nahi.
DB=$(ls /home/sales.ivinfotech.com/aisales/backend/instance/*.db 2>/dev/null | head -1)
[ -n "$DB" ] || DB=$(find /home/sales.ivinfotech.com/aisales/backend -maxdepth 3 -name "*.db" 2>/dev/null | head -1)
echo "== last 15 inbound messages (agent_inbound_feed)"
sqlite3 "file:$DB?mode=ro" "select received_at, substr(sender,1,4) || '***' || substr(sender,-3), kind, coalesce(intent,''), substr(replace(text, char(10), ' '),1,60) from agent_inbound_feed order by id desc limit 15;" 2>&1
echo "== demo sessions (newest 10)"
sqlite3 "file:$DB?mode=ro" "select created_at, substr(phone,1,4) || '***' || substr(phone,-3), project_name, step, status, source, updated_at from demo_sessions order by id desc limit 10;" 2>&1
echo "== open hand-offs"
sqlite3 "file:$DB?mode=ro" "select ts, lead_name, status, priority from agent_handoffs order by id desc limit 5;" 2>&1
