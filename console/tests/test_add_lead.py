# -*- coding: utf-8 -*-
"""Tests for the owner's "Add lead" form (route /leads/new, console/lead_form.py). Run from the repo root:  python -m unittest console/tests/test_add_lead.py -v"""
import re
import sys
import unittest
from datetime import datetime, timedelta, timezone
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from test_console import ConsoleCase  # noqa: E402
import lead_form as lf  # noqa: E402
import lead_calendar as lcal  # noqa: E402

IST = timezone(timedelta(minutes=330))


def ist_day(back=0):
    return (datetime.now(IST).date() - timedelta(days=back)).isoformat()


class TestHelpers(unittest.TestCase):
    def test_phone_shapes(self):
        for raw in ("98765 43210", "<PHONE>", "+91 98765 43210", "0<PHONE>", "<PHONE>", "98765-43210", "<PHONE>"):
            self.assertEqual(lf.normalise_phone(raw), ("+91 98765 43210", "<PHONE>"), raw)
        for bad in ("", "12345", "5876543210", "98765 4321", "abcdefghij", "9<PHONE>"):
            self.assertIsNone(lf.normalise_phone(bad)[0], bad)

    def test_link_shapes(self):
        self.assertEqual(lf.normalise_link(""), ("", ""))
        self.assertEqual(lf.normalise_link("@studio.name"), ("instagram", "https://www.instagram.com/studio.name/"))
        self.assertEqual(lf.normalise_link("studio.in"), ("website", "https://studio.in"))
        self.assertEqual(lf.normalise_link("https://www.instagram.com/x/")[0], "instagram")
        for evil in ("javascript:alert(1)", "data:text/html,<b>", "//evil.com", "https://a.com/x y"):
            self.assertIsNone(lf.normalise_link(evil)[0], evil)

    def test_grade_and_source_fall_back(self):
        values, errors, dup = lf.validate({"name": "A", "phone": "98765 43210", "city": "Surat", "grade": "Z", "source": "weird"}, [], [])
        self.assertEqual((errors, dup), ({}, None))
        self.assertEqual((values["grade"], values["source"]), ("C", "Other"))


class TestAddLeadForm(ConsoleCase):
    def csrf(self):
        page = self.client.get("/leads/new").get_data(as_text=True)
        return re.search(r'name="csrf" value="([^"]+)"', page).group(1)

    def post(self, **fields):
        data = {"csrf": self.csrf(), "name": "Test Studio", "phone": "98765 43210", "city": "Mehsana", "campaign": "", "grade": "B", "then": "view"}
        data.update(fields)
        return self.client.post("/leads/new", data=data)

    def leads(self):
        return [e for e in self.api("get", "/v1/entries?type=lead").get_json()["items"]]

    def test_needs_login(self):
        r = self.client.get("/leads/new")
        self.assertEqual(r.status_code, 302)
        self.assertIn("/login", r.headers["Location"])
        r = self.client.post("/leads/new", data={"name": "x"})
        self.assertEqual(r.status_code, 302)
        self.assertEqual(self.leads(), [])

    def test_form_renders_and_leads_page_links_to_it(self):
        self.login()
        page = self.client.get("/leads/new").get_data(as_text=True)
        for needle in ('id="f-name"', 'id="f-phone"', 'id="f-city"', "Save lead", "Save and add another", "Nothing is sent to anyone"):
            self.assertIn(needle, page)
        self.assertIn('href="/leads/new"', self.client.get("/leads").get_data(as_text=True))

    def test_saves_a_lead_like_the_agent_would(self):
        self.add("campaign", {"name": "Detailing studios", "status": "active", "product": "Websites"}, key="detailing-1")
        self.login()
        r = self.post(campaign="detailing-1", owner_name="Ramesh", link="@teststudio", email="a@b.in", note="Met at the expo", source="Instagram")
        self.assertEqual(r.status_code, 302)
        lead = self.leads()[0]
        d = lead["data"]
        self.assertTrue(lead["key"].startswith("owner-test-studio-"))
        self.assertEqual((d["name"], d["city"], d["grade"], d["status"], d["contacted"]), ("Test Studio", "Mehsana", "B", "new", False))
        self.assertEqual((d["campaign"], d["campaign_key"]), ("Detailing studios", "detailing-1"))
        kinds = {c["kind"]: c["value"] for c in d["contacts"]}
        self.assertEqual(kinds["phone"], "+91 98765 43210")
        self.assertEqual(kinds["instagram"], "https://www.instagram.com/teststudio/")
        self.assertEqual((kinds["email"], kinds["contact_person"]), ("a@b.in", "Ramesh"))
        self.assertIn("Met at the expo", d["observed_facts"][0])
        self.assertIn("owner-added", lead["tags"])
        self.assertIn("/leads?lead=%d" % lead["id"], r.headers["Location"])
        page = self.client.get(r.headers["Location"]).get_data(as_text=True)          # shows on the Leads page, selected
        self.assertIn("Test Studio", page)

    def test_add_another_returns_to_a_clean_form_with_a_banner(self):
        self.login()
        r = self.post(then="another")
        self.assertIn("/leads/new?added=", r.headers["Location"])
        page = self.client.get(r.headers["Location"]).get_data(as_text=True)
        self.assertIn("Test Studio</strong> is saved", page)
        self.assertNotIn('value="Test Studio"', page)

    def test_bad_input_is_refused_with_messages_and_nothing_saved(self):
        self.login()
        for fields, text in (({"phone": "12345"}, "does not look right"), ({"name": ""}, "Write the business name"), ({"city": ""}, "Write the city"),
                             ({"link": "javascript:alert(1)"}, "link does not look right"), ({"email": "nope"}, "email does not look right")):
            r = self.post(**fields)
            self.assertEqual(r.status_code, 400, fields)
            self.assertIn(text, r.get_data(as_text=True))
        self.assertEqual(self.leads(), [])

    def test_same_number_or_same_name_in_the_same_city_is_not_added_twice(self):
        self.add("lead", {"name": "Krishna Auto Coating", "city": "Mehsana", "contacts": [{"kind": "phone", "value": "+91 93273 66780"}]}, key="k1")
        self.login()
        r = self.post(name="Another Name", phone="093273 66780")
        self.assertEqual(r.status_code, 409)
        self.assertIn("already in your leads", r.get_data(as_text=True))
        self.assertIn("Krishna Auto Coating", r.get_data(as_text=True))
        r = self.post(name="krishna  auto coating", phone="98765 43210", city="MEHSANA")
        self.assertEqual(r.status_code, 409)
        self.assertEqual(len(self.leads()), 1)
        self.assertEqual(self.post(name="Krishna Auto Coating", phone="98765 43210", city="Surat").status_code, 302)   # same name, other city: allowed

    def test_missing_or_wrong_csrf_is_refused(self):
        self.login()
        self.client.get("/leads/new")
        r = self.client.post("/leads/new", data={"name": "X", "phone": "98765 43210", "city": "Surat"})
        self.assertEqual(r.status_code, 400)
        r = self.client.post("/leads/new", data={"csrf": "wrong", "name": "X", "phone": "98765 43210", "city": "Surat"})
        self.assertEqual(r.status_code, 400)
        self.assertEqual(self.leads(), [])

    def test_text_is_escaped_not_run(self):
        self.login()
        self.post(name="<script>alert(1)</script> Studio", note="<img src=x onerror=alert(1)>")
        for path in ("/leads", "/leads/new?added=1"):
            page = self.client.get(path).get_data(as_text=True)
            self.assertNotIn("<script>alert(1)</script>", page)
            self.assertNotIn("<img src=x onerror", page)

    def test_audit_records_the_owner(self):
        self.login()
        self.post()
        import sqlite3
        rows = sqlite3.connect(self.app.config["DB_PATH"]).execute("SELECT actor, action FROM audit ORDER BY id DESC LIMIT 1").fetchall()
        self.assertEqual(rows, [("owner", "create")])

    # ---- the dashboard flow: a lead goes on a chosen day of the calendar
    def test_form_defaults_to_today_and_to_a_day_passed_in_the_link(self):
        self.login()
        self.assertIn('value="%s"' % ist_day(), self.client.get("/leads/new").get_data(as_text=True))
        self.assertIn('value="%s"' % ist_day(3), self.client.get("/leads/new?date=%s&from=overview" % ist_day(3)).get_data(as_text=True))
        self.assertIn('value="%s"' % ist_day(), self.client.get("/leads/new?date=2999-01-01").get_data(as_text=True))       # a future day is ignored

    def test_lead_lands_on_the_chosen_calendar_day(self):
        self.login()
        day = ist_day(2)
        r = self.post(date=day, back="overview")
        self.assertEqual(r.status_code, 302)
        self.assertTrue(r.headers["Location"].endswith("/#day=" + day), r.headers["Location"])
        lead = self.leads()[0]
        self.assertTrue(lead["data"]["researched"].startswith(day))
        self.assertEqual(lcal.found_day(lead, IST, datetime.now(IST).date()).isoformat(), day)
        self.assertEqual(lead["created_at"][:10], day)                       # backdated to that day (noon IST = 06:30 UTC)

    def test_a_lead_for_today_keeps_the_real_time(self):
        self.login()
        self.post(date=ist_day())
        lead = self.leads()[0]
        self.assertEqual(lcal.found_day(lead, IST, datetime.now(IST).date()).isoformat(), ist_day())

    def test_add_another_from_the_dashboard_keeps_the_day(self):
        self.login()
        day = ist_day(1)
        r = self.post(date=day, back="overview", then="another")
        self.assertIn("date=" + day, r.headers["Location"])
        self.assertIn("from=overview", r.headers["Location"])
        page = self.client.get(r.headers["Location"]).get_data(as_text=True)
        self.assertIn('value="%s"' % day, page)
        self.assertIn("Back to dashboard", page)

    def test_future_or_odd_day_is_refused(self):
        self.login()
        for bad in ((datetime.now(IST).date() + timedelta(days=1)).isoformat(), "2019-12-31", "2026-02-30", "yesterday"):
            r = self.post(date=bad)
            self.assertEqual(r.status_code, 400, bad)
            self.assertIn("today or earlier", r.get_data(as_text=True))
        self.assertEqual(self.leads(), [])

    def test_dashboard_has_the_add_lead_button_and_the_script_points_it_at_the_picked_day(self):
        self.login()
        page = self.client.get("/").get_data(as_text=True)
        self.assertIn('id="lc-add"', page)
        self.assertIn("/leads/new?from=overview", page)
        js = self.client.get("/static/lead_calendar.js").get_data(as_text=True)
        self.assertIn("/leads/new?from=overview&date=", js)


if __name__ == "__main__":
    unittest.main()
