# Server par chalta hai (vps_run.sh se):  bash agent/deploy/vps_run.sh agent/deploy/vps_claude_web_start.sh
# Owner ki apni service "claude-web" (Claude remote control, root) ko START karta hai (reboot ke baad wo band rah gayi thi: service enabled nahi hai).
# Sirf start + status. Boot par apne aap chalu karne (enable) ka badlav yahan NAHI hota: wo owner ki alag OK se (vps_claude_web_enable.sh).
mask() { sed -E 's/[A-Za-z0-9_\-]{36,}/***/g; s#(https?://[^ ]*(session|code|token|auth)[^ ]*)#<link hidden>#Ig'; }
echo "before: $(systemctl is-active claude-web)"
systemctl start claude-web
for i in 1 2 3 4 5 6; do sleep 3; [ "$(systemctl is-active claude-web)" = "active" ] && break; done
echo "after : $(systemctl is-active claude-web)  (enabled at boot: $(systemctl is-enabled claude-web 2>&1))"
sleep 6
echo "== log since start (masked)"; journalctl -u claude-web --no-pager --since "-90s" 2>&1 | mask | cut -c1-200 | tail -25
