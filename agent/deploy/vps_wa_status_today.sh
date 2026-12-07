# Server par chalta hai (vps_run.sh se): SIRF PADHTA HAI (sqlite mode=ro). 28 Nov ke WhatsApp template sends ka haal.
DB=/home/sales.ivinfotech.com/aisales/backend/sales_system.db
sqlite3 -separator '|' "file:$DB?mode=ro" "select substr(ts,12,5), kind, lead_ref, case when kind='wa_failed' then substr(payload_json,1,600) else '' end from agent_activity where kind in ('template_sent','wa_delivered','wa_read','wa_failed') and ts >= '2026-11-28' order by id;" 2>&1 | head -500
