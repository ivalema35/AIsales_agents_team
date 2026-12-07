# Server par chalta hai (vps_run.sh se): SIRF PADHTA HAI - inbound email poller ki heartbeat aur email rows (agent_inbound_feed / inbound_conversations). Password/secret kuch print nahi hota.
B=/home/sales.ivinfotech.com/aisales/backend
DB=$B/sales_system.db
echo "== system_heartbeats columns"; sqlite3 "file:$DB?mode=ro" "pragma table_info(system_heartbeats);" | cut -d'|' -f2 | tr '\n' ' '; echo
echo "== heartbeat rows (inbound)"; sqlite3 "file:$DB?mode=ro" "select * from system_heartbeats where lower(process_name) like "%inbound%";" 2>&1 | head -5
sqlite3 "file:$DB?mode=ro" "select process_name, status, detail, expected_interval_seconds, last_seen_at, started_at from system_heartbeats where process_name like '%inbound%';" 2>&1 | head -5
echo "== agent_inbound_feed: channel/kind counts"; sqlite3 "file:$DB?mode=ro" "select kind, count(*), min(received_at), max(received_at) from agent_inbound_feed group by kind;" 2>&1 | head
echo "== inbound_conversations: channel counts"; sqlite3 "file:$DB?mode=ro" "select channel, count(*) from inbound_conversations group by channel;" 2>&1 | head
echo "== last IMAP-related log lines (poller)"; journalctl -u bos-poller --since "2026-10-17 06:00" --no-pager 2>/dev/null | grep -viE "started|stopping|stopped|deactivated|consumed" | tail -8 | cut -c1-220
