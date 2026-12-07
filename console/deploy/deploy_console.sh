#!/bin/bash
# Installs the Agent Console on the VPS next to everything else WITHOUT touching the live sales site: it only listens on 127.0.0.1:5010.
# (The switch of sales.ivinfotech.com to the new console is a separate, reversible step: console_cutover.sh.)  Run as root ON THE SERVER.
#   bash deploy_console.sh            install / update the code, venv, service (does not start without a password)
#   bash deploy_console.sh --start    check the password is set, start the service, show health
# Idempotent. Keeps /opt/agent-console/.env and /opt/agent-console/data (the database) on every update.
set -u
U=console
C=/opt/agent-console
PKG=${PKG:-/root/console_pkg.tgz}
UNIT=/etc/systemd/system/agent-console.service
[ "$(id -u)" = "0" ] || { echo "run as root"; exit 1; }

if [ "${1:-}" = "--start" ]; then
  pw=$(grep -E '^CONSOLE_PASSWORD=' $C/.env 2>/dev/null | head -1 | cut -d= -f2- | tr -d '\r\n')
  [ ${#pw} -ge 10 ] || { echo "CONSOLE_PASSWORD is missing or shorter than 10 characters in $C/.env - set it first (set_vps_secret.ps1 -Name CONSOLE_PASSWORD)"; exit 1; }
  systemctl daemon-reload && systemctl enable agent-console >/dev/null 2>&1; systemctl restart agent-console; sleep 4
  echo "service: $(systemctl is-active agent-console)"
  echo "health : $(curl -s -m 8 http://127.0.0.1:5010/v1/health)"
  echo "login  : HTTP $(curl -s -o /dev/null -m 8 -w '%{http_code}' http://127.0.0.1:5010/login)  (expect 200)"
  echo "memory : $(systemctl show agent-console -p MemoryCurrent --value | awk '{printf "%.0f MB", $1/1048576}')"
  exit 0
fi

test -f "$PKG" || { echo "package $PKG not found - upload it first"; exit 1; }
echo "== 1. user and folders"
id $U >/dev/null 2>&1 || useradd -r -m -d /home/$U -s /sbin/nologin $U
mkdir -p $C/app $C/data
echo "== 2. code (replaces app files only; .env and data stay)"
rm -rf $C/app/templates $C/app/static $C/app/seed
tar -xzf "$PKG" -C $C/app
echo "== 3. python environment"
[ -x $C/venv/bin/python ] || python3 -m venv $C/venv
$C/venv/bin/pip install -q --disable-pip-version-check -r $C/app/requirements.txt || { echo "pip install failed"; exit 1; }
$C/venv/bin/python -c "import flask, gunicorn; print('flask', flask.__version__, '| gunicorn', gunicorn.__version__)"
echo "== 4. settings file (created only if missing; mode 600)"
if [ ! -f $C/.env ]; then
  cat > $C/.env <<EOF
# Agent Console settings. CONSOLE_PASSWORD is the owner's login: set it with set_vps_secret.ps1 (hidden prompt), never in a chat.
CONSOLE_PASSWORD=
# The agent's write key (generated here, 48 hex characters). The agent reads it from the PC with fetch_console_key.ps1.
CONSOLE_API_KEY=$(openssl rand -hex 24)
CONSOLE_DATA_DIR=$C/data
CONSOLE_PORT=5010
EOF
fi
chown -R $U:$U $C
chmod 600 $C/.env
echo "== 5. systemd unit (one worker so the login lock counts correctly; hardened; small memory cap)"
cat > $UNIT <<EOF
[Unit]
Description=Agent Console (owner dashboard of the sales agent)
After=network.target

[Service]
User=$U
Group=$U
WorkingDirectory=$C/app
EnvironmentFile=$C/.env
ExecStart=$C/venv/bin/gunicorn --bind 127.0.0.1:5010 --workers 1 --threads 4 --timeout 30 --access-logfile - app:app
Restart=always
RestartSec=5
NoNewPrivileges=true
PrivateTmp=true
ProtectSystem=strict
ProtectHome=true
ReadWritePaths=$C/data
RestrictSUIDSGID=true
MemoryMax=300M
CPUQuota=40%
OOMScoreAdjust=300

[Install]
WantedBy=multi-user.target
EOF
systemctl daemon-reload
systemd-analyze verify $UNIT 2>&1 | head -3
echo
echo "DONE (not started). Next: set the password, then:  bash deploy_console.sh --start"
echo "Free memory now (MB): $(free -m | awk '/Mem:/ {print $7}')"
