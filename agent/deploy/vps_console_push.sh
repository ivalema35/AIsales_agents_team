# Server par chalta hai (vps_run.sh se). Console restart kiye bina /root/*.entries.json ki entries console me daalta hai
# (console.py same upload se /root/console.py me aati hai; key server ke /opt/agent-console/.env se padhi jaati hai, print nahi hoti).
set -e
shopt -s nullglob
files=(/root/*.entries.json)
[ ${#files[@]} -gt 0 ] || { echo "no /root/*.entries.json uploaded"; exit 1; }
[ -f /root/console.py ] || { echo "console.py not uploaded"; exit 1; }
curl -s -m 5 http://127.0.0.1:5010/v1/health | grep -q '"ok":true' || { echo "console is not healthy"; exit 1; }
# console.py push REPLACES the data of an existing key (a lead's status / next_step / last_touch that engagement_sync keeps live would go back to the old file's values),
# so every file is pushed ONCE and then archived: a later run can never re-push an old upload (review 2026-10-17)
ARCH=/root/pushed/$(date +%Y%m%d_%H%M%S); mkdir -p "$ARCH"
for f in "${files[@]}"; do echo "-- $f"; python3 /root/console.py push "$f" && mv "$f" "$ARCH/"; done
echo "pushed files archived in $ARCH"
echo "== campaigns now"; python3 /root/console.py list campaign
echo "== activity now"; python3 /root/console.py list activity | tail -1
