# -*- coding: utf-8 -*-
"""Tests for the Agent Console (console/app.py).   Run from the repo root:  python -m unittest discover console/tests -v
Offline, each test class gets its own temporary data folder."""
import json
import os
import re
import shutil
import sys
import tempfile
import unittest
from pathlib import Path

CONSOLE = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(CONSOLE))
os.environ["CONSOLE_AUTOSTART"] = "0"          # importing app.py must not create an app / data folder by itself
import app as console_app  # noqa: E402

PASSWORD = "correct horse battery staple"
KEY = "k" * 40


class ConsoleCase(unittest.TestCase):
    def setUp(self):
        self.dir = Path(tempfile.mkdtemp(prefix="console_"))
        os.environ.update(CONSOLE_DATA_DIR=str(self.dir), CONSOLE_PASSWORD=PASSWORD, CONSOLE_API_KEY=KEY, CONSOLE_INSECURE_COOKIES="1")
        os.environ.pop("CONSOLE_SECRET_KEY", None)
        self.app = console_app.create_app()
        self.client = self.app.test_client()

    def tearDown(self):
        shutil.rmtree(self.dir, ignore_errors=True)

    # ---- helpers
    def login(self, client=None, password=PASSWORD):
        c = client or self.client
        page = c.get("/login").get_data(as_text=True)
        token = re.search(r'name="csrf" value="([^"]+)"', page).group(1)
        return c.post("/login", data={"password": password, "csrf": token})

    def api(self, method, path, body=None, key=KEY):
        headers = {"Authorization": "Bearer " + key} if key else {}
        return getattr(self.client, method)(path, json=body, headers=headers)

    def add(self, etype, data, key=None, tags=None):
        body = {"type": etype, "data": data}
        if key:
            body["key"] = key
        if tags:
            body["tags"] = tags
        r = self.api("post", "/v1/entries", body)
        self.assertIn(r.status_code, (200, 201), r.get_data(as_text=True))
        return r.get_json()

    def html(self, path):
        self.login()
        r = self.client.get(path)
        self.assertEqual(r.status_code, 200)
        return r.get_data(as_text=True)


class TestLogin(ConsoleCase):
    def test_pages_need_a_login(self):
        for path in ("/", "/products", "/campaigns"):
            r = self.client.get(path)
            self.assertEqual(r.status_code, 302)
            self.assertIn("/login", r.headers["Location"])

    def test_right_password_opens_the_dashboard_and_wrong_one_does_not(self):
        self.assertEqual(self.login(password="nope").status_code, 401)
        self.assertEqual(self.client.get("/").status_code, 302)
        self.assertEqual(self.login().status_code, 302)
        self.assertEqual(self.client.get("/").status_code, 200)

    def test_login_without_the_form_token_is_refused(self):
        self.client.get("/login")
        self.assertEqual(self.client.post("/login", data={"password": PASSWORD}).status_code, 401)

    def test_too_many_wrong_passwords_lock_the_door_for_a_while(self):
        for _ in range(5):
            self.assertEqual(self.login(password="x").status_code, 401)
        self.assertEqual(self.login().status_code, 429, "even the right password must wait")

    def test_no_password_on_the_server_means_nobody_can_log_in(self):
        os.environ["CONSOLE_PASSWORD"] = ""
        c = console_app.create_app().test_client()
        page = c.get("/login").get_data(as_text=True)
        self.assertIn("not set up", page)
        self.assertEqual(c.post("/login", data={"password": ""}).status_code, 401)

    def test_open_redirect_is_not_possible(self):
        page = self.client.get("/login?next=//evil.example").get_data(as_text=True)
        token = re.search(r'name="csrf" value="([^"]+)"', page).group(1)
        r = self.client.post("/login?next=//evil.example", data={"password": PASSWORD, "csrf": token})
        self.assertEqual(r.headers["Location"], "/")

    def test_logout_closes_the_session(self):
        self.login()
        self.client.post("/logout")
        self.assertEqual(self.client.get("/").status_code, 302)

    def test_pages_are_hardened(self):
        r = self.client.get("/login")
        csp = r.headers["Content-Security-Policy"]
        self.assertNotIn("unsafe-inline", csp)
        self.assertIn("frame-ancestors 'none'", csp)
        self.assertEqual(r.headers["X-Content-Type-Options"], "nosniff")
        self.assertEqual(r.headers["Cache-Control"], "no-store")


class TestApi(ConsoleCase):
    def test_health_is_open_everything_else_needs_the_key(self):
        self.assertEqual(self.client.get("/v1/health").status_code, 200)
        self.assertEqual(self.api("get", "/v1/entries", key=None).status_code, 401)
        self.assertEqual(self.api("get", "/v1/entries", key="wrong" * 8).status_code, 401)
        self.assertEqual(self.api("get", "/v1/entries").status_code, 200)

    def test_a_short_server_key_switches_the_api_off(self):
        os.environ["CONSOLE_API_KEY"] = "short"
        c = console_app.create_app().test_client()
        self.assertEqual(c.get("/v1/entries", headers={"Authorization": "Bearer short"}).status_code, 503)

    def test_create_upsert_patch_and_soft_delete(self):
        first = self.add("campaign", {"name": "Surat RE", "status": "draft"}, key="surat-re")
        again = self.add("campaign", {"name": "Surat RE", "status": "active", "leads": 3}, key="surat-re")
        self.assertEqual(first["id"], again["id"], "the same type+key must update, not duplicate")
        self.assertEqual(again["data"], {"name": "Surat RE", "status": "active", "leads": 3})
        r = self.api("patch", "/v1/entries/%d" % first["id"], {"data": {"sent": 5}})
        self.assertEqual(r.get_json()["data"], {"name": "Surat RE", "status": "active", "leads": 3, "sent": 5}, "PATCH merges")
        self.assertEqual(self.api("delete", "/v1/entries/%d" % first["id"]).status_code, 200)
        self.assertEqual(self.api("get", "/v1/entries/%d" % first["id"]).status_code, 404)
        self.assertEqual(self.api("get", "/v1/entries?type=campaign").get_json()["items"], [])
        import sqlite3
        con = sqlite3.connect(str(self.dir / "console.db"))
        self.assertEqual(con.execute("SELECT count(*) FROM entries WHERE id=? AND deleted_at IS NOT NULL", (first["id"],)).fetchone()[0], 1, "soft delete only")
        self.assertGreaterEqual(con.execute("SELECT count(*) FROM audit").fetchone()[0], 4)

    def test_a_deleted_key_can_be_used_again(self):
        a = self.add("campaign", {"name": "one"}, key="k1")
        self.api("delete", "/v1/entries/%d" % a["id"])
        b = self.add("campaign", {"name": "two"}, key="k1")
        self.assertNotEqual(a["id"], b["id"])

    def test_list_filters(self):
        self.add("lead", {"name": "A"}, tags=["hot"])
        self.add("lead", {"name": "B"}, tags=["cold"])
        self.add("note", {"text": "x"})
        self.assertEqual(len(self.api("get", "/v1/entries?type=lead").get_json()["items"]), 2)
        self.assertEqual([i["data"]["name"] for i in self.api("get", "/v1/entries?type=lead&tag=hot").get_json()["items"]], ["A"])

    def test_bad_requests_are_refused(self):
        bad = [{"type": "Bad Type", "data": {}}, {"type": "x", "data": {}}, {"type": "lead", "data": []}, {"type": "lead", "data": {"a": "x" * 70000}},
               {"type": "lead", "data": {}, "tags": "hot"}, {"type": "lead", "data": {}, "tags": ["t"] * 21}, {"type": "lead", "key": "", "data": {}}, ["not", "an", "object"]]
        for body in bad:
            self.assertEqual(self.api("post", "/v1/entries", body).status_code, 400, body if not isinstance(body, dict) else list(body))


class TestPages(ConsoleCase):
    def test_overview_numbers_come_from_the_entries(self):
        self.add("campaign", {"name": "A", "status": "active"}, key="a")
        self.add("campaign", {"name": "B", "status": "paused"}, key="b")
        for i in range(3):
            self.add("lead", {"name": "L%d" % i})
        self.add("activity", {"text": "Sent email", "kind": "email_sent"})
        self.add("activity", {"text": "Sent WhatsApp", "kind": "wa_sent"})
        self.add("activity", {"text": "Lead replied", "kind": "reply"})
        page = self.html("/")
        self.assertIn("1 active campaign of 2", page)
        self.assertIn("3 in total", page)
        self.assertIn("50% reply rate", page)

    def test_overview_is_friendly_when_there_is_no_data(self):
        page = self.html("/")
        for text in ("Leads found, day by day", "No leads in the pipeline yet", "none yet", "Waiting for the agent"):
            self.assertIn(text, page)

    def test_the_agent_heartbeat_decides_online_or_not(self):
        self.add("heartbeat", {"state": "ok"}, key="agent")
        self.assertIn("Agent online", self.html("/"))

    def test_meters(self):
        # 28 Oct 2026: the 'Needs your attention' panel was removed from the Overview at the owner's request; the meters stay
        self.add("approval", {"title": "Send email to Acme", "status": "pending"})
        self.add("metric", {"label": "Video credits", "used": 90, "cap": 100, "unit": "credits"}, key="kie_credits")
        page = self.html("/")
        self.assertNotIn("Send email to Acme", page)
        self.assertRegex(page, r'<progress class="bar warn" max="100" value="90"')

    def products(self):
        return self.api("get", "/v1/entries?type=product").get_json()["items"]

    def test_products_page_shows_the_seeded_services_and_counts(self):
        self.add("campaign", {"name": "C", "product": "AI automation", "status": "active"}, key="c")
        self.add("lead", {"name": "L", "product": "AI automation"})
        page = self.html("/products")
        self.assertEqual(page.count("product-card tone-"), 11)       # 9 original + UI/UX design + Web hosting
        for name in ("Booking / POS", "UI/UX design", "Web hosting"):
            self.assertIn(name, page)
        self.assertRegex(page, r'<strong class="num">1</strong> active campaign\b')
        self.assertIn('href="https://www.ivinfotech.com/best-web-hosting-services"', page)

    def test_seed_never_duplicates_or_resurrects(self):
        first = self.products()
        self.assertEqual(len(first), 11)
        self.assertEqual(len({p["key"] for p in first}), 11)
        console_app.create_app()                       # a restart / update must not add anything again
        self.assertEqual(len(self.products()), 11)
        gone = first[0]
        self.api("delete", "/v1/entries/%d" % gone["id"])
        console_app.create_app()                       # a product the agent removed must not come back
        self.assertEqual(len(self.products()), 10)

    def test_seed_fills_only_missing_fields_and_skips_same_name(self):
        # the agent rewrote this product with its own words and no link: the seed may add the link, never touch the words
        self.add("product", {"name": "Web hosting", "tagline": "My own words"}, key="web-hosting")
        console_app.create_app()
        again = {p["key"]: p for p in self.products()}["web-hosting"]
        self.assertEqual(again["data"]["tagline"], "My own words")
        self.assertEqual(again["data"]["url"], "https://www.ivinfotech.com/best-web-hosting-services")
        self.assertEqual(len(self.products()), 11)
        # the same product already added by the agent under a different key: the seed must not add a twin
        import sqlite3
        conn = sqlite3.connect(str(self.dir / "console.db"))
        conn.execute("DELETE FROM entries WHERE type='product' AND key='ui-ux-design'")      # as if the seed had never created it
        conn.commit()
        conn.close()
        self.add("product", {"name": "UI/UX Design", "tagline": "agent made"}, key="ux-by-agent")
        console_app.create_app()
        names = [p["data"]["name"].lower() for p in self.products()]
        self.assertEqual(names.count("ui/ux design"), 1)
        self.assertEqual(len(names), 11)

    def test_product_link_only_for_https(self):
        self.add("product", {"name": "Odd one", "url": "javascript:alert(1)"}, key="odd")
        page = self.html("/products")
        self.assertNotIn("javascript:alert", page)

    @unittest.skip("old design, replaced 2026-11-30: see test_redesign.py")
    def test_campaigns_empty_state_table_and_status_filter(self):
        self.assertIn("No campaigns yet", self.html("/campaigns"))
        self.add("campaign", {"name": "Active one", "status": "active", "product": "Websites", "segment": "Clinics, Surat", "budget_used": 5, "budget_cap": 100, "unit": "USD"}, key="a")
        self.add("campaign", {"name": "Paused one", "status": "paused"}, key="p")
        calendar_page = self.html("/campaigns")
        self.assertIn("No dates yet", calendar_page, "campaigns without a start date are listed beside the calendar")
        self.assertIn("Active one", calendar_page)
        page = self.html("/campaigns?view=list")
        self.assertIn("Active one", page)
        self.assertIn("Clinics, Surat", page)
        self.assertIn("5 of 100 USD", page)
        self.assertEqual(re.findall(r'data-label="(?:Leads|Sent|Replies)" class="r num">(\d+)<', page), ["0", "0", "0", "0", "0", "0"], "missing numbers show as 0, not blank")
        only_active = self.client.get("/campaigns?status=active").get_data(as_text=True)
        self.assertIn("Active one", only_active)
        self.assertNotIn("Paused one", only_active)
        self.assertIn("No done campaigns", self.client.get("/campaigns?status=done").get_data(as_text=True))

    def test_text_from_the_agent_is_escaped_everywhere(self):
        evil = "<script>alert(1)</script>"
        self.add("campaign", {"name": evil, "status": "active", "segment": evil}, key="x")
        self.add("activity", {"text": evil, "kind": "sent"})
        self.add("product", {"name": evil, "tagline": evil, "buyers": [evil]}, key="evil")
        for path in ("/", "/campaigns", "/products"):
            self.assertNotIn(evil, self.html(path), path)

    def test_pages_work_with_the_strict_csp_no_inline_scripts_or_styles(self):
        self.add("metric", {"label": "x", "used": 1, "cap": 10}, key="kie_credits")
        for path in ("/", "/campaigns", "/products"):
            page = self.html(path)
            self.assertNotRegex(page, r"<script(?![^>]*\bsrc=)", path)
            self.assertNotIn(' style="', page, path)
            self.assertNotRegex(page, r"\son\w+=", path)

    @unittest.skip("old design, replaced 2026-11-30: see test_redesign.py")
    def test_calendar_draws_dated_campaigns_milestones_and_planned_events(self):
        today = console_app.datetime.now(console_app.LOCAL_TZ).date()
        month_start = today.replace(day=1)
        self.add("campaign", {"name": "Surat launch", "status": "active", "start": month_start.isoformat(), "end": (month_start + console_app.timedelta(days=9)).isoformat(),
                              "milestones": [{"date": month_start.isoformat(), "label": "First batch"}]}, key="surat")
        self.add("event", {"title": "Send batch two", "date": month_start.isoformat(), "campaign": "Surat launch"})
        page = self.html("/campaigns")
        self.assertIn("Surat launch (active)", page)
        self.assertIn("Surat launch: First batch", page)
        self.assertIn("Send batch two", page)
        self.assertRegex(page, r'class="bar-ev gc\d gs\d gl\d active')
        self.assertIn('aria-current="date"', page)
        self.assertIn(today.strftime("%B %Y"), page)
        self.assertNotIn("No dates yet", page)

    @unittest.skip("old design, replaced 2026-11-30: see test_redesign.py")
    def test_calendar_month_navigation_survives_garbage(self):
        self.login()
        for q in ("m=2026-13", "m=abc", "m=1999-01", "m=2030-02", "m=2026-1"):
            self.assertEqual(self.client.get("/campaigns?" + q).status_code, 200, q)
        self.assertIn("February 2030", self.client.get("/campaigns?m=2030-02").get_data(as_text=True))

    @unittest.skip("old design, replaced 2026-11-30: see test_redesign.py")
    def test_the_view_switch_and_the_status_filter(self):
        self.add("campaign", {"name": "X", "status": "draft"}, key="x")
        self.login()
        listing = self.client.get("/campaigns?view=list").get_data(as_text=True)
        self.assertIn('class="table"', listing)
        self.assertNotIn('class="month"', listing)
        self.assertIn('class="month"', self.client.get("/campaigns").get_data(as_text=True))

    def test_overview_has_the_sparkline(self):
        self.add("activity", {"text": "Found leads", "kind": "lead_found"})
        page = self.html("/")
        self.assertRegex(page, r'<polyline class="spark-line" points="[\d., ]+"')
        self.assertIn("1</span> events in the last 14 days", page)

    def test_fonts_and_theme_script_are_served_and_allowed_by_the_csp(self):
        self.assertEqual(self.client.get("/static/fonts/inter.woff2").status_code, 200)
        self.assertEqual(self.client.get("/static/fonts/space-grotesk.woff2").status_code, 200)
        self.assertEqual(self.client.get("/static/theme.js").status_code, 200)
        self.assertIn("font-src 'self'", self.client.get("/login").headers["Content-Security-Policy"])

    def test_static_files_are_served(self):
        self.assertEqual(self.client.get("/static/app.css").status_code, 200)
        self.assertEqual(self.client.get("/static/app.js").status_code, 200)


if __name__ == "__main__":
    unittest.main()
