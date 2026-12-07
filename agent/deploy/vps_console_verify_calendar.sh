# Server par (vps_run.sh se), SIRF PADHTA HAI: live console code + live data par Overview ka leads calendar check karta hai (Flask test client, same code/DB jo gunicorn chala raha hai).
# Dekhta hai: page 200, purane teen panels gaye, calendar ka JSON data (din -> leads ki ginti), static/lead_calendar.js serve hota hai. Password/key print nahi hote. Kuch badalta nahi.
cd /opt/agent-console/app || exit 1
set -a; . /opt/agent-console/.env; set +a
CONSOLE_AUTOSTART=0 /opt/agent-console/venv/bin/python - <<'PY'
import json, re, sys
sys.path.insert(0, ".")
import app as m
a = m.create_app()
c = a.test_client()
with c.session_transaction() as s:
    s["owner"] = True
r = c.get("/?range=all")
page = r.get_data(as_text=True)
print("GET / ->", r.status_code)
for gone in ("Needs your attention", "Coming up", 'id="h-activity"'):
    print("  old panel text present?", gone, "->", gone in page)
print("  calendar section present:", "Leads found, day by day" in page, "| script tag:", "lead_calendar.js" in page)
mm = re.search(r"data-lc='([^']*)'", page)
data = json.loads(mm.group(1)) if mm else {}
days = data.get("days", {})
print("  calendar total leads:", data.get("total"), "| peak:", data.get("peak"), "| default day:", data.get("default"), "| first:", data.get("first"))
for k in sorted(days):
    print("   ", k, days[k]["n"], "lv", days[k]["lv"], "|", ", ".join(x["name"][:22] for x in days[k]["leads"][:3]))
# 28 Oct: page ka order (KPI -> calendar -> Good morning -> Limits -> Pipeline) aur calendar ke din ke hisaab se KPI numbers
marks = ['data-kpi="0"', 'data-kpi="3"', 'id="h-cal"', 'id="h-hero"', 'id="h-res"', 'id="h-pipe"']
pos = [page.find(x) for x in marks]
print("  order KPI > calendar > hello > limits > pipeline:", pos == sorted(pos) and -1 not in pos, pos)
print("  KPI hooks:", len(re.findall(r'data-kpi="\d"', page)), "| note id:", 'id="period-note"' in page, "| scope on ?range=all:", repr(data.get("scope")), "| range:", data.get("range"))
page_today = c.get("/").get_data(as_text=True)
mt = re.search(r"data-lc='([^']*)'", page_today)
today_data = json.loads(mt.group(1)) if mt else {}
print("  default page (Today): scope =", today_data.get("scope"), "| today =", today_data.get("today"))
kpi = data.get("kpi", {})
print("  per-day KPI rows:", len(kpi), "| empty-day row:", data.get("kpi_empty"))
for k in sorted(kpi)[-5:]:
    print("    KPI", k, [pair[0] for pair in kpi[k]], "|", kpi[k][1][1])
for path in ("/static/lead_calendar.js", "/static/app.css"):
    print("GET", path, "->", c.get(path).status_code)
PY
