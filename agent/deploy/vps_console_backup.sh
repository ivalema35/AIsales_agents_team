# Server par chalta hai (vps_run.sh se):  bash agent/deploy/vps_run.sh agent/deploy/vps_console_backup.sh
# Console deploy se pehle: purana code + database ki copy /root me rakhta hai (kuch badalta nahi), aur lead / entry ki ginti dikhata hai.
set -e
ts=$(date +%Y%m%d_%H%M%S)
cp -a /opt/agent-console/app /root/console_app_backup_$ts
python3 - <<PY
import sqlite3, shutil
src = sqlite3.connect("/opt/agent-console/data/console.db")
dst = sqlite3.connect("/root/console_db_backup_$ts.db")
src.backup(dst); dst.close()
rows = dict(src.execute("SELECT type, COUNT(*) FROM entries WHERE deleted_at IS NULL GROUP BY type").fetchall())
print("entries by type:", rows)
PY
echo "backup: /root/console_app_backup_$ts  /root/console_db_backup_$ts.db"
ls /root | grep -c console_app_backup | sed 's/^/backups kept: /'
