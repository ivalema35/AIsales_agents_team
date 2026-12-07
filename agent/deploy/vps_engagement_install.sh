# Server par chalta hai (vps_run.sh se):  bash agent/deploy/vps_run.sh agent/deploy/vps_engagement_install.sh agent/engagement/engagement_sync.py
# engagement_sync.py ko /opt/agent-console/ me rakhta hai, ek dry-run dikhata hai, ek asli run karta hai, phir cron (har 5 minute) lagata hai.
# Sirf padhta hai (web log + CRM DB read-only) aur console me `engagement` entries likhta hai. Kuch bhejta nahi.
# Cron hataane ke liye: rm /etc/cron.d/iv-engagement
set -u
SRC=/root/engagement_sync.py
DST=/opt/agent-console/engagement_sync.py
[ -f "$SRC" ] || { echo "upload missing: $SRC"; exit 1; }
[ -d /opt/agent-console ] || { echo "/opt/agent-console not found"; exit 1; }
python3 --version
python3 -m py_compile "$SRC" || { echo "compile failed (server python3 is old?)"; exit 1; }
install -m 755 -o root -g root "$SRC" "$DST" && echo "installed $DST"
echo "== dry run (prints the summaries; no phone numbers inside)"
python3 "$DST" --dry 2>&1 | head -80
echo "== real run"
python3 "$DST" 2>&1 | tail -8
echo "== cron"
systemctl is-active crond | sed 's/^/crond: /'
cat > /etc/cron.d/iv-engagement <<'CRON'
# Agent Console: "what happened since we messaged them" (engagement_sync.py, every 5 minutes; read-only + console write)
*/5 * * * * root /usr/bin/flock -n /tmp/iv_engagement.lock /usr/bin/python3 /opt/agent-console/engagement_sync.py >> /var/log/iv-engagement.log 2>&1
CRON
chmod 644 /etc/cron.d/iv-engagement
cat > /etc/logrotate.d/iv-engagement <<'LR'
/var/log/iv-engagement.log {
    weekly
    rotate 4
    compress
    missingok
    notifempty
}
LR
echo "cron installed: /etc/cron.d/iv-engagement"
