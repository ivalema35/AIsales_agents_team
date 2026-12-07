# Server par chalta hai (vps_run.sh se):
#   bash agent/deploy/vps_run.sh agent/deploy/vps_console_code_only.sh agent/state/console_pkg.tgz console/deploy/deploy_console.sh
# Console ka NAYA CODE lagata hai, restart karta hai, health dekhta hai. Entries ko haath NAHI lagata (vps_console_update.sh /root/*.entries.json dobara push karta hai,
# jisse lead ka status / contacted purani file ke hisaab se wapas peeche ja sakta tha). Password, data aur live switch jaise the waise rehte hain.
set -e
cd /root
[ -f /root/console_pkg.tgz ] && [ -f /root/deploy_console.sh ] || { echo "upload missing: console_pkg.tgz / deploy_console.sh"; exit 1; }
echo "== 1. install new console code (keeps .env and data)"
bash /root/deploy_console.sh
echo "== 2. restart"
bash /root/deploy_console.sh --start
echo "== 3. health"
for i in 1 2 3 4 5 6 7 8; do
  out=$(curl -s -m 5 http://127.0.0.1:5010/v1/health || true)
  case "$out" in *'"ok":true'*|*'"ok": true'*) echo "healthy: $out"; break ;; esac
  [ "$i" = 8 ] && { echo "console did not become healthy"; exit 1; }
  sleep 2
done
echo "== 4. public checks"
for p in / /leads /campaigns; do curl -s -o /dev/null -w "%{http_code} $p (login page 302 is expected)\n" -m 10 "http://127.0.0.1:5010$p"; done
curl -s -o /dev/null -w "%{http_code} /v1/entries without key (401 expected)\n" -m 10 http://127.0.0.1:5010/v1/entries
echo "== 5. webhook route (unsigned test request: 503 = secret not saved yet, 401 = secret saved, anything else = broken)"
loc=$(curl -s -o /dev/null -w "%{http_code}" -m 10 -X POST -H "Content-Type: application/json" -d '{}' http://127.0.0.1:5010/hooks/resend)
pub=$(curl -s -o /dev/null -w "%{http_code}" -m 15 -X POST -H "Content-Type: application/json" -d '{}' https://sales.ivinfotech.com/hooks/resend)
echo "local $loc | public through LiteSpeed $pub"
case "$loc/$pub" in 401/401|503/503|401/503|503/401) echo "webhook route OK";; *) echo "!!! WEBHOOK ROUTE PROBLEM (expected 401 or 503 on both)";; esac
