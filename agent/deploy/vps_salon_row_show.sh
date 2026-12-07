# Server par (vps_run.sh se): Leads LIST me salon rows par kya likha dikhta hai. Sirf padhta hai; page check ek COPY database par (copy baad me hat jaati hai).
set -e
D=/tmp/salonr_$$; mkdir -p $D
/opt/agent-console/venv/bin/python - <<PY
import sqlite3
src = sqlite3.connect("file:/opt/agent-console/data/console.db?mode=ro", uri=True); dst = sqlite3.connect("$D/console.db"); src.backup(dst); dst.close()
PY
cd /opt/agent-console/app
CONSOLE_DATA_DIR=$D CONSOLE_PASSWORD=copy-check-pass-1 CONSOLE_API_KEY=copy-check-api-key-0123456789abcd CONSOLE_INSECURE_COOKIES=1 CONSOLE_AUTOSTART=0 /opt/agent-console/venv/bin/python - <<'PY'
import html as H, re
import app as m
a = m.create_app(); c = a.test_client()
tok = re.search(r'name="csrf" value="([^"]+)"', c.get("/login").get_data(as_text=True)).group(1)
c.post("/login", data={"password": "copy-check-pass-1", "csrf": tok})
page = c.get("/leads").get_data(as_text=True)
for name in ("Priya Beauty Parlor", "Wonder Nails", "Tirth The Beauty"):
    i = page.find(name)
    if i < 0:
        print(name, "-> not on the first list page"); continue
    start = page.rfind("<li", 0, i); end = page.find("</li>", i)
    if start < 0 or end < 0:
        start, end = max(0, i - 200), i + 700
    row = page[start:end]
    titles = re.findall(r'title="((?:WhatsApp|Email)[^"]*)"', row)
    words = " | ".join(w.strip() for w in H.unescape(re.sub(r"<[^>]+>", "\n", row)).split("\n") if w.strip())
    print(name, "->", words[:220], "| ticks:", titles)
PY
rm -r "$D"
