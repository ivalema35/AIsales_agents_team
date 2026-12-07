# Server par (vps_run.sh se), SIRF PADHTA HAI: "aided" naam wala subdomain / project kahan hai (web root, vhost, systemd, git). Kisi .env / key / password ki value print nahi hoti.
echo "== host"; hostname; date -u +%FT%TZ
echo "== /home (top level)"; ls -1 /home 2>/dev/null | head -50
echo "== folders named *aided* (depth 4, outside node_modules/venv)"
find / -maxdepth 4 -iname "*aided*" -not -path "*/node_modules/*" -not -path "*/venv/*" -not -path "/proc/*" -not -path "/sys/*" 2>/dev/null | head -30
echo "== web server vhosts mentioning aided"
grep -ril "aided" /usr/local/lsws/conf /etc/nginx /etc/apache2 /etc/httpd 2>/dev/null | head -20
echo "== systemd units mentioning aided"
grep -il "aided" /etc/systemd/system/*.service /usr/lib/systemd/system/*.service 2>/dev/null | head
systemctl list-units --type=service --no-pager 2>/dev/null | grep -i aided
echo "== letsencrypt / certs mentioning aided"
ls -1 /etc/letsencrypt/live 2>/dev/null | grep -i aided
echo "== listening ports (name only)"
ss -ltnp 2>/dev/null | awk 'NR>1{print $4, $6}' | head -30
