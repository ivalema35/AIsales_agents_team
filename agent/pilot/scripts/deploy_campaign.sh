#!/bin/bash
# Campaign page ko ivinfotech.com par deploy karta hai (package upload + server script). Rollback server script me hai.
D="C:/Users/ADMINI~1/AppData/Local/Temp/claude/C--Users-Administrator-Desktop-wire-soldering/dec5451d-390d-44dc-a02c-fbc50c6d4a7c/scratchpad"
O="-i $D/sshkey/claude_deploy -o StrictHostKeyChecking=accept-new -o BatchMode=yes -o ConnectTimeout=15"
H=root@<VPS_HOST>
cd "$D/lead_assets/dist/site" || exit 1
rm -rf shots
tar --force-local -czf "$D/campaign_pkg.tgz" templates assets || exit 1
SHA=$(sha256sum "$D/campaign_pkg.tgz" | cut -d' ' -f1)
echo "package sha256: $SHA ($(stat -c %s "$D/campaign_pkg.tgz") bytes)"
ssh $O $H "mkdir -p /root/iv_deploy_campaign && rm -f /root/iv_deploy_campaign/pkg.tgz" 2>/dev/null
scp $O "$D/campaign_pkg.tgz" $H:/root/iv_deploy_campaign/pkg.tgz >/dev/null 2>&1 || { echo "upload failed"; exit 1; }
ssh $O $H "bash -s -- $SHA" < "$D/deploy_campaign_server.sh" 2>&1 | grep -v -E "post-quantum|store now, decrypt|openssh.com/pq"
