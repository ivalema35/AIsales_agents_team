#!/bin/bash
# Sets up the TELEGRAM sales agent on the VPS (AlmaLinux 9) as an UNPRIVILEGED user inside a systemd sandbox. Run as root ON THE SERVER.
#   bash setup_vps_agent.sh            prepare everything (user, code, env template, systemd unit) but do NOT start
#   bash setup_vps_agent.sh --start    after the env file is filled in: check it and start the service
# Written 2026-10-15. Idempotent: running it again keeps the env file and updates code + unit.
#
# Why a sandbox: every client site has its home folder (mode 711) and many keep .env files readable by others, so a plain extra
# user could read them. The unit therefore hides /home and /var/www completely (ProtectHome=tmpfs, TemporaryFileSystem) and shows ONLY
# the agent's own folder plus the project folders listed under BindPaths= below. Memory/CPU are capped and the agent is the first thing
# the kernel kills when memory runs out (OOMScoreAdjust), so the client sites keep running.
set -u
U=salesagent
H=/home/$U
# The agent lives INSIDE the sales project, exactly like in the repo: <aisales>/agent, <aisales>/CLAUDE.md, <aisales>/.claude/agents,
# next to <aisales>/backend (the CRM + its SQLite DB) and <aisales>/frontend. So it can read and change what the CRM shows and stores.
R=${R:-/home/sales.ivinfotech.com/aisales}
PKG=${PKG:-/root/deploy_agent_vps/agent_code.tgz}
UNIT=/etc/systemd/system/salesagent-telegram.service

[ "$(id -u)" = "0" ] || { echo "run as root"; exit 1; }

if [ "${1:-}" = "--start" ]; then
  ENVF=$R/agent/.env
  for k in TELEGRAM_BOT_TOKEN TELEGRAM_OWNER_ID CLAUDE_CODE_OAUTH_TOKEN; do
    v=$(grep -E "^$k=" "$ENVF" "$H/claude.env" 2>/dev/null | head -1 | cut -d= -f2- | tr -d '\r\n ')
    [ -n "$v" ] || { echo "MISSING $k in $ENVF / $H/claude.env - fill it in first (see the comments in the files)"; exit 1; }
  done
  su - $U -c 'claude --version' || { echo "claude is not installed for $U"; exit 1; }
  systemctl daemon-reload && systemctl enable --now salesagent-telegram && sleep 8
  systemctl is-active salesagent-telegram
  su - $U -c "cd $R && python agent/fastlane/telegram_lane.py status"
  tail -n 12 $R/agent/state/fastlane/fastlane.log 2>/dev/null
  exit 0
fi

if [ "${1:-}" = "--grant" ]; then
  # Gives the agent WRITE access to chosen projects (and the right to reload/restart exactly their services). Run it only when the
  # owner decided so:  bash setup_vps_agent.sh --grant ivinfotech sales
  shift
  command -v setfacl >/dev/null || { echo "setfacl is missing (dnf install acl)"; exit 1; }
  test -f "$UNIT" || { echo "run the plain setup first"; exit 1; }
  LIST=/etc/salesagent_units.list; touch $LIST
  [ $# -gt 0 ] || { echo "usage: --grant ivinfotech|sales ..."; exit 1; }
  for p in "$@"; do
    EXTRA_BIND=""
    case "$p" in
      # sales: the CRM code + its SQLite DB (backend) and the screens (frontend). NOT .git and NOT the docs: those stay read-only for the agent.
      sales)      DIRS="$R/backend $R/frontend";  UNITS="bos-api.service bos-worker.service bos-poller.service bos-scheduler.service bos-scraper.service" ;;
      ivinfotech) DIRS="/var/www/ivinfotech";     UNITS="ivinfotech.service"; EXTRA_BIND=/var/www/ivinfotech ;;
      *) echo "unknown project '$p' (known: sales, ivinfotech)"; exit 1 ;;
    esac
    B=/root/backups/before_agent_grant_$(date +%Y%m%d_%H%M); mkdir -p $B
    for DIR in $DIRS; do
      test -d "$DIR" || { echo "$DIR not found"; exit 1; }
      echo "== backup of $DIR -> $B (without venv / node_modules)"
      tar -czf "$B/$(echo $DIR | tr / _).tgz" --exclude=venv --exclude=node_modules --exclude=__pycache__ "$DIR" 2>&1 | tail -2
      echo "== write access for $U on $DIR (ACL; the owner of the files stays the same)"
      setfacl -R -m u:$U:rwX "$DIR" && setfacl -R -d -m u:$U:rwX "$DIR"
      echo "== secrets stay out of reach: files that look like keys / env files lose the agent's ACL entry (listed below)"
      find "$DIR" -type f \( -name '.env' -o -name '.env.*' -o -name '*.pem' -o -name '*.key' -o -name 'credentials*' -o -name '*secret*' \) \
           -not -path '*/node_modules/*' -not -path '*/venv/*' -print -exec setfacl -x u:$U {} \; 2>/dev/null
    done
    [ -z "$EXTRA_BIND" ] || grep -q "^BindPaths=$EXTRA_BIND\$" $UNIT || sed -i "/^# More project folders the agent may work in/a BindPaths=$EXTRA_BIND" $UNIT
    for u in $UNITS; do grep -qx "$u" $LIST || echo "$u" >> $LIST; done
  done
  echo "== polkit rule: $U may start/stop/reload/restart ONLY the units in $LIST"
  {
    echo "polkit.addRule(function(action, subject) {"
    echo "  var units = [$(sed 's/.*/"&"/' $LIST | paste -sd, -)];"
    echo "  if (action.id == \"org.freedesktop.systemd1.manage-units\" && subject.user == \"$U\" && units.indexOf(action.lookup(\"unit\")) >= 0) { return polkit.Result.YES; }"
    echo "});"
  } > /etc/polkit-1/rules.d/50-salesagent.rules
  systemctl daemon-reload
  systemctl is-active --quiet salesagent-telegram && systemctl restart salesagent-telegram && echo "service restarted with the new folders"
  echo "granted: $*   (undo: remove the BindPaths line, 'setfacl -R -x u:$U <dir>', and the units from $LIST)"
  exit 0
fi

if [ "${1:-}" = "--install-video" ]; then
  # Video finishing on the server WITHOUT a browser: a static ffmpeg (has libass + harfbuzz, so Hindi / Gujarati captions with word-by-word
  # highlight can be burned in from an .ass file) and the Noto fonts, both installed ONLY in the agent's home. kie.ai makes the clips
  # in its cloud; only the captions / overlays / joining are done here (nice'd, inside the service's CPU and memory limits).
  # The downloads are third-party files (ffmpeg static build, Google Noto fonts): the owner decides to run this.
  su - $U -c 'set -e
    mkdir -p ~/.local/bin ~/.fonts ~/tmp_dl
    cd ~/tmp_dl
    [ -x ~/.local/bin/ffmpeg ] || { curl -fsSL -o ff.tar.xz https://johnvansickle.com/ffmpeg/releases/ffmpeg-release-amd64-static.tar.xz
      tar -xf ff.tar.xz && cp ffmpeg-*-static/ffmpeg ffmpeg-*-static/ffprobe ~/.local/bin/ && chmod 755 ~/.local/bin/ffmpeg ~/.local/bin/ffprobe; }
    B=https://raw.githubusercontent.com/notofonts/notofonts.github.io/main/fonts
    for f in NotoSansDevanagari/hinted/ttf/NotoSansDevanagari-Bold.ttf NotoSansGujarati/hinted/ttf/NotoSansGujarati-Bold.ttf NotoSans/hinted/ttf/NotoSans-Bold.ttf; do
      [ -s ~/.fonts/$(basename $f) ] || curl -fsSL -o ~/.fonts/$(basename $f) $B/$f; done
    fc-cache -f ~/.fonts >/dev/null 2>&1 || true
    cd ~ && rm -rf ~/tmp_dl
    ~/.local/bin/ffmpeg -hide_banner -version | head -1
    ~/.local/bin/ffmpeg -hide_banner -filters 2>/dev/null | grep -E " subtitles | ass " | head -2
    ls ~/.fonts'
  exit 0
fi

test -f "$PKG" || { echo "code package $PKG not found - upload it first"; exit 1; }

echo "== 1. user (no password, no sudo)"
id $U >/dev/null 2>&1 || useradd -m -s /bin/bash $U
passwd -l $U >/dev/null 2>&1
test -d "$R/backend" || { echo "$R/backend not found - is R right?"; exit 1; }
mkdir -p $H/.local/bin
ln -sf /usr/bin/python3 $H/.local/bin/python       # the tools and the briefing say "python"; AlmaLinux only has python3

echo "== 2. code into $R (only CLAUDE.md, .claude/ and agent/ - nothing of the CRM is touched; agent/state and agent/.env are kept)"
tar -xzf "$PKG" -C $R
mkdir -p $R/agent/state
chown -R $U:$U $R/agent $R/.claude $R/CLAUDE.md    # the rest of $R stays root-owned: the agent can read it, and write only what --grant allows
echo "== 3. env files (created only if missing; mode 600)"
if [ ! -f $R/agent/.env ]; then
  cat > $R/agent/.env <<'EOF'
# Telegram agent settings. Fill in, then run: bash setup_vps_agent.sh --start      (never paste these values in a chat)
TELEGRAM_BOT_TOKEN=
TELEGRAM_OWNER_ID=
OWNER_CHANNEL=telegram
# later: APIFY_TOKEN=   KIE_API_KEY=   RESEND_API_KEY=  ...
EOF
fi
if [ ! -f $H/claude.env ]; then
  cat > $H/claude.env <<'EOF'
# One-year Claude login token for the subscription. Create it on the owner's PC with:  claude setup-token   then paste the value below.
CLAUDE_CODE_OAUTH_TOKEN=
EOF
fi
chown -R $U:$U $H
chown $U:$U $R/agent/.env                          # created above as root: the agent must own its own env file
chmod 600 $R/agent/.env $H/claude.env

echo "== 4. Claude Code for $U (official installer, as $U; needs internet)"
su - $U -c 'command -v claude >/dev/null 2>&1 || (curl -fsSL https://claude.ai/install.sh | bash)' || echo "!! install failed: install claude for $U by hand, then run --start"

echo "== 5. systemd unit (sandbox + limits)"
cat > $UNIT <<EOF
[Unit]
Description=Ivinfotech sales agent - Telegram lane (unprivileged, sandboxed)
After=network-online.target
Wants=network-online.target

[Service]
User=$U
Group=$U
WorkingDirectory=$R
Environment=HOME=$H
Environment=PATH=$H/.local/bin:/usr/local/bin:/usr/bin
EnvironmentFile=$H/claude.env
ExecStart=/usr/bin/python3 $R/agent/fastlane/telegram_lane.py run
Restart=always
RestartSec=10

# --- sandbox: the service sees only its own home and the project folders listed in BindPaths= ---
NoNewPrivileges=true
PrivateTmp=true
ProtectSystem=full
ProtectHome=tmpfs
TemporaryFileSystem=/var/www
BindPaths=$H
BindPaths=$R
# the CRM's secrets are invisible to the agent, whatever the file permissions say (webhook secret = the key to forge owner approvals)
InaccessiblePaths=$R/backend/.env
# More project folders the agent may work in (one per line, added only when the owner says so). Example:  BindPaths=/var/www/ivinfotech
RestrictSUIDSGID=true
LockPersonality=true

# --- limits: client sites must never suffer from the agent ---
MemoryHigh=1100M
MemoryMax=1500M
CPUQuota=60%
TasksMax=300
Nice=10
OOMScoreAdjust=800

[Install]
WantedBy=multi-user.target
EOF
systemctl daemon-reload
systemd-analyze verify $UNIT 2>&1 | head -5

echo
echo "DONE (not started). Next: 1) put TELEGRAM_BOT_TOKEN and TELEGRAM_OWNER_ID into $R/agent/.env"
echo "                         2) put CLAUDE_CODE_OAUTH_TOKEN into $H/claude.env"
echo "                         3) bash setup_vps_agent.sh --start"
echo "Free memory now (MB): $(free -m | awk '/Mem:/ {print $7}') available; swap used: $(free -m | awk '/Swap:/ {print $3}')"
