# Server par chalta hai (vps_run.sh se). Console ka naya code lagata hai (password, data aur live switch jaise the waise rehte hain),
# restart karta hai, health dekhta hai, phir /root/*.entries.json me jo entries (campaign ...) upload hui hain unhe console me daalta hai.
# Python 3.9 server par: console.py same upload se /root/console.py me aata hai.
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
echo "== 4. entries"
shopt -s nullglob
# push each uploaded entries file ONCE, then archive it (console.py push replaces the data of an existing key: re-pushing an old file would put lead statuses back)
ARCH=/root/pushed/$(date +%Y%m%d_%H%M%S); mkdir -p "$ARCH"
for f in /root/*.entries.json; do
  echo "-- $f"
  python3 /root/console.py push "$f" && mv "$f" "$ARCH/"
done
python3 /root/console.py list campaign
python3 /root/console.py list product | tail -1
