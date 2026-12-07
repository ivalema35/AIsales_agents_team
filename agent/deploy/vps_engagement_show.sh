# Server par chalta hai (vps_run.sh se):  bash agent/deploy/vps_run.sh agent/deploy/vps_engagement_show.sh [slug-ka-hissa]
# SIRF PADHTA HAI: console ke `engagement` cards (level, headline, next, signals: time + text) - koi contact/number print nahi hota. Har card ki ek line; jin cards ka level
# sent/delivered/read se upar hai (engaged, hot, replied ...) unke saare signals bhi. (vps_run.sh har argument ko upload ki file samajhta hai, isliye koi argument nahi.)
python3 - <<'PY'
import json, re, sys, urllib.request
env = open("/opt/agent-console/.env", encoding="utf-8").read()
key = re.search(r"^CONSOLE_API_KEY=(.+)$", env, re.M).group(1).strip().strip('"').strip("'")
req = urllib.request.Request("http://127.0.0.1:5010/v1/entries?type=engagement&limit=200", headers={"Authorization": "Bearer " + key})
items = json.load(urllib.request.urlopen(req, timeout=15)).get("items", [])
for e in items:
    d = e.get("data") or {}
    k = str(e.get("key"))
    print("%-40s level=%-10s | %s" % (k, d.get("level"), str(d.get("headline"))[:110]))
    sig_kinds = [str(x.get("kind")) for x in (d.get("signals") or [])]
    if d.get("level") not in ("sent", "delivered", "read", "failed") or any(k.startswith(("wa_", "template")) for k in sig_kinds):   # WhatsApp facts bhi dikhao
        print("  next:", str(d.get("next"))[:200])
        for s in d.get("signals") or []:
            print("   ", s.get("at"), "|", s.get("kind"), "|", str(s.get("text"))[:120])
PY
