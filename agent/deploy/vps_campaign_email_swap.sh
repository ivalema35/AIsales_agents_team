# Server par (vps_run.sh se): 9 PURANE live lead pages me "info@ivinfotech.com" ki jagah Resend ka From address (ronakpatel@ivinfotech.com) lagata hai, taaki leads ke reply
# usi mailbox me aayein jise CRM poller padhta hai (owner 2026-10-22: "email reply hamare resend wale emails me hi aane chahiye, info wale me nahi"). Saath me site footer ki
# shared info@ line in pages par chhupa deta hai (template ke head wale <style> me ek CSS rule). Sirf is list ke 9 templates badalte hain; naye 4 pages, DB, app.py ko haath nahi.
# Pehle backup (tar), phir badlav, Jinja compile check, graceful HUP, health check; fail par apne aap rollback.
set -u
S=/var/www/ivinfotech
PY=$S/venv/bin/python
TS=$(date +%Y%m%d_%H%M%S)
BK=/root/iv_backups/campaign_email_swap_$TS
FILES="lead_pride.html lead_brij.html lead_nb.html lead_elenza.html lead_rivanta.html lead_greatspaces.html lead_swagat.html lead_parshwanath.html lead_spaceage.html"
MAINPID=$(systemctl show -p MainPID --value ivinfotech)
mkdir -p $BK && cd $S/templates/campaign || exit 1
for f in $FILES; do [ -f "$f" ] || { echo "missing $f - stop"; exit 1; }; done
tar czf $BK/templates_before.tgz $FILES && echo "backup: $BK/templates_before.tgz"
$PY - <<'PYEOF' || { echo "edit FAILED - restoring"; tar xzf $BK/templates_before.tgz -C $S/templates/campaign; exit 1; }
import os, re
OLD, NEW = "info@ivinfotech.com", "ronakpatel@ivinfotech.com"
STYLE_OLD = "<style>html{scroll-padding-bottom:96px}</style>"
STYLE_NEW = '<style>html{scroll-padding-bottom:96px}#cmp-tail .footer-connect-item:has(a[href^="mailto:"]){display:none}#cmp-tail a[href^="mailto:"]{display:none}</style>'
files = "lead_pride.html lead_brij.html lead_nb.html lead_elenza.html lead_rivanta.html lead_greatspaces.html lead_swagat.html lead_parshwanath.html lead_spaceage.html".split()
for f in files:
    s = open(f, encoding="utf-8").read()
    n_old = s.count(OLD)
    assert n_old >= 2, (f, "expected the address in the FAQ, footer note and button", n_old)
    assert s.count(STYLE_OLD) == 1, (f, "head style line not found once")
    st = os.stat(f)
    s2 = s.replace(OLD, NEW).replace(STYLE_OLD, STYLE_NEW)
    assert OLD not in s2 and s2.count(NEW) == n_old
    open(f, "w", encoding="utf-8", newline="").write(s2)
    os.chown(f, st.st_uid, st.st_gid); os.chmod(f, st.st_mode & 0o7777)
    print("swapped %-26s %d x address" % (f, n_old))
PYEOF
rollback() { echo "!!! ROLLBACK"; tar xzf $BK/templates_before.tgz -C $S/templates/campaign; kill -HUP $MAINPID; sleep 5; exit 1; }
$PY - <<'PYEOF' || rollback
import jinja2, glob, os
env = jinja2.Environment(loader=jinja2.FileSystemLoader('/var/www/ivinfotech/templates'), autoescape=True)
for f in "lead_pride lead_brij lead_nb lead_elenza lead_rivanta lead_greatspaces lead_swagat lead_parshwanath lead_spaceage".split():
    env.get_template('campaign/%s.html' % f)
print("jinja compile OK for 9 templates")
PYEOF
kill -HUP $MAINPID; sleep 7
FAIL=0
for slug in pride-aura-e6ph9g brij-sandalwood-5mbzd3 nb-legacy-tower-x4vyv9 elenza-gardens-vyqa09 rivanta-heritage-ttmbo7 great-spaces-aaroham-bdjo4z swagat-cilantra-w9e5oh parshwanath-emerald-i7m0wn space-age-consultants-qs0295; do
  code=$(curl -s -o /tmp/iv_es.html -w "%{http_code}" http://127.0.0.1:5000/campaign/$slug)
  new=$(grep -o "ronakpatel@ivinfotech.com" /tmp/iv_es.html | wc -l); old=$(grep -o "info@ivinfotech.com" /tmp/iv_es.html | wc -l)
  echo "$code $slug  new-address x$new  info@ left x$old (the shared site footer markup; hidden on the page by CSS)"
  [ "$code" = "200" ] && [ "$new" -ge 2 ] || FAIL=1
done
journal=$(journalctl -u ivinfotech --since "-2min" --no-pager 2>/dev/null | grep -i -E "traceback|exception|TemplateNotFound|UndefinedError" | head -3); echo "recent errors: ${journal:-none}"
[ -n "$journal" ] && FAIL=1
rm -f /tmp/iv_es.html
if [ "$FAIL" != "0" ]; then rollback; fi
echo "DONE. Rollback by hand: tar xzf $BK/templates_before.tgz -C $S/templates/campaign; kill -HUP \$(systemctl show -p MainPID --value ivinfotech)"
