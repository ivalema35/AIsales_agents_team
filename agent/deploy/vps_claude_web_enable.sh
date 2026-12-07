# Server par chalta hai (vps_run.sh se):  bash agent/deploy/vps_run.sh agent/deploy/vps_claude_web_enable.sh
# SIRF owner ki OK ke baad. "claude-web" (Claude remote control, root) ko BOOT par apne aap chalu hone ke liye enable karta hai, taaki server reboot ke baad
# remote access khud wapas aaye (11:14 IST ke reboot ke baad wo band reh gaya tha kyunki service enabled nahi thi). Wapas band karne ke liye: systemctl disable claude-web
systemctl enable claude-web 2>&1
echo "enabled at boot: $(systemctl is-enabled claude-web)   active now: $(systemctl is-active claude-web)"
