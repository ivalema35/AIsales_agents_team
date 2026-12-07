# Server par (vps_run.sh se):  bash agent/deploy/vps_run.sh agent/deploy/vps_sales_kb_update.sh backend/services/sales_kb.json
# CRM ke WhatsApp SALES AGENT ki knowledge base (services/sales_kb.json) ko nayi file se badalta hai. sales_agent.load_kb() file ka mtime dekhkar apne aap dobara padhta hai,
# isliye bos-api restart ki zaroorat NAHI. Pehle check: valid JSON, wahi top-level keys jo live file me hain, load_kb() se load hoti hai. Backup /root/backups/sales_kb_<ts>.json.
# Atomic replace (temp + mv, owner/mode wahi). Health fail ho to purani file wapas.
set -u
B=/home/sales.ivinfotech.com/aisales/backend
F=$B/services/sales_kb.json
NEW=/root/sales_kb.json
[ -f "$NEW" ] || { echo "upload missing: $NEW"; exit 1; }
[ -f "$F" ] || { echo "live file missing: $F"; exit 1; }
python3 - "$NEW" "$F" <<'PY' || exit 1
import json, sys
new, live = (json.load(open(p, encoding="utf-8")) for p in sys.argv[1:3])
assert isinstance(new, dict) and set(new) == set(live), "top-level keys differ: %s" % sorted(set(new) ^ set(live))
print("valid JSON; top-level keys equal (%d); size new/live: %d / %d bytes" % (len(new), len(json.dumps(new)), len(json.dumps(live))))
PY
TS=$(date +%Y%m%d_%H%M%S); mkdir -p /root/backups
cp -p "$F" /root/backups/sales_kb_$TS.json && echo "backup: /root/backups/sales_kb_$TS.json"
OWN=$(stat -c %u:%g "$F")
cp "$NEW" "$F.tmp" && chown $OWN "$F.tmp" && chmod --reference="$F" "$F.tmp" && mv -f "$F.tmp" "$F" && echo "installed $F" || { echo "install FAILED: live file untouched"; rm -f "$F.tmp"; exit 1; }
cd $B && ./venv/bin/python -c "
from services import sales_agent as s
kb = s.load_kb()
txt = __import__('json').dumps(kb)
print('load_kb ok; keys:', len(kb), '| old info@ address left x%d (the privacy-policy fact only); new address x%d' % (txt.count('info@ivinfotech.com'), txt.count('ronakpatel@ivinfotech.com')))
ok = s.check_reply('Write to ronakpatel@ivinfotech.com', False)[0]
print('reply checker accepts the new address:', ok)
raise SystemExit(0 if ok else 1)" || { echo "kb check failed: restoring"; cp -p /root/backups/sales_kb_$TS.json "$F"; exit 1; }
KEY=$(grep '^AGENT_API_KEY=' .env | tail -1 | cut -d= -f2- | tr -d '\r\n')
OUT=$(curl -s -m 10 -H "Authorization: Bearer $KEY" http://127.0.0.1:5005/api/v1/agent/health); echo "agent health: $OUT"
echo "$OUT" | grep -q '"ok"' || { echo "health failed: restoring"; cp -p /root/backups/sales_kb_$TS.json "$F"; exit 1; }
echo "DONE (no restart needed). Rollback by hand: cp -p /root/backups/sales_kb_$TS.json $F"
