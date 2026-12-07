# Server par chalta hai (vps_run.sh se). READ-ONLY: kis access log me hamare /campaign/<slug> pages ke hits aate hain (aaj ke test visits se pehchana).
# Visitor ke IP print nahi hote (shape dikhane ke liye ek line me IP maskit). Kuch badalta nahi.
set -u
echo "== logs that contain today's page test visits (/campaign/pride-aura-e6ph9g)"
for f in /home/*/logs/*access_log /usr/local/lsws/logs/access.log /usr/local/lsws/logs/*.log; do
  [ -f "$f" ] || continue
  n=$(grep -c 'campaign/pride-aura-e6ph9g' "$f" 2>/dev/null)
  [ "${n:-0}" -gt 0 ] && echo "$n  $f"
done 2>/dev/null | sort -rn | head -10
echo
echo "== ivinfotech.com vhost logs present"
ls -la /home/ivinfotech.com/logs/ /home/www.ivinfotech.com/logs/ 2>/dev/null | head -20
F=$(for f in /home/*/logs/*access_log /usr/local/lsws/logs/access.log; do [ -f "$f" ] && grep -l 'campaign/pride-aura-e6ph9g' "$f" 2>/dev/null; done | head -1)
echo
echo "== chosen log: ${F:-none}"
if [ -n "$F" ]; then
  echo "-- page hits (IP masked)"
  grep 'GET /campaign/pride-aura-e6ph9g ' "$F" | tail -3 | sed -E 's/^[0-9a-fA-F:.]+/<IP>/' | cut -c1-300
  echo "-- video requests (IP masked)"
  grep 'pride-aura-e6ph9g/video.mp4' "$F" | tail -3 | sed -E 's/^[0-9a-fA-F:.]+/<IP>/' | cut -c1-300
  echo "-- log line count and first/last timestamp"
  wc -l < "$F"; head -1 "$F" | sed -E 's/^[0-9a-fA-F:.]+/<IP>/' | cut -c1-80; tail -1 "$F" | sed -E 's/^[0-9a-fA-F:.]+/<IP>/' | cut -c1-80
fi
