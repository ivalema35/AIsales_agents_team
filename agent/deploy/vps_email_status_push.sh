# Server par chalta hai (vps_run.sh se):
#   bash agent/deploy/vps_run.sh agent/deploy/vps_email_status_push.sh agent/state/email_status.json agent/engagement/engagement_ignore.json
# PC se aayi email_status.json (Resend ka status) aur engagement_ignore.json ko /opt/agent-console/ me rakhta hai aur engagement sync ek baar chalata hai.
# Kuch bhejta nahi; sirf do chhoti files install karta hai aur console ke engagement entries refresh karta hai.
set -u
for f in email_status.json engagement_ignore.json; do
  if [ -f "/root/$f" ]; then
    python3 -c "import json,sys; json.load(open('/root/$f'))" || { echo "$f is not valid JSON, not installed"; exit 1; }
    install -m 644 -o root -g root "/root/$f" "/opt/agent-console/$f" && echo "installed /opt/agent-console/$f"
  fi
done
echo "== sync once"
python3 /opt/agent-console/engagement_sync.py 2>&1 | tail -10
