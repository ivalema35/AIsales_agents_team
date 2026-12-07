#!/bin/bash
# ivinfotech.com par campaign page deploy: backup -> temp copy par test -> apply -> graceful HUP -> health checks -> fail par rollback.
# Sirf ye files badalti hain: app.py (ek route), templates/campaign/riverview_heights.html (naya), assets/campaign/rh-7k3q9x/* (naya). DB ko haath nahi.
set -uo pipefail
EXPECT_SHA="${1:?sha256 required}"
S=/var/www/ivinfotech
D=/root/iv_deploy_campaign
TS=$(date +%Y%m%d_%H%M%S)
BK=/root/iv_backups/campaign_$TS
MAINPID=$(systemctl show -p MainPID --value ivinfotech)
PY=$S/venv/bin/python

echo "== 1. package verify"
cd $D || exit 1
GOT=$(sha256sum pkg.tgz | cut -d' ' -f1)
[ "$GOT" = "$EXPECT_SHA" ] || { echo "checksum mismatch - stop"; exit 1; }
rm -rf $D/x && mkdir $D/x && tar xzf pkg.tgz -C $D/x
ls -la $D/x/templates/campaign $D/x/assets/campaign/rh-7k3q9x | head -20

echo; echo "== 2. (backup skip: user ne mana kiya; rollback = sirf apna route block hata dena)"
echo "service pid before: $MAINPID"

rollback() {
  echo "!!! ROLLBACK: route block hata raha hoon"
  $PY - <<'EOF'
p = '/var/www/ivinfotech/app.py'
s = open(p, encoding='utf-8').read()
r = open('/root/iv_deploy_campaign/route.txt', encoding='utf-8').read()
if r in s:
    open(p, 'w', encoding='utf-8').write(s.replace(r, '', 1))
    print('route block removed')
EOF
  rm -f $S/templates/campaign/riverview_heights.html
  kill -HUP $MAINPID; sleep 5
  for u in / /portfolio; do curl -s -o /dev/null -w "after rollback: %{http_code} $u\n" http://127.0.0.1:5000$u; done
  exit 1
}

echo; echo "== 3. app.py: route add (temp copy par pehle)"
grep -q "def campaign_page" $S/app.py && { echo "route already present - skipping patch"; PATCHED=0; } || PATCHED=1
grep -E "^from flask import" $S/app.py | grep -q "abort" || { echo "abort import missing - stop"; exit 1; }
grep -E "^from flask import" $S/app.py | grep -q "make_response" || { echo "make_response import missing - stop"; exit 1; }
grep -q "^def _related_portfolios(portfolio, limit=3):" $S/app.py || { echo "anchor missing - stop"; exit 1; }
cat > $D/route.txt <<'ROUTE'
# Lead-specific campaign pages (sales outreach): sirf whitelist ke slug chalte hain, noindex, site ka navbar/footer wahi
CAMPAIGN_PAGES = {'rh-7k3q9x': 'campaign/riverview_heights.html'}


@app.route('/campaign/<slug>')
def campaign_page(slug):
    tpl = CAMPAIGN_PAGES.get(slug)
    if not tpl:
        abort(404)
    resp = make_response(render_template(tpl, active_page=''))
    resp.headers['X-Robots-Tag'] = 'noindex, nofollow, noarchive'
    resp.headers['Cache-Control'] = 'no-cache'
    return resp


ROUTE
rm -rf /tmp/iv_campaign_check && mkdir -p /tmp/iv_campaign_check
cp $S/app.py /tmp/iv_campaign_check/app.py
if [ "$PATCHED" = "1" ]; then
$PY - <<'EOF'
p = '/tmp/iv_campaign_check/app.py'
s = open(p, encoding='utf-8').read()
anchor = "def _related_portfolios(portfolio, limit=3):"
route = open('/root/iv_deploy_campaign/route.txt', encoding='utf-8').read()
assert s.count(anchor) == 1
s = s.replace(anchor, route + anchor, 1)
open(p, 'w', encoding='utf-8').write(s)
print("patched temp copy")
EOF
fi
$PY -m py_compile /tmp/iv_campaign_check/app.py && echo "py_compile temp app.py OK" || { echo "compile failed - live untouched"; exit 1; }
rm -rf /tmp/iv_campaign_tpl && mkdir -p /tmp/iv_campaign_tpl && cp -r $S/templates/. /tmp/iv_campaign_tpl/ && mkdir -p /tmp/iv_campaign_tpl/campaign && cp $D/x/templates/campaign/riverview_heights.html /tmp/iv_campaign_tpl/campaign/
$PY - <<'EOF' || { echo "template compile FAILED - live untouched"; exit 1; }
import jinja2
env = jinja2.Environment(loader=jinja2.FileSystemLoader('/tmp/iv_campaign_tpl'), autoescape=True)
env.globals['url_for'] = lambda *a, **k: '/x'
env.get_template('campaign/riverview_heights.html')
print('jinja compile OK: campaign/riverview_heights.html')
EOF

echo; echo "== 4. apply to live"
mkdir -p $S/templates/campaign $S/assets/campaign
cp $D/x/templates/campaign/riverview_heights.html $S/templates/campaign/
rm -rf $S/assets/campaign/rh-7k3q9x && cp -r $D/x/assets/campaign/rh-7k3q9x $S/assets/campaign/
OWN=$(stat -c %U:%G $S/assets)
chown -R $OWN $S/templates/campaign $S/assets/campaign
chmod -R a+rX $S/templates/campaign $S/assets/campaign
if [ "$PATCHED" = "1" ]; then cp /tmp/iv_campaign_check/app.py $S/app.py; fi
$PY -m py_compile $S/app.py && echo "live app.py compiles"

echo; echo "== 5. graceful reload"
kill -HUP $MAINPID
sleep 7
ps -o pid,lstart,cmd --ppid $MAINPID | cut -c1-100 | head -6

echo; echo "== 6. health checks (gunicorn direct)"
FAIL=0
chk() { code=$(curl -s -o /tmp/iv_c_body.html -w "%{http_code}" "http://127.0.0.1:5000$1"); if [ "$code" != "$2" ] || { [ -n "${3:-}" ] && ! grep -q "$3" /tmp/iv_c_body.html; }; then echo "FAIL $code (want $2) $1"; FAIL=1; else echo "OK   $code $1"; fi; }
chk / 200; chk /portfolio 200 'pf-grid'; chk /contact 200
chk /campaign/rh-7k3q9x 200 'Riverview Heights'
chk /campaign/does-not-exist 404
curl -sI http://127.0.0.1:5000/campaign/rh-7k3q9x | grep -i -E "x-robots-tag|cache-control"
for a in explainer.mp4 poster.jpg og.png img/takshashila.jpg img/salon.jpg; do
  code=$(curl -s -o /dev/null -w "%{http_code} %{content_type} %{size_download}b" -r 0-1023 "http://127.0.0.1:5000/assets/campaign/rh-7k3q9x/$a"); echo "asset $a -> $code"
  case "$code" in 200*|206*) ;; *) FAIL=1;; esac
done
echo "--- recent errors in service log:"
journal=$(journalctl -u ivinfotech --since "-2min" --no-pager 2>/dev/null | grep -i -E "traceback|exception|NameError|ImportError|SyntaxError|TemplateNotFound|UndefinedError" | head -5); echo "${journal:-none}"
[ -n "$journal" ] && FAIL=1
if [ "$FAIL" != "0" ]; then rollback; fi

echo; echo "== 7. public check (LiteSpeed -> HTTPS)"
for u in https://www.ivinfotech.com/campaign/rh-7k3q9x https://ivinfotech.com/campaign/rh-7k3q9x https://www.ivinfotech.com/assets/campaign/rh-7k3q9x/explainer.mp4 https://www.ivinfotech.com/assets/campaign/rh-7k3q9x/og.png; do
  curl -s -o /dev/null -L -w "%{http_code} final=%{url_effective} type=%{content_type}\n" -r 0-2047 "$u"
done
rm -rf /tmp/iv_campaign_check /tmp/iv_campaign_tpl /tmp/iv_c_body.html
echo; echo "DEPLOY OK (no backup, as requested)"
