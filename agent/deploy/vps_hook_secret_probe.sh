# Server par chalta hai (vps_run.sh se):  bash agent/deploy/vps_run.sh agent/deploy/vps_hook_secret_probe.sh
# SIRF PADHTA HAI: console env me CONSOLE_RESEND_WEBHOOK_SECRET sahi shape me hai ya nahi. Value kabhi print nahi hoti: sirf haan/naa, lambai aur decode hone ke baad ke byte.
python3 - <<'PY'
import base64, re
try:
    lines = [l for l in open("/opt/agent-console/.env", encoding="utf-8").read().splitlines() if l.startswith("CONSOLE_RESEND_WEBHOOK_SECRET=")]
except OSError as exc:
    raise SystemExit("cannot read the env file: %s" % type(exc).__name__)
print("lines with that name:", len(lines))
if lines:
    v = lines[-1].split("=", 1)[1].strip().strip('"').strip("'")
    print("length:", len(v), "| starts with whsec_:", v.startswith("whsec_"), "| contains whitespace:", bool(re.search(r"\s", v)))
    body = v[6:] if v.startswith("whsec_") else v
    try:
        raw = base64.b64decode(body, validate=True)
        print("base64 valid: True | decoded bytes:", len(raw), "(the console needs at least 16)")
    except Exception as exc:
        print("base64 valid: False (%s)" % type(exc).__name__)
PY
ls -l /opt/agent-console/.env | awk '{print "env file mode/owner:", $1, $3":"$4}'
echo "service user: $(systemctl show agent-console -p User --value)"
