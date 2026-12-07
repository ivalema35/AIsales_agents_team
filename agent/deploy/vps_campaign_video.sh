# Server par chalta hai (vps_run.sh se): WhatsApp template ka header video (sirf ek mp4, koi page nahi) ko
#   https://www.ivinfotech.com/assets/campaign/<DIR>/<NAME>   par public karta hai (Meta ko send ke waqt is link se video khichna hai).
# Sirf ek NAYA folder banata hai: app.py / templates / DB / gunicorn ko haath nahi, koi restart nahi. Purani koi file overwrite nahi hoti
# (template ki approval link se bandhi hai: naya video = naya VIDEO_DIR). sha256 hard-coded hai: koi aur file refuse. Fail par apne aap rollback.
#   bash agent/deploy/vps_run.sh agent/deploy/vps_campaign_video.sh agent/state/outreach/assets/SAMPLE_detailing_hi_v1.mp4
# Local test (server ke bina): DEPLOY_ROOT=/tmp/fake SRC=<mp4> SKIP_NET=1 bash agent/deploy/vps_campaign_video.sh
set -uo pipefail
S="${DEPLOY_ROOT:-/var/www/ivinfotech}"
DIR="${VIDEO_DIR:-det-studios-v1-k7q3x9}"
NAME="${VIDEO_NAME:-detailing_hi_v1.mp4}"
SRC="${SRC:-/root/SAMPLE_detailing_hi_v1.mp4}"
WANT_SHA="${WANT_SHA:-af6a688118686ca7514d432a480a2f596630ea891e598d202a5175344e8bd621}"
T="$S/assets/campaign/$DIR"
URL="https://www.ivinfotech.com/assets/campaign/$DIR/$NAME"
NEWDIR=0; NEWFILE=0

echo "== 1. input"
[ -f "$SRC" ] || { echo "upload missing: $SRC"; exit 1; }
size=$(stat -c %s "$SRC"); sha=$(sha256sum "$SRC" | cut -d' ' -f1)
echo "size $size bytes, sha256 $sha"
[ "$sha" = "$WANT_SHA" ] || { echo "REFUSED: sha256 is not the one the owner approved for the template sample"; exit 1; }
[ "$size" -ge 1000000 ] && [ "$size" -lt 16777216 ] || { echo "REFUSED: size must be 1 MB .. 16 MB (WhatsApp limit)"; exit 1; }
head -c 12 "$SRC" | grep -q "ftyp" || { echo "REFUSED: not an MP4 (no ftyp box)"; exit 1; }
printf '%s' "$DIR" | grep -Eq '^[a-z0-9][a-z0-9-]{5,60}$' || { echo "REFUSED: bad directory name"; exit 1; }
printf '%s' "$NAME" | grep -Eq '^[a-z0-9_]{3,60}\.mp4$' || { echo "REFUSED: bad file name"; exit 1; }

echo; echo "== 2. target $T"
[ -d "$S/assets" ] || { echo "site assets folder missing: $S/assets (wrong server?)"; exit 1; }
if [ -e "$T/$NAME" ]; then
  have=$(sha256sum "$T/$NAME" | cut -d' ' -f1)
  if [ "$have" = "$sha" ]; then echo "already deployed with the same bytes: only re-checking"
  else echo "REFUSED: $T/$NAME exists with DIFFERENT bytes. Never overwrite: use a new VIDEO_DIR."; exit 1; fi
else
  [ -d "$T" ] || NEWDIR=1
  NEWFILE=1
fi

rollback() {
  echo "!!! ROLLBACK: removing what this run added"
  [ "$NEWFILE" = 1 ] && rm -f "$T/$NAME"
  [ "$NEWDIR" = 1 ] && rmdir "$T" 2>/dev/null
  echo "rolled back (nothing else was touched)"
  exit 1
}

echo; echo "== 3. copy"
if [ "$NEWFILE" = 1 ]; then
  mkdir -p "$T" && cp "$SRC" "$T/$NAME" || rollback
  OWN=$(stat -c %U:%G "$S/assets")
  chown -R "$OWN" "$T" 2>/dev/null || echo "note: chown skipped"
  chmod 755 "$T"; chmod 644 "$T/$NAME"
  [ "$(sha256sum "$T/$NAME" | cut -d' ' -f1)" = "$sha" ] || { echo "copy differs from the source"; rollback; }
  ls -la "$T"
fi

if [ "${SKIP_NET:-0}" = "1" ]; then echo; echo "SKIP_NET=1: network checks skipped (local test)"; echo "URL would be: $URL"; exit 0; fi

echo; echo "== 4. gunicorn direct (127.0.0.1:5000)"
FAIL=0
r=$(curl -s -o /dev/null -w "%{http_code} %{content_type}" -r 0-1023 "http://127.0.0.1:5000/assets/campaign/$DIR/$NAME"); echo "range 0-1023 -> $r"
case "$r" in "206 video/mp4"*|"200 video/mp4"*) ;; *) FAIL=1;; esac
r=$(curl -s -o /dev/null -w "%{http_code} %{content_type} %{size_download}" "http://127.0.0.1:5000/assets/campaign/$DIR/$NAME"); echo "full -> $r"
[ "$r" = "200 video/mp4 $size" ] || FAIL=1
[ "$FAIL" = 0 ] || { echo "local check FAILED"; rollback; }

echo; echo "== 5. public check (what Meta will fetch)"
r=$(curl -s -o /tmp/iv_pub_video.mp4 -w "%{http_code} %{content_type} %{size_download} redirects=%{num_redirects}" "$URL"); echo "GET $URL -> $r"
[ "$r" = "200 video/mp4 $size redirects=0" ] || { echo "public GET is not a clean 200 video/mp4 of the right size"; FAIL=1; }
pub=$(sha256sum /tmp/iv_pub_video.mp4 2>/dev/null | cut -d' ' -f1); echo "public sha256 $pub"
[ "$pub" = "$sha" ] || { echo "public bytes differ from the approved file"; FAIL=1; }
rm -f /tmp/iv_pub_video.mp4
r=$(curl -s -o /dev/null -w "%{http_code}" -r 0-1023 "$URL"); echo "public range 0-1023 -> $r"
case "$r" in 206|200) ;; *) FAIL=1;; esac
r=$(curl -sI "$URL" | grep -i -E "^(content-type|content-length|accept-ranges|server):" | tr -d '\r' | tr '\n' ' '); echo "HEAD: $r"
[ "$FAIL" = 0 ] || { echo "public check FAILED"; rollback; }

echo; echo "== DONE: public header-video link for the template:"
echo "$URL"
echo "(rollback by hand: rm -f $T/$NAME && rmdir $T)"
