# Server par chalta hai (vps_run.sh se):  bash agent/deploy/vps_run.sh agent/deploy/vps_health_probe.sh
# SIRF PADHTA HAI: server ka haal jab website/CRM "band" dikhe: kab se chal raha hai (reboot?), memory, OOM kill, web server aur apps ki service, load, disk.
echo "== uptime / last boot"; uptime; uptime -s; last -x reboot shutdown 2>/dev/null | head -4
echo "== memory / swap"; free -m
echo "== load / disk"; cat /proc/loadavg; df -h / | tail -1
echo "== OOM kills or kernel trouble (last 24h)"; journalctl -k --since "-24h" --no-pager 2>/dev/null | grep -iE "out of memory|oom-kill|killed process|blocked for more than|segfault" | tail -8; echo "(end)"
echo "== services"; for s in lshttpd ivinfotech agent-console bos-api bos-poller sshd crond; do printf "%-14s %s\n" $s "$(systemctl is-active $s 2>&1)"; done
echo "== when did the web server last start?"; systemctl show lshttpd -p ActiveEnterTimestamp 2>/dev/null; systemctl show agent-console -p ActiveEnterTimestamp 2>/dev/null; systemctl show ivinfotech -p ActiveEnterTimestamp 2>/dev/null
echo "== web server log: last errors"; tail -n 12 /usr/local/lsws/logs/error.log 2>/dev/null | cut -c1-200
echo "== firewall: is any of OUR addresses blocked? (csf deny list size; only counts)"; (csf -g 0.0.0.0 >/dev/null 2>&1 && echo "csf present") ; wc -l /etc/csf/csf.deny 2>/dev/null
echo "== recent ssh logins (count per hour, last 3h)"; journalctl -u sshd --since "-3h" --no-pager 2>/dev/null | grep -c "Accepted"
