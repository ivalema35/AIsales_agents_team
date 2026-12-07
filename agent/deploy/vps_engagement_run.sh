# Server par chalta hai (vps_run.sh se):  bash agent/deploy/vps_run.sh agent/deploy/vps_engagement_run.sh
# engagement_sync.py ko EK BAAR abhi chalata hai (cron har 5 minute me chalata hai; ye turant refresh ke liye, jaise template bhejne ke ~1 minute baad Meta ka delivered/failed dekhne ke liye). Kuch bhejta nahi.
python3 /opt/agent-console/engagement_sync.py 2>&1 | tail -8
