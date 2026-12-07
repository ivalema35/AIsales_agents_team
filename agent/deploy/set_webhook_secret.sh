#!/bin/bash
# Turns ON the webhook shared-secret check on the CRM (step 2 of 2). Run as root ON THE SERVER.
# ORDER MATTERS: only run this AFTER the BSP (fortius) dashboard webhook URL has been changed to ...?k=<secret>,
# otherwise every real lead reply / delivery receipt would get HTTP 403.
# The secret file is uploaded to $W/webhook_secret first (chmod 600) and is deleted at the end.
set -u
B=/home/sales.ivinfotech.com/aisales/backend
W=/root/deploy_agent_20261015
K=/root/backups/sales_crm_20261015
S="$W/webhook_secret"
test -f "$S" || { echo "secret file $S not found - upload it first"; exit 1; }
cd "$B" || exit 1
cp -p .env "$K/env.before_webhook_secret" 2>/dev/null
SECRET=$(tr -d '\r\n' < "$S")
[ ${#SECRET} -ge 20 ] || { echo "secret too short"; exit 1; }
if grep -q '^WHATSAPP_WEBHOOK_SECRET=' .env; then
  echo "WHATSAPP_WEBHOOK_SECRET already present in .env - not adding a second one"
else
  printf '\nWHATSAPP_WEBHOOK_SECRET=%s\n' "$SECRET" >> .env
  echo "added WHATSAPP_WEBHOOK_SECRET to .env"
fi
systemctl restart bos-api; sleep 5
echo "bos-api: $(systemctl is-active bos-api)"
KEY=$(grep '^AGENT_API_KEY=' .env | tail -1 | cut -d= -f2- | tr -d '\r\n')
echo "agent health: $(curl -s -m 10 -H "Authorization: Bearer $KEY" http://127.0.0.1:5005/api/v1/agent/health)"
echo "POST without ?k  -> HTTP $(curl -s -o /dev/null -w '%{http_code}' -m 10 -X POST -H 'Content-Type: application/json' -d '{}' http://127.0.0.1:5005/api/v1/inbound/whatsapp)  (expect 403)"
echo "POST with wrong k -> HTTP $(curl -s -o /dev/null -w '%{http_code}' -m 10 -X POST -H 'Content-Type: application/json' -d '{}' 'http://127.0.0.1:5005/api/v1/inbound/whatsapp?k=wrong')  (expect 403)"
echo "POST with right k -> HTTP $(curl -s -o /dev/null -w '%{http_code}' -m 10 -X POST -H 'Content-Type: application/json' -d '{}' "http://127.0.0.1:5005/api/v1/inbound/whatsapp?k=$SECRET")  (expect 200)"
shred -u "$S" 2>/dev/null || rm -f "$S"
echo "secret file removed from $W"
echo "To undo: cp -p $K/env.before_webhook_secret $B/.env && systemctl restart bos-api  (then change the BSP URL back or leave ?k= in it - harmless)"
