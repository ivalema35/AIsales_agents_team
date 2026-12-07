# Server par (vps_run.sh se): SIRF PADHTA HAI. Live CRM ka code (sirf .py, static, templates; .env / db nahi) base64 me chhapta hai,
# taaki local copy se diff ho sake. Saath me engagement sync scripts aur backups ki list.
set -e
cd /opt/agent-console
echo "== TAR"
tar -cz $(ls app/*.py app/static/* app/templates/* engagement_sync.py pageless_engagement.py 2>/dev/null) | base64 -w0
echo
echo "== LS"
ls -l --time-style=+%m-%d_%H:%M app app/templates app/static | grep -vi '\.env'
