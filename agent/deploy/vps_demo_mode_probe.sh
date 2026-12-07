# Server par chalta hai (vps_run.sh se): SIRF PADHTA HAI - demo responder ka mode (off/test/on), pause flag, aaj ke demo sessions ki ginti. Kuch badalta nahi.
DB=/home/sales.ivinfotech.com/aisales/backend/sales_system.db
echo "== agent_flags"; sqlite3 "file:$DB?mode=ro" "select * from agent_flags;" 2>&1 | head -10
echo "== demo sessions by status (all time)"; sqlite3 "file:$DB?mode=ro" "select status, count(*), min(created_at), max(created_at) from demo_sessions group by status;" 2>&1 | head
echo "== DEMO_TEST_NUMBERS count"; grep -c "" /dev/null; grep -E "^DEMO_TEST_NUMBERS=" /home/sales.ivinfotech.com/aisales/backend/.env | sed 's/=.*/=<set>/'
