# Is PC par chalta hai (server par nahi):  bash agent/deploy/pack_console.sh
# console ka code agent/state/console_pkg.tgz me pack karta hai. Naya .py module jodo to yahan list me jodna mat bhoolna (email_hooks.py pehle list me nahi tha: webhook route import fail hota).
# Phir deploy:  bash agent/deploy/vps_run.sh agent/deploy/vps_console_code_only.sh agent/state/console_pkg.tgz console/deploy/deploy_console.sh
set -e
cd "$(dirname "${BASH_SOURCE[0]}")/../.."
MODULES="app.py calendar_view.py leads_view.py lead_calendar.py email_hooks.py lead_form.py"
for m in $MODULES; do [ -f "console/$m" ] || { echo "missing console/$m"; exit 1; }; done
# koi bhi nayi console/*.py file jo list me nahi hai, use pakadne ke liye chetavni
for f in console/*.py; do b=$(basename "$f"); case " $MODULES " in *" $b "*) ;; *) echo "WARNING: console/$b is not in the package list (add it to MODULES if the app imports it)";; esac; done
tar --force-local --exclude='__pycache__' --exclude='*.pyc' -czf agent/state/console_pkg.tgz -C console $MODULES requirements.txt templates static seed
echo "packed agent/state/console_pkg.tgz"; tar tzf agent/state/console_pkg.tgz | grep -E "\.py$"
