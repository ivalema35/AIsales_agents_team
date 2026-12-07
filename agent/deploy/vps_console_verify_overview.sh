# Server par (vps_run.sh se), SIRF PADHTA HAI: live console code + live data par Overview ke date filter ke KPI numbers nikalta hai (Flask test client, same code/DB jo gunicorn chala raha hai).
# Password/key kabhi print nahi hote. Kuch badalta nahi (login sirf test client ke session me hota hai).
cd /opt/agent-console/app || exit 1
set -a; . /opt/agent-console/.env; set +a
CONSOLE_AUTOSTART=0 /opt/agent-console/venv/bin/python - <<'PY'
import re, sys
sys.path.insert(0, ".")
import app as m
a = m.create_app()
c = a.test_client()
with c.session_transaction() as s:
    s["owner"] = True
def kpis(q):
    r = c.get("/" + q)
    h = r.get_data(as_text=True)
    out = []
    for label in ("Leads found", "Outreached", "Replies", "Engaged"):
        mm = re.search(r'kpi-label">%s</span></div>\s*<div class="kpi-value num">(\d+)</div>\s*<div class="kpi-sub">([^<]*)' % label, h)
        out.append("%s=%s (%s)" % (label, mm.group(1), mm.group(2).strip()) if mm else "%s=?" % label)
    note = re.search(r'Showing <strong>([^<]*)</strong>', h)
    return r.status_code, (note.group(1) if note else "?"), out
for q in ("", "?range=7d", "?range=month", "?range=all", "?range=custom&from=2026-10-15&to=2026-10-19", "?range=custom&from=bad&to=worse"):
    code, note, out = kpis(q)
    print("%-48s %s | showing %s" % (q or "(default)", code, note))
    print("    " + " | ".join(out))

import html as _h
page = c.get("/").get_data(as_text=True)
for cls, title in (("attention", "Needs your attention"), ("upcoming", "Coming up")):
    m = re.search(r'<section class="tile glass %s".*?</section>' % cls, page, re.S)
    txt = _h.unescape(re.sub(r"\s+", " ", re.sub(r"<[^>]+>", " | ", m.group(0)))) if m else "?"
    print("== " + title + ": " + re.sub(r"(\| )+", "| ", txt)[:1500])
camp = c.get("/campaigns?view=list").get_data(as_text=True)
m = re.search(r'data-label="Leads" class="r num"><a[^>]*>(\d+)</a>', camp)
print("== Campaigns table, Leads column:", m.group(1) if m else "?")
PY
