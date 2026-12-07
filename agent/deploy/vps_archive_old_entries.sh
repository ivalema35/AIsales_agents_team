# Server par chalta hai (vps_run.sh se):  bash agent/deploy/vps_run.sh agent/deploy/vps_archive_old_entries.sh
# Ek baar: /root/*.entries.json (purani uploads, jo console me ja chuki hain) ko /root/pushed_old/ me rakh deta hai, taaki koi bhi update/push unhe dobara push karke
# lead ka live status peeche na kar de. Kuch delete nahi hota, sirf move.
shopt -s nullglob
files=(/root/*.entries.json)
mkdir -p /root/pushed_old
for f in "${files[@]}"; do mv -v "$f" /root/pushed_old/; done
echo "archived ${#files[@]} file(s); entries files still in /root: $(compgen -G "/root/*.entries.json" | wc -l)"
