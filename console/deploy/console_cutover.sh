#!/bin/bash
# Moves https://sales.ivinfotech.com from the OLD sales CRM screens to the new Agent Console, and stops the old automation. Run as root ON THE SERVER.
#   bash console_cutover.sh             do it (checks first, verifies after, rolls back by itself if anything is wrong)
#   bash console_cutover.sh --rollback  put the old site back (latest backup) and start the old services again
#
# What changes:   the web server sends "/" to the new console (127.0.0.1:5010). The old React screens stop being served.
# What stays on:  /api/ still goes to the OLD backend (bos-api) and bos-poller keeps reading replies: today the owner's WhatsApp channel
#                 (webhook + agent API) runs through them. They are switched off later, when the new inbox replaces them.
# What stops:     bos-scheduler, bos-worker, bos-scraper (the old automation / OpenAI loops). Nothing is deleted anywhere.
set -u
V=/usr/local/lsws/conf/vhosts/sales.ivinfotech.com/vhost.conf
BK=/root/backups
STOP_SERVICES="bos-scheduler bos-worker bos-scraper"
LSCTL=/usr/local/lsws/bin/lswsctrl
[ "$(id -u)" = "0" ] || { echo "run as root"; exit 1; }

reload_web() { $LSCTL restart >/dev/null 2>&1; sleep 4; }
site_ok() {   # the new login page answers over https and another client site still works
  curl -sk -m 15 https://sales.ivinfotech.com/login | grep -q "Agent Console" || return 1
  code=$(curl -sk -o /dev/null -m 15 -w '%{http_code}' https://ivinfotech.com/); case "$code" in 2*|3*) return 0 ;; *) return 1 ;; esac
}

if [ "${1:-}" = "--rollback" ]; then
  last=$(ls -dt $BK/console_cutover_* 2>/dev/null | head -1); [ -n "$last" ] || { echo "no cutover backup found"; exit 1; }
  cp -p "$last/vhost.conf" $V && reload_web
  for s in $STOP_SERVICES; do systemctl enable --now $s >/dev/null 2>&1; done
  echo "rolled back to $last. old site: HTTP $(curl -sk -o /dev/null -m 15 -w '%{http_code}' https://sales.ivinfotech.com/)"
  for s in bos-api bos-poller $STOP_SERVICES; do echo "  $s: $(systemctl is-active $s)"; done
  exit 0
fi

echo "== 1. checks before touching anything"
[ "$(systemctl is-active agent-console)" = "active" ] || { echo "agent-console is not running - run deploy_console.sh --start first"; exit 1; }
[ "$(curl -s -o /dev/null -m 8 -w '%{http_code}' http://127.0.0.1:5010/login)" = "200" ] || { echo "the console does not answer on 127.0.0.1:5010"; exit 1; }
test -f $V || { echo "$V not found"; exit 1; }
TS=$(date +%Y%m%d_%H%M%S); B=$BK/console_cutover_$TS; mkdir -p $B
cp -p $V $B/vhost.conf
systemctl list-units --type=service --state=active --no-legend 'bos-*' | awk '{print $1}' > $B/active_bos_services.txt
echo "backup: $B"

echo "== 2. web server config: '/' -> console (the /api/ route to the old backend is kept)"
python3 - "$V" <<'PY'
import re, sys
p = sys.argv[1]
t = open(p, encoding="utf-8").read()
if "extprocessor consoleapp" not in t:
    t += """
extprocessor consoleapp {
  type                    proxy
  address                 127.0.0.1:5010
  maxConns                50
  pcKeepAliveTimeout      60
  initTimeout             60
  retryTimeout            0
  respBuffer              0
}

context / {
  type                    proxy
  handler                 consoleapp
  addDefaultCharset       off
}
"""
# the old single-page-app fallbacks rewrite every unknown URL to /index.html BEFORE the proxy context is looked at: switch them off
t = re.sub(r"(rewrite\s*\{\s*)enable\s+1", r"\1enable  0", t)
open(p, "w", encoding="utf-8").write(t)
print("vhost updated")
PY
reload_web

echo "== 3. verify (the new login page over https + another client site)"
if ! site_ok; then
  echo "!! verification FAILED -> putting the old config back"
  cp -p $B/vhost.conf $V && reload_web
  echo "old site: HTTP $(curl -sk -o /dev/null -m 15 -w '%{http_code}' https://sales.ivinfotech.com/)"
  exit 1
fi
echo "ok: https://sales.ivinfotech.com/login shows the Agent Console"

echo "== 4. stopping the old automation (scheduler, worker, scraper) - not deleted"
for s in $STOP_SERVICES; do systemctl disable --now $s >/dev/null 2>&1; echo "  $s: $(systemctl is-active $s)"; done
for s in bos-api bos-poller; do echo "  $s: $(systemctl is-active $s) (kept for the WhatsApp / e-mail inbox)"; done
echo
echo "DONE. Undo everything with:  bash console_cutover.sh --rollback"
