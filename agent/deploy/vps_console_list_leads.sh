# Server par chalta hai (vps_run.sh se). SIRF PADHTA HAI: console me jitni leads hain unke key + naam (daily lead agent ki exclude list ke liye).
# console.py same upload se /root/console.py me aati hai; key server ke /opt/agent-console/.env se padhi jaati hai, print nahi hoti.
set -e
[ -f /root/console.py ] || { echo "console.py not uploaded"; exit 1; }
curl -s -m 5 http://127.0.0.1:5010/v1/health | grep -q '"ok":true' || { echo "console is not healthy"; exit 1; }
python3 /root/console.py list lead
