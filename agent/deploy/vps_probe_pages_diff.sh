# Server par (vps_run.sh se), SIRF PADHTA HAI: /root par kaun sa package pada hai, aur taaza campaign_pages backup ke "before" tar se live files ka fark (kya badla).
set -u
S=/var/www/ivinfotech
echo "== /root packages"; ls -la --time-style=long-iso /root/site_pages_pkg*.tgz 2>/dev/null
echo "== extracted manifest now"; cat /root/iv_deploy_campaign/sp/pages.json 2>/dev/null | head -30
BK=$(ls -dt /root/iv_backups/campaign_pages_* | head -1); echo "== latest backup: $BK"; ls -la $BK
rm -rf /tmp/pd_before && mkdir -p /tmp/pd_before && tar xzf $BK/campaign_files_before.tgz -C /tmp/pd_before
echo "== files that DIFFER between before-deploy and live (campaign templates + assets)"
diff -rq /tmp/pd_before/templates/campaign $S/templates/campaign | sed 's#/tmp/pd_before#BEFORE#; s#'$S'#LIVE#'
diff -rq /tmp/pd_before/assets/campaign $S/assets/campaign | sed 's#/tmp/pd_before#BEFORE#; s#'$S'#LIVE#'
echo "== live CAMPAIGN_PAGES"; grep -n -A20 "^CAMPAIGN_PAGES" $S/app.py | head -24
rm -rf /tmp/pd_before
