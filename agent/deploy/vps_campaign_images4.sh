# Server par chalta hai (vps_run.sh se): WhatsApp image-header template ki salon-naam wali JPG files ko
#   https://www.ivinfotech.com/assets/campaign/<DIR>/<naam>.jpg   par public karta hai (Meta send ke waqt is link se image kheenchta hai).
# Sirf ek NAYA folder banata hai: app.py / templates / DB / gunicorn ko haath nahi, koi restart nahi. Koi purani file overwrite nahi hoti.
# Package ka sha256 hard-coded hai: koi aur package refuse. Fail par apne aap rollback.
#   bash agent/deploy/vps_run.sh agent/deploy/vps_campaign_images4.sh agent/state/salon_img_pkg4.tgz
set -uo pipefail
S=/var/www/ivinfotech
DIR=salon-img-v1-a139a3ca
PKG=/root/salon_img_pkg4.tgz
WANT_SHA=a139a3ca45e7848762e4e6a15522b22d5587ee823d310729b4f27f8fd5065e8b
FILES="charmi-bridal-studio-palanpur kj-makeover-salon-palanpur morli-beauty-care-palanpur orchid-palanpur richstar-the-family--palanpur sai-beauty-expert-palanpur shree-siddhi-beauty--palanpur the-real-look-salon-palanpur toral-bridal-studio-palanpur womans-salon-palanpur"
T="$S/assets/campaign/$DIR"

echo "== 1. package"
[ -f "$PKG" ] || { echo "upload missing: $PKG"; exit 1; }
[ "$(sha256sum "$PKG" | cut -d' ' -f1)" = "$WANT_SHA" ] || { echo "REFUSED: package sha256 differs"; exit 1; }
[ -d "$S/assets" ] || { echo "site assets folder missing (wrong server?)"; exit 1; }
[ -e "$T" ] && { echo "REFUSED: $T already exists (never overwrite)"; exit 1; }
W=$(mktemp -d /tmp/iv_salon_img.XXXXXX) || exit 1
tar xzf "$PKG" -C "$W" || { echo "untar failed"; exit 1; }
for f in $FILES; do
  [ -f "$W/$f.jpg" ] && [ "$(head -c 3 "$W/$f.jpg" | od -An -tx1 | tr -d ' \n')" = "ffd8ff" ] || { echo "REFUSED: $f.jpg missing or not a JPEG"; exit 1; }
done

rollback() {
  echo "!!! ROLLBACK: removing only the files this run added"
  for f in $FILES; do rm -f "$S/assets/campaign/salon-img-v1-a139a3ca/$f.jpg"; done
  rmdir "$S/assets/campaign/salon-img-v1-a139a3ca" 2>/dev/null
  exit 1
}

echo "== 2. copy into new folder $T"
mkdir -p "$S/assets/campaign" && mkdir "$T" || exit 1
for f in $FILES; do cp "$W/$f.jpg" "$T/$f.jpg" || rollback; done
OWN=$(stat -c %U:%G "$S/assets")
chown -R "$OWN" "$T" 2>/dev/null || echo "note: chown skipped"
chmod 755 "$T"; for f in $FILES; do chmod 644 "$T/$f.jpg"; done

echo "== 3. public check (what Meta will fetch)"
FAIL=0
for f in $FILES; do
  size=$(stat -c %s "$T/$f.jpg")
  r=$(curl -s -o /dev/null -w "%{http_code} %{content_type} %{size_download} %{num_redirects}" "https://www.ivinfotech.com/assets/campaign/$DIR/$f.jpg")
  echo "$f.jpg -> $r"
  [ "$r" = "200 image/jpeg $size 0" ] || FAIL=1
done
[ "$FAIL" = 0 ] || { echo "public check FAILED"; rollback; }
echo "== DONE: https://www.ivinfotech.com/assets/campaign/$DIR/<naam>.jpg"
