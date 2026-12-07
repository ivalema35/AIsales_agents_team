# Server par chalta hai (vps_run.sh se):  bash agent/deploy/vps_run.sh agent/deploy/vps_engagement_dry.sh
# Sirf padhta hai: engagement_sync.py ka --dry run (kuch likhta nahi, kuch bhejta nahi) + pichle 12 wa_* status events (phone number masked).
# Isse dikhta hai ki har lead ko kya hua: sent / delivered / read / failed (Meta code), taps, page opens, video, demo.
python3 /opt/agent-console/engagement_sync.py --dry 2>&1 | head -400
echo "== last wa_* status events in the CRM ledger (masked)"
DB=$(ls /home/sales.ivinfotech.com/aisales/backend/instance/*.db 2>/dev/null | head -1)
[ -n "$DB" ] || DB=$(find /home/sales.ivinfotech.com/aisales/backend -maxdepth 3 -name "*.db" 2>/dev/null | head -1)
sqlite3 "file:$DB?mode=ro" "select ts, kind, channel, substr(lead_ref,1,6) || '***' || substr(lead_ref,-3), substr(summary,1,110) from agent_activity where kind like 'wa_%' or kind like 'template%' order by id desc limit 14;" 2>&1
