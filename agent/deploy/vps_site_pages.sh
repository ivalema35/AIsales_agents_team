# Server par chalta hai (vps_run.sh se):  bash agent/deploy/vps_run.sh agent/deploy/vps_site_pages.sh agent/state/site_pages_pkg.tgz
# Lead landing pages ko ivinfotech.com/campaign/<slug> par live karta hai (pehle se live /campaign/rh-7k3q9x wali route + site ke navbar/footer ke saath).
# Sirf yeh badalta hai: app.py me CAMPAIGN_PAGES ki ek dict (naye slugs jodta hai, purane rehte hain), templates/campaign/lead_*.html (naye),
# assets/campaign/<slug>/* (naye). DB ko haath nahi. Pehle temp copy par compile test, phir apply, graceful HUP, health check; fail par apne aap rollback.
set -uo pipefail
PKG=/root/site_pages_pkg.tgz
S=/var/www/ivinfotech
D=/root/iv_deploy_campaign
TS=$(date +%Y%m%d_%H%M%S)
BK=/root/iv_backups/campaign_pages_$TS
PY=$S/venv/bin/python
MAINPID=$(systemctl show -p MainPID --value ivinfotech)

echo "== 1. package"
[ -f "$PKG" ] || { echo "upload missing: $PKG"; exit 1; }
echo "sha256: $(sha256sum $PKG | cut -d' ' -f1)  ($(stat -c %s $PKG) bytes)"
rm -rf $D/sp && mkdir -p $D/sp && tar xzf $PKG -C $D/sp || { echo "untar failed"; exit 1; }
[ -f $D/sp/pages.json ] || { echo "pages.json missing in package"; exit 1; }

echo; echo "== 2. package check (slug/template names, files present)"
$PY - <<'EOF' || { echo "package check FAILED - live untouched"; exit 1; }
import json, os, re
b = '/root/iv_deploy_campaign/sp'
pages = json.load(open(b + '/pages.json'))['pages']
assert pages, 'no pages'
for slug, tpl in pages.items():
    assert re.match(r'^[a-z0-9][a-z0-9-]{5,60}$', slug), slug
    assert re.match(r'^campaign/lead_[a-z0-9_]{2,30}\.html$', tpl), tpl
    assert os.path.isfile(b + '/templates/' + tpl), tpl
    for f in ('page.css', 'page.js', 'video.mp4', 'poster.jpg', 'e.gif', 'logo.png', 'email_banner.jpg', 'fonts/inter.woff2', 'fonts/space-grotesk.woff2'):
        assert os.path.isfile('%s/assets/campaign/%s/%s' % (b, slug, f)), (slug, f)
    t = open(b + '/templates/' + tpl, encoding='utf-8').read()
    if '{#- standalone-v2' in t:       # v2 lead pages: own header/footer, no site components by design (no boss number in the site footer)
        assert 'components/' not in t and 'url_for' not in t, 'standalone v2 page must not include site components: ' + tpl
    else:
        assert "include 'components/navbar.html'" in t and "include 'components/footer.html'" in t, 'site base not included: ' + tpl
    assert 'noindex' in t, 'noindex missing: ' + tpl
print('package OK: %d pages' % len(pages))
EOF

echo; echo "== 3. live app.py: route + CAMPAIGN_PAGES present?"
grep -q "def campaign_page" $S/app.py || { echo "campaign_page route missing on live app.py - stop (pilot route not found)"; exit 1; }
grep -q "^CAMPAIGN_PAGES = {" $S/app.py || { echo "CAMPAIGN_PAGES dict missing - stop"; exit 1; }
mkdir -p $BK && cp -p $S/app.py $BK/app.py && echo "backup: $BK/app.py"
# review 2026-10-16: a redeploy overwrites the live lead pages, so keep the OLD templates + assets too (the auto-rollback restores them)
tar czf $BK/campaign_files_before.tgz -C $S templates/campaign assets/campaign 2>/dev/null && echo "backup: $BK/campaign_files_before.tgz" || echo "note: no campaign files to back up yet"
cat > $D/patch_dict.py <<'EOF'
# usage: patch_dict.py <app.py to patch>   (merges /root/iv_deploy_campaign/sp/pages.json into CAMPAIGN_PAGES; old entries stay)
import ast, json, re, sys
p = sys.argv[1]
s = open(p, encoding='utf-8').read()
m = re.search(r"^CAMPAIGN_PAGES = (\{.*?\})\n", s, re.S | re.M)
assert m and len(re.findall(r"^CAMPAIGN_PAGES = ", s, re.M)) == 1, 'CAMPAIGN_PAGES not found exactly once'
cur = ast.literal_eval(m.group(1))
new = json.load(open('/root/iv_deploy_campaign/sp/pages.json'))['pages']
merged = dict(cur)
merged.update(new)
if merged == cur:
    print('CAMPAIGN_PAGES already up to date')
    sys.exit(0)
body = 'CAMPAIGN_PAGES = {\n' + ''.join("    '%s': '%s',\n" % (k, v) for k, v in merged.items()) + '}\n'
open(p, 'w', encoding='utf-8').write(s[:m.start()] + body + s[m.end():])
print('CAMPAIGN_PAGES now has %d entries (%d before)' % (len(merged), len(cur)))
EOF
rm -rf /tmp/iv_sp_check && mkdir -p /tmp/iv_sp_check && cp $S/app.py /tmp/iv_sp_check/app.py
$PY $D/patch_dict.py /tmp/iv_sp_check/app.py || { echo "dict patch failed on temp copy - live untouched"; exit 1; }
$PY -m py_compile /tmp/iv_sp_check/app.py && echo "py_compile temp app.py OK" || { echo "compile failed - live untouched"; exit 1; }
rm -rf /tmp/iv_sp_tpl && mkdir -p /tmp/iv_sp_tpl && cp -r $S/templates/. /tmp/iv_sp_tpl/ && mkdir -p /tmp/iv_sp_tpl/campaign && cp $D/sp/templates/campaign/*.html /tmp/iv_sp_tpl/campaign/
$PY - <<'EOF' || { echo "template compile FAILED - live untouched"; exit 1; }
import glob, os
import jinja2
env = jinja2.Environment(loader=jinja2.FileSystemLoader('/tmp/iv_sp_tpl'), autoescape=True)
env.globals['url_for'] = lambda *a, **k: '/x'
for f in sorted(glob.glob('/root/iv_deploy_campaign/sp/templates/campaign/*.html')):
    env.get_template('campaign/' + os.path.basename(f))
    print('jinja compile OK:', os.path.basename(f))
EOF

echo; echo "== 4. apply to live"
ADDED_T=""; ADDED_A=""
mkdir -p $S/templates/campaign $S/assets/campaign
for f in $D/sp/templates/campaign/*.html; do
  n=$(basename $f); [ -f $S/templates/campaign/$n ] || ADDED_T="$ADDED_T $n"
  cp $f $S/templates/campaign/$n
done
for d in $D/sp/assets/campaign/*/; do
  n=$(basename $d); [ -d $S/assets/campaign/$n ] || ADDED_A="$ADDED_A $n"
  rm -rf $S/assets/campaign/$n && cp -r $d $S/assets/campaign/$n
done
OWN=$(stat -c %U:%G $S/assets)
chown -R $OWN $S/templates/campaign $S/assets/campaign
chmod -R a+rX $S/templates/campaign $S/assets/campaign
$PY $D/patch_dict.py $S/app.py && $PY -m py_compile $S/app.py && echo "live app.py compiles"

rollback() {
  echo "!!! ROLLBACK: app.py wapas, naye files hata raha hoon"
  cp -p $BK/app.py $S/app.py
  [ -f $BK/campaign_files_before.tgz ] && tar xzf $BK/campaign_files_before.tgz -C $S && echo "old campaign templates + assets restored"
  for n in $ADDED_T; do rm -f $S/templates/campaign/$n; done
  for n in $ADDED_A; do rm -rf $S/assets/campaign/$n; done
  kill -HUP $MAINPID; sleep 5
  for u in / /portfolio /campaign/rh-7k3q9x; do curl -s -o /dev/null -w "after rollback: %{http_code} $u\n" http://127.0.0.1:5000$u; done
  exit 1
}

echo; echo "== 5. graceful reload"
kill -HUP $MAINPID
sleep 7
ps -o pid,lstart,cmd --ppid $MAINPID | cut -c1-100 | head -6

echo; echo "== 6. health checks (gunicorn direct)"
FAIL=0
chk() { code=$(curl -s -o /tmp/iv_sp_body.html -w "%{http_code}" "http://127.0.0.1:5000$1"); if [ "$code" != "$2" ] || { [ -n "${3:-}" ] && ! grep -q "$3" /tmp/iv_sp_body.html; }; then echo "FAIL $code (want $2) $1"; FAIL=1; else echo "OK   $code $1"; fi; }
chk / 200; chk /portfolio 200 'pf-grid'; chk /contact 200
chk /campaign/rh-7k3q9x 200 'Riverview Heights'
chk /campaign/does-not-exist 404
for slug in $($PY -c "import json; print(' '.join(json.load(open('/root/iv_deploy_campaign/sp/pages.json'))['pages']))"); do
  chk /campaign/$slug 200 'id="cmp"'
  grep -q 'cp-hero' /tmp/iv_sp_body.html && grep -q 'wa.me/' /tmp/iv_sp_body.html && grep -q 'components\|navbar\|Infotech' /tmp/iv_sp_body.html || { echo "FAIL page content incomplete: $slug"; FAIL=1; }
  curl -sI http://127.0.0.1:5000/campaign/$slug | grep -i -E "x-robots-tag|cache-control"
  for a in page.css page.js video.mp4 poster.jpg e.gif logo.png email_banner.jpg fonts/inter.woff2 fonts/space-grotesk.woff2; do
    code=$(curl -s -o /dev/null -w "%{http_code} %{content_type} %{size_download}b" -r 0-1023 "http://127.0.0.1:5000/assets/campaign/$slug/$a"); echo "  asset $a -> $code"
    case "$code" in 200*|206*) ;; *) FAIL=1;; esac
  done
done
echo "--- recent errors in service log:"
journal=$(journalctl -u ivinfotech --since "-2min" --no-pager 2>/dev/null | grep -i -E "traceback|exception|NameError|ImportError|SyntaxError|TemplateNotFound|UndefinedError" | head -5); echo "${journal:-none}"
[ -n "$journal" ] && FAIL=1
if [ "$FAIL" != "0" ]; then rollback; fi

echo; echo "== 7. public check (LiteSpeed -> HTTPS)"
for slug in $($PY -c "import json; print(' '.join(json.load(open('/root/iv_deploy_campaign/sp/pages.json'))['pages']))"); do
  for u in https://www.ivinfotech.com/campaign/$slug https://www.ivinfotech.com/assets/campaign/$slug/page.css https://www.ivinfotech.com/assets/campaign/$slug/video.mp4 https://www.ivinfotech.com/assets/campaign/$slug/email_banner.jpg https://www.ivinfotech.com/assets/campaign/$slug/logo.png; do
    curl -s -o /dev/null -L -w "%{http_code} type=%{content_type} $u\n" -r 0-2047 "$u"
  done
  # the email images are fetched by mail clients through LiteSpeed: they must come back 200/206 as image/*, otherwise say so loudly (email would show broken images)
  for f in email_banner.jpg logo.png; do
    pub=$(curl -s -o /dev/null -L -w "%{http_code} %{content_type}" "https://www.ivinfotech.com/assets/campaign/$slug/$f")
    case "$pub" in "200 image/"*) ;; *) echo "!!! PUBLIC EMAIL IMAGE PROBLEM: $slug/$f -> $pub (do NOT send designed emails yet)";; esac
  done
done
rm -rf /tmp/iv_sp_check /tmp/iv_sp_tpl /tmp/iv_sp_body.html
echo; echo "DEPLOY OK. Backup of app.py: $BK/app.py. Rollback by hand: cp $BK/app.py $S/app.py; kill -HUP \$(systemctl show -p MainPID --value ivinfotech)"
