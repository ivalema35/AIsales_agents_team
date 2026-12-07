# Server par chalta hai (vps_run.sh se): console me ek campaign entry ko KEY se SOFT-DELETE karta hai (deleted_at lagta hai, data DB me rehta hai, audit me likha jaata hai;
# business data hard-delete nahi hota). Owner ke kehne par 29 Oct 2026: clinics campaign hatao. Console restart nahi hota. Key / .env print nahi hote.
#   bash agent/deploy/vps_run.sh agent/deploy/vps_console_remove_campaign.sh agent/tools/console.py
set -e
[ -f /root/console.py ] || { echo "console.py not uploaded"; exit 1; }
curl -s -m 5 http://127.0.0.1:5010/v1/health | grep -q '"ok":true' || { echo "console is not healthy"; exit 1; }
KEY="clinics-whatsapp-patient-desk-gujarat-2026-10"
python3 - "$KEY" <<'PY'
import importlib.util, sys
spec = importlib.util.spec_from_file_location("console_tool", "/root/console.py")
m = importlib.util.module_from_spec(spec)
spec.loader.exec_module(m)
key = sys.argv[1]
status, out = m.call("GET", "/v1/entries?type=campaign&limit=500")
print("before: campaigns =", [e.get("key") for e in out.get("items", [])])
hit = [e for e in out.get("items", []) if e.get("key") == key]
if not hit:
    print("campaign", key, "not found (already removed?)")
    sys.exit(0)
for e in hit:
    s, o = m.call("DELETE", "/v1/entries/%d" % e["id"])
    print("DELETE id", e["id"], "->", s)
status, out = m.call("GET", "/v1/entries?type=campaign&limit=500")
print("after: campaigns =", [e.get("key") for e in out.get("items", [])])
PY
