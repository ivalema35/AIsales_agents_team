# -*- coding: utf-8 -*-
"""Real-browser check of the Overview: order of the tiles, and the KPI cards following the day picked in the calendar.
Starts the console on a temp DB (system python = Flask), seeds leads + activities on known days, drives it with Playwright (ivtools venv), prints PASS/FAIL, saves screenshots.
Run:  SERVER_PY=<system python> C:/ivtools/venv/Scripts/python.exe console/tests/browser_check_overview.py <out dir>   (unittest does not collect it: the name does not start with test)"""
import json
import os
import subprocess
import sys
import tempfile
import time
import urllib.request
from datetime import datetime, timedelta, timezone
from pathlib import Path

REPO = Path(r"C:\Users\Administrator\Desktop\AISales_agent_team")
OUT = Path(sys.argv[1]) if len(sys.argv) > 1 else Path(tempfile.mkdtemp(prefix="lc_shots_"))
OUT.mkdir(parents=True, exist_ok=True)
PORT = 5072
KEY = "k" * 40
PASSWORD = "preview-pass-12345"
BASE = "http://127.0.0.1:%d" % PORT
IST = timezone(timedelta(minutes=330))
tmp = tempfile.mkdtemp(prefix="console_lcverify_")
env = dict(os.environ, CONSOLE_DATA_DIR=tmp, CONSOLE_PASSWORD=PASSWORD, CONSOLE_API_KEY=KEY, CONSOLE_INSECURE_COOKIES="1", CONSOLE_PORT=str(PORT), CONSOLE_AUTOSTART="1")
srv = subprocess.Popen([os.environ.get("SERVER_PY") or sys.executable, str(REPO / "console" / "app.py")], env=env, cwd=str(REPO / "console"), stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
results = []


def check(name, ok, detail=""):
    results.append((name, bool(ok)))
    print(("PASS " if ok else "FAIL ") + name + ((" -> " + str(detail)) if (detail != "" and not ok) else ""))


def post(body):
    req = urllib.request.Request(BASE + "/v1/entries", data=json.dumps(body).encode(), method="POST", headers={"Authorization": "Bearer " + KEY, "Content-Type": "application/json"})
    urllib.request.urlopen(req, timeout=10).read()


def at(day, hh=11, mm=0):
    d = datetime.strptime(day, "%Y-%m-%d").replace(hour=hh, minute=mm, tzinfo=IST)
    return d.astimezone(timezone.utc).isoformat(timespec="seconds")


try:
    for _ in range(60):
        try:
            urllib.request.urlopen(BASE + "/v1/health", timeout=1)
            break
        except Exception:
            time.sleep(0.25)

    per_day = {"2026-09-29": 1, "2026-09-30": 1, "2026-10-15": 8, "2026-10-16": 2, "2026-10-19": 12, "2026-10-22": 4, "2026-10-26": 1, "2026-10-27": 4}
    RE = "AI automation - Gujarat real estate"
    for day, n in per_day.items():
        for i in range(1, n + 1):
            post({"type": "lead", "data": {"name": "Lead %s-%d" % (day[5:], i), "city": ["Ahmedabad", "Surat", "Rajkot", "Vadodara"][i % 4], "researched": day, "grade": "ABC"[i % 3],
                                           "status": "contacted" if i % 2 else "researched", "contacted": bool(i % 2), "campaign": RE}})
    post({"type": "campaign", "key": "c1", "data": {"name": RE, "status": "active"}})
    act = lambda key, when, kind, lead: post({"type": "activity", "key": key, "created_at": when, "data": {"kind": kind, "lead": lead, "text": "%s: %s" % (lead, kind)}})
    for i in range(1, 6):
        act("a15-%d" % i, at("2026-10-15", 11, i), "whatsapp_sent", "Lead 10-15-%d" % i)
    act("r15", at("2026-10-15", 15), "lead_reply", "Lead 10-15-1")
    for i in range(1, 4):
        act("e19-%d" % i, at("2026-10-19", 11, i), "email_sent", "Lead 10-19-%d" % i)
        act("w19-%d" % i, at("2026-10-19", 12, i), "whatsapp_sent", "Lead 10-19-%d" % i)
    act("p19", at("2026-10-19", 18), "page_opened", "Lead 10-19-1")
    for i in range(1, 5):
        act("w27-%d" % i, at("2026-10-27", 11, i), "whatsapp_sent", "Lead 10-27-%d" % i)
    act("r27", at("2026-10-27", 16), "lead_reply", "Lead 10-27-2")
    act("v27", at("2026-10-27", 17), "video_played", "Lead 10-27-3")
    act("today1", (datetime.now(timezone.utc) - timedelta(minutes=2)).isoformat(timespec="seconds"), "whatsapp_sent", "Lead 10-27-1")
    post({"type": "heartbeat", "key": "agent", "data": {"state": "ok"}})

    from playwright.sync_api import sync_playwright
    with sync_playwright() as p:
        b = p.chromium.launch()
        errs = []

        def new_page(w, h, theme="dark", dsf=1):
            ctx = b.new_context(viewport={"width": w, "height": h}, device_scale_factor=dsf, color_scheme=theme)
            ctx.add_init_script("try{localStorage.setItem('console-theme','%s')}catch(e){}" % theme)
            pg = ctx.new_page()
            pg.on("console", lambda m: errs.append(m.type + ": " + m.text) if m.type in ("error", "warning") else None)
            pg.on("pageerror", lambda e: errs.append("pageerror: " + str(e)))
            pg.goto(BASE + "/login")
            pg.fill("input[name=password]", PASSWORD)
            pg.click("button[type=submit]")
            pg.wait_for_load_state("networkidle")
            return pg

        def kpis(pg):
            return [pg.inner_text('[data-kpi="%d"] .kpi-value' % i).strip() for i in range(4)]

        def subs(pg):
            return [pg.inner_text('[data-kpi="%d"] [data-kpi-sub]' % i).strip() for i in range(4)]

        today = datetime.now(IST).date().isoformat()
        pg = new_page(1440, 1000)

        # ---- A. opening state (period = Today)
        pg.goto(BASE + "/")
        pg.wait_for_selector(".lc-day")
        box = lambda sel: pg.locator(sel).first.bounding_box()
        k0, kN, cal, hero, lim, pipe = box('[data-kpi="0"]'), box('[data-kpi="3"]'), box(".leadcal"), box(".hero"), box(".limits"), box(".pipeline")
        check("order: KPI cards on top, calendar under them", k0["y"] < cal["y"] and kN["y"] + kN["height"] <= cal["y"] + 1, (k0, cal))
        check("order: Good morning tile under the calendar", hero["y"] >= cal["y"] + cal["height"] - 1, (hero, cal))
        check("order: Limits tile beside the Good morning tile", abs(lim["y"] - hero["y"]) < 3 and lim["x"] > hero["x"], (lim, hero))
        check("order: Pipeline is last", pipe["y"] >= hero["y"] + hero["height"] - 1 and pipe["y"] >= lim["y"] + lim["height"] - 1, (pipe, hero))
        check("opening: Today is the picked day", pg.get_attribute(".lc-day.is-sel", "data-day") == today)
        check("opening: KPI = server numbers for today (0, 1, 0, 0)", kpis(pg) == ["0", "1", "0", "0"], kpis(pg))
        check("opening: note says today", "Showing today" in pg.inner_text("#period-note"), pg.inner_text("#period-note"))
        check("opening: the Today tab is highlighted", pg.get_attribute(".period-bar .seg a:first-child", "aria-current") == "true")
        check("opening: empty panel offers the latest leads", "Show the latest leads (27 Oct, 4 leads)" in pg.inner_text(".lc-panel"), pg.inner_text(".lc-panel"))
        pg.screenshot(path=str(OUT / "dark_01_open_today.png"), full_page=True)

        # ---- B. pick 27 Oct
        pg.click('.lc-day[data-day="2026-10-27"]')
        pg.wait_for_timeout(250)
        check("pick 27 Oct: KPI = 4, 4, 1, 1", kpis(pg) == ["4", "4", "1", "1"], kpis(pg))
        check("pick 27 Oct: sub-lines", subs(pg)[1] == "4 messages: 0 email, 4 WhatsApp" and subs(pg)[2] == "25% reply rate", subs(pg))
        note = pg.inner_text("#period-note")
        check("pick 27 Oct: note names the day and offers Back", "Tuesday, 27 October" in note and "Back to today" in note, note)
        check("pick 27 Oct: no period tab is highlighted", pg.locator(".period-bar .seg a[aria-current]").count() == 0)
        check("pick 27 Oct: address carries the day", pg.evaluate("location.hash") == "#day=2026-10-27")
        check("pick 27 Oct: panel lists the 4 leads", pg.locator(".lc-list li").count() == 4 and "27 October 2026" in pg.inner_text(".lc-daytitle"))
        pg.screenshot(path=str(OUT / "dark_02_pick_27oct.png"), full_page=True)

        # ---- C. Back to today
        pg.click("#period-note .link-btn")
        pg.wait_for_timeout(250)
        check("back: KPI = today again", kpis(pg) == ["0", "1", "0", "0"], kpis(pg))
        check("back: Today tab highlighted again and the hash is gone", pg.get_attribute(".period-bar .seg a:first-child", "aria-current") == "true" and pg.evaluate("location.hash") == "", pg.evaluate("location.hash"))
        check("back: picked day is today", pg.get_attribute(".lc-day.is-sel", "data-day") == today)

        # ---- D. a day with nothing at all
        pg.click('.lc-day[data-day="2026-10-20"]')
        pg.wait_for_timeout(200)
        check("empty day: KPI zeros + 'on this day' words", kpis(pg) == ["0", "0", "0", "0"] and subs(pg)[1] == "nothing sent on this day", (kpis(pg), subs(pg)))
        pg.click('.lc-day[data-day="2026-10-19"]')
        pg.wait_for_timeout(200)
        check("pick 19 Oct: KPI = 12, 3, 0, 1 (3 leads got email + WhatsApp, 1 opened)", kpis(pg) == ["12", "3", "0", "1"], kpis(pg))
        check("pick 19 Oct: 6 messages", subs(pg)[1] == "6 messages: 3 email, 3 WhatsApp", subs(pg))
        pg.click('.lc-day[data-day="2026-10-15"]')
        pg.wait_for_timeout(200)
        check("pick 15 Oct: KPI = 8, 5, 1, 0", kpis(pg) == ["8", "5", "1", "0"], kpis(pg))

        # ---- E. keyboard: arrow keys move the picked day and the numbers follow
        pg.focus('.lc-day.is-sel')
        pg.keyboard.press("ArrowRight")
        pg.wait_for_timeout(200)
        check("keyboard: ArrowRight picks 16 Oct and the KPI follow (2 leads)", pg.get_attribute(".lc-day.is-sel", "data-day") == "2026-10-16" and kpis(pg)[0] == "2", kpis(pg))
        pg.click(".lc-today")
        pg.wait_for_timeout(200)
        check("Today button: back on today's numbers", kpis(pg) == ["0", "1", "0", "0"], kpis(pg))

        # ---- F. a range page (7 days): the panel lists the range, KPI = the range until a day is picked
        pg.goto(BASE + "/?range=7d")
        pg.wait_for_selector(".lc-day")
        check("7d: no day is picked and the panel lists the range", pg.locator(".lc-day.is-sel").count() == 0 and "The last 7 days" in pg.inner_text(".lc-daytitle"), pg.inner_text(".lc-panel")[:80])
        check("7d: panel has 9 leads (4 + 1 + 4)", pg.locator(".lc-list li").count() == 9, pg.locator(".lc-list li").count())
        check("7d: list is newest day first", pg.locator(".lc-list li small").first.inner_text().startswith("27 Oct"), pg.locator(".lc-list li small").first.inner_text())
        range_kpi = kpis(pg)
        check("7d: KPI = the range (9 found, 4 outreached)", range_kpi[0] == "9" and range_kpi[1] == "4", range_kpi)
        pg.screenshot(path=str(OUT / "dark_03_range_7d.png"), full_page=True)
        pg.click('.lc-day[data-day="2026-10-27"]')
        pg.wait_for_timeout(250)
        check("7d then pick 27 Oct: KPI = that day", kpis(pg) == ["4", "4", "1", "1"], kpis(pg))
        check("7d then pick: note offers 'Back to the last 7 days'", "Back to the last 7 days" in pg.inner_text("#period-note"), pg.inner_text("#period-note"))
        pg.click("#period-note .link-btn")
        pg.wait_for_timeout(250)
        check("7d back: KPI = the range again and the list is back", kpis(pg) == range_kpi and pg.locator(".lc-day.is-sel").count() == 0 and pg.locator(".lc-list li").count() == 9, (kpis(pg), range_kpi))
        check("7d back: the 7 days tab is highlighted again", pg.locator(".period-bar .seg a[aria-current]").inner_text().strip() == "7 days")

        # ---- G. direct link to a day, and a period tab after picking a day
        pg.goto(BASE + "/#day=2026-10-15")
        pg.wait_for_selector(".lc-day")
        check("direct link #day=15 Oct: KPI = 8, 5, 1, 0 and October is shown", kpis(pg) == ["8", "5", "1", "0"] and "October 2026" in pg.inner_text(".lc-title"), kpis(pg))
        pg.click(".period-bar .seg a:nth-child(4)")        # All data
        pg.wait_for_selector(".lc-day")
        check("All data tab after a pick: reload, KPI = all, no day picked", pg.locator(".lc-day.is-sel").count() == 0 and kpis(pg)[0] == "33", kpis(pg))
        check("All data: list shows all 33 leads", pg.locator(".lc-list li").count() == 33, pg.locator(".lc-list li").count())

        # ---- H. custom single day behaves like a picked day
        pg.goto(BASE + "/?range=custom&from=2026-10-27&to=2026-10-27")
        pg.wait_for_selector(".lc-day")
        check("custom one day: that day is picked and KPI match", pg.get_attribute(".lc-day.is-sel", "data-day") == "2026-10-27" and kpis(pg) == ["4", "4", "1", "1"], kpis(pg))
        pg.screenshot(path=str(OUT / "dark_04_custom_one_day.png"))

        # ---- G2. a #day link opened while the page is already showing (same document): the page follows it
        pg.goto(BASE + "/")
        pg.wait_for_selector(".lc-day")
        pg.evaluate("location.hash = '#day=2026-10-19'")
        pg.wait_for_timeout(300)
        check("hashchange: pasting #day=19 Oct on the open page picks it and the KPI follow", pg.get_attribute(".lc-day.is-sel", "data-day") == "2026-10-19" and kpis(pg) == ["12", "3", "0", "1"], kpis(pg))

        # ---- I. light theme + mobile
        pl = new_page(1440, 1000, theme="light")
        pl.goto(BASE + "/#day=2026-10-27")
        pl.wait_for_selector(".lc-day")
        pl.wait_for_timeout(300)
        pl.screenshot(path=str(OUT / "light_01_pick_27oct.png"), full_page=True)
        pm = new_page(390, 844, theme="dark", dsf=2)
        pm.goto(BASE + "/#day=2026-10-27")
        pm.wait_for_selector(".lc-day")
        pm.wait_for_timeout(300)
        pm.screenshot(path=str(OUT / "mobile_01_pick_27oct.png"), full_page=True)
        no_scroll = pm.evaluate("document.documentElement.scrollWidth <= document.documentElement.clientWidth + 1")
        check("mobile: no sideways scroll", no_scroll, pm.evaluate("[document.documentElement.scrollWidth, document.documentElement.clientWidth]"))
        pm.goto(BASE + "/")
        pm.wait_for_selector(".lc-day")
        pm.screenshot(path=str(OUT / "mobile_02_open_today.png"), full_page=True)

        check("no console errors / CSP warnings", not errs, errs[:5])
        b.close()
    bad = [n for n, ok in results if not ok]
    print("\n%d checks, %d failed" % (len(results), len(bad)))
    print("shots:", OUT)
finally:
    srv.terminate()
