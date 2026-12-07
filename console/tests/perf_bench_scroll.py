# -*- coding: utf-8 -*-
"""Scroll / interaction smoothness of the console on THIS PC (no GPU driver = software rendering, like the owner's browser).
Starts the console on a temp DB with seeded data, then for each CSS variant measures frame intervals while scrolling up and down for a few seconds
(requestAnimationFrame deltas) and the click-to-paint time of a calendar day. Variants are injected as extra CSS, nothing is edited.
Run:  SERVER_PY=<system python> C:/ivtools/venv/Scripts/python.exe console/tests/perf_bench_scroll.py <variants or all> <home,leads,campaigns>   (names, not paths; unittest does not collect it)
Since 28 Oct 2026 the stylesheet has no blur at all: "base" is the shipped CSS (about 50-60 fps here), "no_backdrop" etc. only inject extra CSS for experiments. The OLD blurred look measured 6 fps on the Overview, 17 on Leads (software rendering)."""
import json
import os
import statistics
import subprocess
import sys
import tempfile
import time
import urllib.request
from datetime import datetime, timedelta, timezone
from pathlib import Path

REPO = Path(r"C:\Users\Administrator\Desktop\AISales_agent_team")
PORT = 5073
KEY = "k" * 40
PASSWORD = "preview-pass-12345"
BASE = "http://127.0.0.1:%d" % PORT
IST = timezone(timedelta(minutes=330))
tmp = tempfile.mkdtemp(prefix="console_perf_")
env = dict(os.environ, CONSOLE_DATA_DIR=tmp, CONSOLE_PASSWORD=PASSWORD, CONSOLE_API_KEY=KEY, CONSOLE_INSECURE_COOKIES="1", CONSOLE_PORT=str(PORT), CONSOLE_AUTOSTART="1")
srv = subprocess.Popen([os.environ.get("SERVER_PY") or sys.executable, str(REPO / "console" / "app.py")], env=env, cwd=str(REPO / "console"), stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)

VARIANTS = {
    "base": "",
    "no_backdrop": ".glass, .glass-soft, .topbar { -webkit-backdrop-filter: none !important; backdrop-filter: none !important; }",
    "no_blob_blur": (".aurora i { filter: none !important; }"
                     ".aurora i:nth-child(1) { background: radial-gradient(closest-side, var(--blob-1), transparent) !important; }"
                     ".aurora i:nth-child(2) { background: radial-gradient(closest-side, var(--blob-2), transparent) !important; }"
                     ".aurora i:nth-child(3) { background: radial-gradient(closest-side, var(--blob-3), transparent) !important; }"),
    "no_aurora": ".aurora i { display: none !important; }",
    "no_shadow": ".glass, .kpi, .clay, .tile { box-shadow: none !important; }",
}
VARIANTS["lite"] = VARIANTS["no_backdrop"] + VARIANTS["no_blob_blur"]
VARIANTS["lite_noshadow"] = VARIANTS["lite"] + VARIANTS["no_shadow"]

GLOW = ("radial-gradient(closest-side, color-mix(in srgb, var(--c) 100%, transparent) 0%, color-mix(in srgb, var(--c) 72%, transparent) 35%, "
        "color-mix(in srgb, var(--c) 30%, transparent) 68%, transparent 100%)")
VARIANTS["final"] = (
    ".glass, .glass-soft { -webkit-backdrop-filter: none !important; backdrop-filter: none !important; }"
    ".topbar { -webkit-backdrop-filter: none !important; backdrop-filter: none !important; background: color-mix(in srgb, var(--bg) 92%, transparent) !important; }"
    ".aurora i { filter: none !important; border-radius: 0 !important; }"
    ".aurora i:nth-child(1) { --c: var(--blob-1); width: 62vw !important; height: 62vw !important; left: -20vw !important; top: -24vw !important; background: " + GLOW + " !important; }"
    ".aurora i:nth-child(2) { --c: var(--blob-2); width: 51vw !important; height: 51vw !important; right: -16.6vw !important; top: calc(6vh - 6.6vw) !important; background: " + GLOW + " !important; }"
    ".aurora i:nth-child(3) { --c: var(--blob-3); width: 46vw !important; height: 46vw !important; left: 22vw !important; bottom: -26vw !important; background: " + GLOW + " !important; }")
VARIANTS["final_shadow"] = VARIANTS["final"] + (".kpi { box-shadow: inset 0 1px 0 rgba(255,255,255,.35), 0 10px 24px rgba(0,0,0,.26) !important; }"
                                              ".glass { box-shadow: inset 0 1px 0 rgba(255,255,255,.07), 0 8px 24px rgba(0,0,0,.24) !important; }")


def post(body):
    req = urllib.request.Request(BASE + "/v1/entries", data=json.dumps(body).encode(), method="POST", headers={"Authorization": "Bearer " + KEY, "Content-Type": "application/json"})
    urllib.request.urlopen(req, timeout=10).read()


def at(day, hh=11, mm=0):
    return datetime.strptime(day, "%Y-%m-%d").replace(hour=hh, minute=mm, tzinfo=IST).astimezone(timezone.utc).isoformat(timespec="seconds")


SCROLL_JS = """
(ms) => new Promise((resolve) => {
  const maxY = Math.max(0, document.documentElement.scrollHeight - innerHeight);
  const deltas = []; let last = performance.now(); const start = last; let dir = 1, y = 0;
  function frame(t) {
    deltas.push(t - last); last = t;
    y += dir * 45;
    if (y >= maxY) { y = maxY; dir = -1; } else if (y <= 0) { y = 0; dir = 1; }
    window.scrollTo(0, y);
    if (t - start < ms) requestAnimationFrame(frame); else resolve({ deltas, maxY });
  }
  requestAnimationFrame(frame);
})
"""
CLICK_JS = """
(day) => new Promise((resolve) => {
  const b = document.querySelector('.lc-day[data-day="' + day + '"]');
  if (!b) { resolve(null); return; }
  const t0 = performance.now();
  b.click();
  requestAnimationFrame(() => requestAnimationFrame(() => resolve(performance.now() - t0)));
})
"""


def stats(deltas):
    d = sorted(deltas[3:])                      # the first frames are warm-up
    n = len(d)
    mean = sum(d) / n
    p95 = d[int(n * 0.95) - 1]
    return {"frames": n, "fps": round(1000.0 / mean, 1), "mean": round(mean, 1), "p95": round(p95, 1), "max": round(d[-1], 1), "slow_pct": round(100.0 * sum(1 for x in d if x > 33.4) / n)}


try:
    for _ in range(60):
        try:
            urllib.request.urlopen(BASE + "/v1/health", timeout=1)
            break
        except Exception:
            time.sleep(0.25)
    per_day = {"2026-09-29": 1, "2026-09-30": 1, "2026-10-15": 8, "2026-10-16": 2, "2026-10-19": 12, "2026-10-22": 4, "2026-10-26": 1, "2026-10-27": 4}
    for day, n in per_day.items():
        for i in range(1, n + 1):
            post({"type": "lead", "data": {"name": "Lead %s-%d" % (day[5:], i), "city": ["Ahmedabad", "Surat", "Rajkot", "Vadodara"][i % 4], "researched": day, "grade": "ABC"[i % 3],
                                           "status": "contacted" if i % 2 else "researched", "contacted": bool(i % 2), "campaign": "AI automation - Gujarat real estate"}})
    post({"type": "campaign", "key": "c1", "data": {"name": "AI automation - Gujarat real estate", "status": "active", "leads": 33, "sent": 20, "replies": 2}})
    for i in range(1, 6):
        post({"type": "activity", "key": "a%d" % i, "created_at": at("2026-10-27", 11, i), "data": {"kind": "whatsapp_sent", "lead": "Lead 10-27-%d" % i, "text": "Lead 10-27-%d: sent" % i}})
    post({"type": "heartbeat", "key": "agent", "data": {"state": "ok"}})

    want_variants = (sys.argv[1].split(",") if len(sys.argv) > 1 and sys.argv[1] != "all" else list(VARIANTS))
    PAGE_PATHS = {"home": "/", "leads": "/leads", "campaigns": "/campaigns"}
    want_pages = [PAGE_PATHS[x] for x in (sys.argv[2].split(",") if len(sys.argv) > 2 else ["home", "leads"])]
    theme = os.environ.get("THEME", "dark")
    from playwright.sync_api import sync_playwright
    with sync_playwright() as p:
        b = p.chromium.launch()
        probe = b.new_page()
        print("browser:", b.version, "| webgl renderer:", probe.evaluate("(() => { const c = document.createElement('canvas'); const g = c.getContext('webgl'); if (!g) return 'no webgl'; const e = g.getExtension('WEBGL_debug_renderer_info'); return e ? g.getParameter(e.UNMASKED_RENDERER_WEBGL) : 'n/a'; })()"))
        probe.close()
        print("%-15s %-9s %6s %6s %6s %6s %6s %8s" % ("variant", "page", "fps", "mean", "p95", "max", "slow%", "click ms"))
        for name in want_variants:
            css = VARIANTS[name]
            for path in want_pages:
                ctx = b.new_context(viewport={"width": 1920, "height": 1080}, color_scheme=theme, bypass_csp=True)
                ctx.add_init_script("try{localStorage.setItem('console-theme','%s')}catch(e){}" % theme)
                pg = ctx.new_page()
                pg.goto(BASE + "/login")
                pg.fill("input[name=password]", PASSWORD)
                pg.click("button[type=submit]")
                pg.wait_for_load_state("networkidle")
                pg.goto(BASE + path)
                pg.wait_for_load_state("networkidle")
                if css:
                    pg.add_style_tag(content=css)
                pg.wait_for_timeout(700)
                if os.environ.get("SHOT_DIR"):
                    Path(os.environ["SHOT_DIR"]).mkdir(parents=True, exist_ok=True)
                    pg.screenshot(path=os.path.join(os.environ["SHOT_DIR"], "%s_%s_%s.png" % (theme, name, path.strip("/") or "home")))
                res = pg.evaluate(SCROLL_JS, 4000)
                s = stats(res["deltas"])
                click = None
                if path == "/":
                    pg.evaluate("window.scrollTo(0, 0)")
                    pg.wait_for_timeout(300)
                    times = [pg.evaluate(CLICK_JS, d) for d in ("2026-10-15", "2026-10-19", "2026-10-27", "2026-10-22", "2026-10-16")]
                    times = [t for t in times if t is not None]
                    click = round(statistics.median(times), 1) if times else None
                print("%-15s %-9s %6s %6s %6s %6s %6s %8s" % (name, path, s["fps"], s["mean"], s["p95"], s["max"], s["slow_pct"], click if click is not None else "-"))
                ctx.close()
        b.close()
finally:
    srv.terminate()
