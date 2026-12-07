# Server par chalta hai (vps_run.sh se). READ-ONLY: push se pehle dekhta hai ki /root me koi purani *.entries.json to nahi padi
# (vps_console_push.sh har file push karti hai, purani file purani values wapas daal sakti hai) aur console healthy hai ya nahi.
set -e
echo "== pending entries files in /root (should be none before an upload)"
ls -la /root/*.entries.json 2>/dev/null || echo "none"
echo "== console health"
curl -s -m 5 http://127.0.0.1:5010/v1/health || echo "health call failed"
echo
echo "== console.py present"
ls -la /root/console.py 2>/dev/null || echo "not present yet (will be uploaded)"
