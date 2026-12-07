# Server par chalta hai (vps_run.sh se): SIRF PADHTA HAI - agent_activity ke template_sent rows ka shape (payload ki keys, phone masked) taaki sales agent lead ka project phone se dhoondh sake.
DB=/home/sales.ivinfotech.com/aisales/backend/sales_system.db
sqlite3 "file:$DB?mode=ro" "select id, ts, lead_ref, channel, direction, kind, substr(summary,1,60), substr(payload_json,1,400) from agent_activity where kind='template_sent' order by id desc limit 3;" 2>&1 | sed -E 's/(91[0-9]{2})[0-9]{5}([0-9]{3})/\1*****\2/g'
echo "== distinct kinds"; sqlite3 "file:$DB?mode=ro" "select kind, count(*) from agent_activity group by kind;" 2>&1 | head -20
