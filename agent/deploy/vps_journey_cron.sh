# Server par chalta hai (vps_run.sh se):  bash agent/deploy/vps_run.sh agent/deploy/vps_journey_cron.sh
# Owner ke seedha "haan, lagao" (4 Nov 2026) par: pageless_engagement.py har 5 minute (Journey card ka data, bina-page wali leads). Sirf padhta hai + engagement entries likhta hai.
# Hataane ke liye: rm /etc/cron.d/iv-engagement-pageless
set -e
[ -f /opt/agent-console/pageless_engagement.py ] || { echo "script missing on the server"; exit 1; }
cat > /etc/cron.d/iv-engagement-pageless <<'CRON'
# Agent Console: journey data for leads without a landing page (pageless_engagement.py, every 5 minutes; reads the CRM, writes engagement entries only)
*/5 * * * * root /usr/bin/flock -n /tmp/iv_engagement_pageless.lock /usr/bin/python3 /opt/agent-console/pageless_engagement.py >> /var/log/iv-engagement-pageless.log 2>&1
CRON
chmod 644 /etc/cron.d/iv-engagement-pageless
cat > /etc/logrotate.d/iv-engagement-pageless <<'LR'
/var/log/iv-engagement-pageless.log {
    weekly
    rotate 4
    compress
    missingok
    notifempty
}
LR
systemctl is-active crond | sed 's/^/crond: /'
echo "installed:"; cat /etc/cron.d/iv-engagement-pageless | tail -1
