# Server par chalta hai (vps_run.sh se):
#   bash agent/deploy/vps_run.sh agent/deploy/vps_demo_projects_update.sh backend/services/demo_projects.json
# CRM ke WhatsApp demo responder ki project list (services/demo_projects.json) ko nayi list se badalta hai (naya lead jodne par). Responder ye file har message par dobara padhta hai
# (demo_responder._projects), isliye bos-api restart ki zaroorat NAHI hai. Pehle check: file valid JSON, har project me naam/types/budget/slug, button label <= 20 character,
# aur jo projects abhi live hain wo sab nayi list me bane rehte hain (koi hat nahi sakta). Backup /root/backups/demo_projects_<ts>.json. Atomic replace (temp file + mv).
set -u
B=/home/sales.ivinfotech.com/aisales/backend
F=$B/services/demo_projects.json
NEW=/root/demo_projects.json
[ -f "$NEW" ] || { echo "upload missing: $NEW"; exit 1; }
[ -f "$F" ] || { echo "live file missing: $F"; exit 1; }
python3 - "$NEW" "$F" <<'PY' || exit 1
import json, re, sys
new, live = (json.load(open(p, encoding="utf-8")) for p in sys.argv[1:3])
assert isinstance(new, dict) and new, "new list is empty"
for key, v in new.items():
    assert re.fullmatch(r"[a-z0-9]+", key), "bad key %r" % key
    assert v.get("name") and v.get("slug") and re.fullmatch(r"[a-z0-9-]+", v["slug"]), "name/slug missing for %s" % key
    assert len(v.get("types", [])) == 2 and len(v.get("budget", [])) == 3, "types need 2 and budget 3 for %s" % key
    for label in v["budget"] + v["types"] + ["Not sure yet"]:
        assert len(label) <= 20, "label too long: %r" % label
missing = [k for k in live if k not in new]
assert not missing, "these live projects would disappear: %s" % missing
print("valid: %d projects (live had %d); new: %s" % (len(new), len(live), ", ".join(k for k in new if k not in live) or "-"))
PY
TS=$(date +%Y%m%d_%H%M%S); mkdir -p /root/backups
cp -p "$F" /root/backups/demo_projects_$TS.json && echo "backup: /root/backups/demo_projects_$TS.json"
OWN=$(stat -c %u:%g "$F")          # numeric ids: the live file belongs to a uid that has no name on this server (stat %U printed UNKNOWN)
cp "$NEW" "$F.tmp" && chown $OWN "$F.tmp" && chmod --reference="$F" "$F.tmp" && mv -f "$F.tmp" "$F" && echo "installed $F" || { echo "install FAILED: live file untouched"; rm -f "$F.tmp"; exit 1; }
WANT=$(python3 -c "import json; print(len(json.load(open('$NEW'))))")
cd $B && ./venv/bin/python -c "
import sys
from services import demo_responder as d
p = d._projects()
print('responder reads', len(p), 'projects:', ', '.join(sorted(p)))
sys.exit(0 if len(p) == $WANT else 1)" || { echo "responder does not read the new list: restoring"; cp -p /root/backups/demo_projects_$TS.json "$F"; exit 1; }
KEY=$(grep '^AGENT_API_KEY=' .env | tail -1 | cut -d= -f2- | tr -d '\r\n')
OUT=$(curl -s -m 10 -H "Authorization: Bearer $KEY" http://127.0.0.1:5005/api/v1/agent/health); echo "agent health: $OUT"
echo "$OUT" | grep -q '"ok"' || { echo "health failed: restoring"; cp -p /root/backups/demo_projects_$TS.json "$F"; exit 1; }
echo "DONE (no restart needed). Rollback by hand: cp -p /root/backups/demo_projects_$TS.json $F"
