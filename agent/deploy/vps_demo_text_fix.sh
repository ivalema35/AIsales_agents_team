# Server par chalta hai (vps_run.sh se):  bash agent/deploy/vps_run.sh agent/deploy/vps_demo_text_fix.sh
# Owner OK 27 Oct 2026 ("2 karo"): demo responder ke 'about' reply se 'instant', 'every', 'free' hatata hai (hamare apne banned-word rule ke khilaf the).
# SIRF ek string badalti hai (live file me wo text bilkul ek baar milna chahiye, warna kuch nahi badalta), py_compile + import check, phir sirf bos-api restart,
# health check, aur koi bhi dikkat ho to apne aap purani file wapas. Backup /root/backups/demo_responder_<ts>.py.
set -u
B=/home/sales.ivinfotech.com/aisales/backend
F=$B/services/demo_responder.py
TS=$(date +%Y%m%d_%H%M%S)
[ -f "$F" ] || { echo "live file missing: $F"; exit 1; }
rm -f "$F.new"                      # pichli adhoori run ki bachi temp file
mkdir -p /root/backups
cp -p "$F" /root/backups/demo_responder_$TS.py && echo "backup: /root/backups/demo_responder_$TS.py"

python3 - "$F" <<'PY' || exit 1
import os, sys
path = sys.argv[1]
s = open(path, encoding="utf-8", newline="").read()
old = ('"about": ("IV Infotech (Mehsana) builds automatic WhatsApp replies for real-estate developers: an instant reply to every enquiry, a few "\n'
       '              "questions, a site-visit time and one simple list for your team. This chat is a free sample. Please tap one option below to "\n'
       '              "continue, or reply STOP to end."),')
new = ('"about": ("IV Infotech (Mehsana) builds automatic WhatsApp replies for real-estate developers: a first reply to each enquiry can go out in about a minute, with a few "\n'
       '              "quick questions, a site-visit time and one simple list for your team. This chat is a short sample. Please tap one option below to "\n'
       '              "continue, or reply STOP to end."),')
n = s.count(old)
assert n == 1, "about text found %d times (expected exactly 1): live file differs from the repo, nothing changed" % n
tmp = path + ".new"
open(tmp, "w", encoding="utf-8", newline="").write(s.replace(old, new))
compile(open(tmp, encoding="utf-8", newline="").read(), tmp, "exec")          # syntax check bina koi .pyc likhe
print("patched copy compiles")
PY
[ -f "$F.new" ] || { echo "no patched copy: aborting, live file untouched"; exit 1; }
OWN=$(stat -c %u:%g "$F")
chown $OWN "$F.new" && chmod --reference="$F" "$F.new" && mv -f "$F.new" "$F" && echo "installed $F" || { echo "install FAILED: restoring"; cp -p /root/backups/demo_responder_$TS.py "$F"; rm -f "$F.new"; exit 1; }

cd $B && ./venv/bin/python - <<'PY' || { echo "import/text check failed: restoring"; cp -p /root/backups/demo_responder_$TS.py "$F"; exit 1; }
from services import demo_responder as d
t = d.TEXTS["about"].lower()
bad = [w for w in ("instant", "every", "free", "guarantee") if w in t]
assert not bad, "banned words still in about text: %s" % bad
print("about text now:", d.TEXTS["about"])
PY

systemctl restart bos-api; sleep 6
ACT=$(systemctl is-active bos-api); echo "bos-api: $ACT"
KEY=$(grep '^AGENT_API_KEY=' .env | tail -1 | cut -d= -f2- | tr -d '\r\n')
OUT=$(curl -s -m 10 -H "Authorization: Bearer $KEY" http://127.0.0.1:5005/api/v1/agent/health); echo "agent health: $OUT"
if [ "$ACT" != "active" ] || ! echo "$OUT" | grep -q '"ok"'; then
  echo "!! health failed: restoring the old file and restarting"
  cp -p /root/backups/demo_responder_$TS.py "$F"; systemctl restart bos-api; sleep 5; echo "bos-api: $(systemctl is-active bos-api)"; exit 1
fi
echo "DONE. Rollback by hand: cp -p /root/backups/demo_responder_$TS.py $F; systemctl restart bos-api"
