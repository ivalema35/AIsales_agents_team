# Server par (vps_run.sh se): cron ka asar dekhta hai - sirf padhta hai (max ~3 minute log ke aane ka intezaar).
date -u +"now (UTC): %H:%M"
ls -l /etc/cron.d/iv-engagement-pageless | awk '{print $1, $NF}'
for i in $(seq 1 18); do [ -s /var/log/iv-engagement-pageless.log ] && break; sleep 10; done
tail -3 /var/log/iv-engagement-pageless.log 2>/dev/null || echo "(log still empty)"
