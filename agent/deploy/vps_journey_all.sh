# Server par chalta hai (vps_run.sh se):  bash agent/deploy/vps_run.sh agent/deploy/vps_journey_all.sh agent/engagement/pageless_engagement.py
# Journey card HAR lead me (4 Nov 2026, owner): live console me seedha badlav, repo ke console/ me nahi (owner: "local me code mat likh").
#   1. leads_view.slug_of: page wali lead ke alawa lead ki `engagement_key` bhi padhta hai
#   2. leads.html: Journey card hamesha dikhta hai (kuch bheja nahi to "not messaged yet" wala chhota card)
#   3. pageless_engagement.py: bina-page wali leads ke liye engagement (journey ka data) CRM events se banata hai (ek baar chalta hai; cron alag se owner ke OK par)
# Idempotent: dobara chalane par kuch dobara nahi badalta. Pehle vps_console_backup.sh chalao. Entries / lead status / campaign counters ko haath nahi lagata.
# NOTE: kabhi pack_console.sh se naya console code deploy karo to ye script phir se chalao (repo ke console/ me ye patch nahi hai).
set -e
APP=/opt/agent-console/app
PY=/opt/agent-console/venv/bin/python
[ -f /root/pageless_engagement.py ] || { echo "upload missing: pageless_engagement.py"; exit 1; }
echo "== 1. patch leads_view.py + leads.html (in place)"
$PY - <<'PYEOF'
import re
def patch(path, pairs):
    s = open(path, encoding="utf-8").read()
    for marker, old, new in pairs:
        if marker in s:
            print("  already patched:", path.split("/")[-1], "-", marker)
            continue
        assert s.count(old) == 1, (path, old[:60], s.count(old))
        s = s.replace(old, new)
        print("  patched:", path.split("/")[-1], "-", marker)
    open(path, "w", encoding="utf-8").write(s)

patch("/opt/agent-console/app/leads_view.py", [(
    "engagement_key",
    '    m = re.search(r"(?:/campaign/|^)([a-z0-9][a-z0-9-]{5,60})/?$", text(d.get("page_slug") or d.get("page_url"), 200))\n    return m.group(1) if m else ""',
    '    m = re.search(r"(?:/campaign/|^)([a-z0-9][a-z0-9-]{5,60})/?$", text(d.get("page_slug") or d.get("page_url"), 200))\n'
    '    if m:\n        return m.group(1)\n'
    '    k = re.match(r"^[a-z0-9][a-z0-9-]{5,60}$", text(d.get("engagement_key"), 80))        # leads without a landing page: their own key (pageless_engagement.py)\n'
    '    return k.group(0) if k else ""')])

patch("/opt/agent-console/app/templates/leads.html", [
    ("journey-always-open", "    {% if l.journey and l.journey.groups %}\n    <section class=\"tile glass journey\"",
     "    {% if l.journey %}{# journey-always-open #}\n    <section class=\"tile glass journey\""),
    ("journey-no-groups", "      <ul class=\"jgroups\">\n        {% for g in l.journey.groups %}",
     "      {% if not l.journey.groups %}{# journey-no-groups #}<p class=\"muted\">No message has gone to this lead yet. When one is sent, every step shows here: sent, delivered, read, replied.</p>{% endif %}\n      <ul class=\"jgroups\">\n        {% for g in l.journey.groups %}"),
    ("journey-fine-print", "      <p class=\"muted fine\">Ticks work like WhatsApp:",
     "      {% if l.journey.groups %}{# journey-fine-print #}<p class=\"muted fine\">Ticks work like WhatsApp:"),
])
s = open("/opt/agent-console/app/templates/leads.html", encoding="utf-8").read()
if "journey-fine-print" in s and "an empty one means not yet.</p>{% endif %}" not in s:
    old = "an empty one means not yet.</p>\n    </section>"
    assert s.count(old) == 1, s.count(old)
    s = s.replace(old, "an empty one means not yet.</p>{% endif %}\n    </section>")
    open("/opt/agent-console/app/templates/leads.html", "w", encoding="utf-8").write(s)
    print("  patched: leads.html - closing endif")
PYEOF
$PY -m py_compile $APP/leads_view.py && echo "leads_view.py compiles"

echo "== 2. install the page-less engagement script"
cp /root/pageless_engagement.py /opt/agent-console/pageless_engagement.py
chmod 644 /opt/agent-console/pageless_engagement.py
echo "-- dry run"
/usr/bin/python3 /opt/agent-console/pageless_engagement.py --dry

echo "== 3. restart console + health"
systemctl restart agent-console; sleep 4
echo "service: $(systemctl is-active agent-console)"
for i in 1 2 3 4 5 6; do out=$(curl -s -m 5 http://127.0.0.1:5010/v1/health || true); case "$out" in *'"ok":true'*|*'"ok": true'*) echo "healthy"; break;; esac; [ "$i" = 6 ] && { echo "NOT HEALTHY"; exit 1; }; sleep 2; done

echo "== 4. one real run (NO cron: a recurring job needs the owner's own OK; until then run this script again by hand, or ask the agent)"
/usr/bin/python3 /opt/agent-console/pageless_engagement.py
