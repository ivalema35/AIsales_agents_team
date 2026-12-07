# Server par (vps_run.sh se), SIRF PADHTA HAI: live console ki static/template files ka size + md5 (PC wali file se milao) aur kuch markers. Kuch badalta nahi.
cd /opt/agent-console/app || exit 1
for f in static/lead_calendar.js static/app.css templates/overview.html; do
  printf "%s  bytes=%s  md5=%s\n" "$f" "$(wc -c < $f)" "$(md5sum $f | cut -c1-12)"
done
grep -c "hashchange" static/lead_calendar.js | sed 's/^/hashchange markers in js: /'
grep -c "kpi-pop" static/app.css | sed 's/^/kpi-pop in css: /'
