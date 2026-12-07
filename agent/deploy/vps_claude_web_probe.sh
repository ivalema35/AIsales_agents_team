# Server par chalta hai (vps_run.sh se):  bash agent/deploy/vps_run.sh agent/deploy/vps_claude_web_probe.sh
# SIRF PADHTA HAI: server par Claude "remote control" (claude-web.service) kyun disconnect dikha raha hai. Tokens / keys / session links ki value kabhi print nahi hoti
# (lambi strings *** se dhak di jaati hain, Environment= ki values chhupi rehti hain).
mask() { sed -E 's/[A-Za-z0-9_\-]{36,}/***/g; s#(https?://[^ ]*(session|code|token|auth)[^ ]*)#<link hidden>#Ig'; }
echo "== boot / uptime"; uptime -s; uptime -p
echo "== unit"; systemctl is-active claude-web 2>&1; systemctl is-enabled claude-web 2>&1
systemctl show claude-web -p ActiveState -p SubState -p Result -p ExecMainStatus -p NRestarts -p ActiveEnterTimestamp -p ActiveExitTimestamp 2>&1
echo "== unit file (ExecStart / User / WorkingDirectory only; Environment values hidden)"
systemctl cat claude-web 2>&1 | grep -E "^(ExecStart|User|WorkingDirectory|Restart|RestartSec|EnvironmentFile|Environment)" | sed -E 's/(Environment=[A-Za-z0-9_]+=).*/\1<hidden>/' | mask
echo "== processes"; ps -eo pid,etime,user,args | grep -i "[c]laude" | mask | cut -c1-200
echo "== claude version"; (command -v claude && claude --version) 2>&1 | head -3
echo "== last log lines (masked)"; journalctl -u claude-web --no-pager -n 45 2>&1 | mask | cut -c1-220
echo "== network to claude.ai / api.anthropic.com"
for u in https://claude.ai https://api.anthropic.com; do printf "%s -> " $u; curl -s -o /dev/null -m 10 -w "%{http_code}\n" $u; done
echo "== login files (names + modification time only)"; ls -la --time-style=long-iso /root/.claude/ 2>/dev/null | awk '{print $6, $7, $8}' | head -15
echo "== dns / time sanity"; date -u; (timedatectl 2>/dev/null | grep -E "synchronized|NTP") | head -2
