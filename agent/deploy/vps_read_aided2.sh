# Server par (vps_run.sh se), SIRF PADHTA HAI: aided.ivinfotech.com ("AI Project Dashboard") ke modules ka maksad (docstring), blueprints, models, templates, DB ke table NAAM + row counts, DEPLOY.md. Koi data row / secret print nahi hota.
A=/home/aided.ivinfotech.com/app
echo "==== module docstrings (first lines)"
for f in $A/app/*.py; do n=$(basename $f); d=$(python3 - "$f" <<'PY'
import ast, sys
try:
    t = ast.parse(open(sys.argv[1], encoding="utf-8").read())
    doc = (ast.get_docstring(t) or "").strip().splitlines()
    print(" ".join(doc[:2])[:230])
except Exception as e:
    print("(unreadable)")
PY
); echo "$n: $d"; done
echo; echo "==== blueprints"; ls -1 $A/app/blueprints | head -40
echo; echo "==== models"; ls -1 $A/app/models | head -40
echo; echo "==== templates (top level + count)"; ls -1 $A/app/templates | head -40; find $A/app/templates -type f | wc -l
echo; echo "==== blueprint docstrings"
for f in $A/app/blueprints/*.py; do n=$(basename $f); d=$(python3 - "$f" <<'PY'
import ast, sys
try:
    t = ast.parse(open(sys.argv[1], encoding="utf-8").read()); doc = (ast.get_docstring(t) or "").strip().splitlines(); print(" ".join(doc[:2])[:200])
except Exception:
    print("(unreadable)")
PY
); echo "$n: $d"; done
echo; echo "==== DB tables and row counts (no rows printed)"
python3 - <<'PY'
import sqlite3
c = sqlite3.connect("file:/home/aided.ivinfotech.com/app/instance/app.db?mode=ro", uri=True)
for (n,) in c.execute("select name from sqlite_master where type='table' and name not like 'sqlite_%' order by name"):
    print("%-32s %s" % (n, c.execute('select count(*) from "%s"' % n).fetchone()[0]))
PY
echo; echo "==== DEPLOY.md (head)"; head -70 $A/deploy/DEPLOY.md | cut -c1-190
echo; echo "==== recent app errors (last 10 lines, secrets scrubbed)"; journalctl -u ai-dashboard --no-pager -n 10 2>/dev/null | sed -E 's/(token|key|secret|password)=[^ ]+/\1=<hidden>/Ig' | cut -c1-200
