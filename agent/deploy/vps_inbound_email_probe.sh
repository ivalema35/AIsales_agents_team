# Server par chalta hai (vps_run.sh se):  bash agent/deploy/vps_run.sh agent/deploy/vps_inbound_email_probe.sh
# SIRF PADHTA HAI: purane CRM ka inbound EMAIL setup - kaun sa mailbox IMAP se poll hota hai, poller chal raha hai ya nahi, aakhri heartbeat, aur email replies ki ginti / aakhri tareekh.
# Password KABHI print nahi hota (sirf "set / not set"). Mailbox ka address (user) dikhta hai kyunki wo secret nahi hai. Message ke text ke 60 character, sender masked.
B=/home/sales.ivinfotech.com/aisales/backend
echo "== services"; for s in bos-poller bos-api bos-worker bos-scheduler; do printf "%-14s %s\n" $s "$(systemctl is-active $s 2>&1)"; done
echo "== bos-poller unit (ExecStart / env files)"; systemctl cat bos-poller 2>/dev/null | grep -E "^(ExecStart|EnvironmentFile|WorkingDirectory|User)=" | sed 's/^/   /'
echo "== INBOUND_EMAIL_* in the backend .env (password never printed)"
for f in $B/.env /home/sales.ivinfotech.com/aisales/.env; do
  [ -f "$f" ] || continue
  echo "   file: $f"
  grep -E "^INBOUND_EMAIL_(HOST|PORT|USER|POLL_INTERVAL_SECONDS)=" "$f" | sed 's/^/     /'
  if grep -qE "^INBOUND_EMAIL_PASSWORD=.+" "$f"; then echo "     INBOUND_EMAIL_PASSWORD: set"; else echo "     INBOUND_EMAIL_PASSWORD: NOT set"; fi
done
DB=$(ls $B/instance/*.db 2>/dev/null | head -1); [ -n "$DB" ] || DB=$(find $B -maxdepth 3 -name "*.db" 2>/dev/null | head -1)
echo "== db: $DB"
echo "== tables with 'inbound' or 'heartbeat' in the name"; sqlite3 "file:$DB?mode=ro" ".tables" 2>&1 | tr -s ' ' '\n' | grep -iE "inbound|heartbeat" | sed 's/^/   /'
echo "== heartbeat of jobs.inbound_poller"
sqlite3 "file:$DB?mode=ro" "select * from service_heartbeats where name like '%inbound%';" 2>&1 | head -5
sqlite3 "file:$DB?mode=ro" "select * from heartbeats where name like '%inbound%';" 2>&1 | head -5
echo "== email replies recorded (inbound_messages, channel email)"
sqlite3 "file:$DB?mode=ro" "select count(*), min(received_at), max(received_at) from inbound_messages where lower(channel) like '%mail%';" 2>&1 | head -3
sqlite3 "file:$DB?mode=ro" "select received_at, substr(sender,1,3)||'***'||substr(sender,instr(sender,'@')), coalesce(intent,''), substr(replace(text,char(10),' '),1,60) from inbound_messages where lower(channel) like '%mail%' order by id desc limit 8;" 2>&1 | head -10
echo "== poller log tail"; journalctl -u bos-poller -n 12 --no-pager 2>/dev/null | cut -c1-200
