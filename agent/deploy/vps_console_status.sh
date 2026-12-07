# Server par chalta hai (vps_run.sh se). SIRF PADHTA HAI: console ka haal. Secrets ki value kabhi print nahi hoti.
echo "== console service"; systemctl is-active agent-console 2>&1; systemctl is-enabled agent-console 2>&1
echo "== health (127.0.0.1:5010)"; curl -s -m 5 http://127.0.0.1:5010/v1/health; echo
echo "== sales vhost (docRoot / contexts)"; grep -nE 'docRoot|context /|extprocessor|address' /usr/local/lsws/conf/vhosts/sales.ivinfotech.com/vhost.conf | head -20
echo "== public site"; curl -s -m 10 -o /dev/null -w "https://sales.ivinfotech.com/login -> %{http_code}
" https://sales.ivinfotech.com/login; curl -s -m 10 -o /dev/null -w "https://sales.ivinfotech.com/campaigns (no login) -> %{http_code} (expect 302)
" https://sales.ivinfotech.com/campaigns; curl -s -m 10 -o /dev/null -w "https://sales.ivinfotech.com/v1/entries (no key) -> %{http_code} (expect 401)
" https://sales.ivinfotech.com/v1/entries
echo "== old CRM services"; for s in bos-api bos-poller bos-scheduler bos-worker bos-scraper salesagent-telegram; do printf "%s: " $s; systemctl is-active $s 2>&1; done
echo "== console install"; ls -la /opt/agent-console 2>&1 | head -15
echo "== console .env (names only, values hidden)"; sed -E 's/=.*/=<hidden>/' /opt/agent-console/.env 2>&1 | head
echo "== password length ok?"; pw=$(grep -E '^CONSOLE_PASSWORD=' /opt/agent-console/.env 2>/dev/null | head -1 | cut -d= -f2- | tr -d '\r\n'); [ ${#pw} -ge 10 ] && echo yes || echo NO
echo "== products / campaigns in the console db"
python3 - <<'PY'
import sqlite3, glob
for p in glob.glob("/opt/agent-console/data/*.db"):
    c = sqlite3.connect(p)
    print(p, {t: n for t, n in c.execute("select type, count(*) from entries where deleted_at is null group by type")})
PY
