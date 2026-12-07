# -*- coding: utf-8 -*-
"""Tests for the live-data path into the console pages (2026-10-17): agent entries with a real (earlier) time, the Overview numbers they drive, lead status on the
Leads page, and Sent / Replies on the Campaigns table. Run from the repo root:  python -m unittest discover console/tests -v"""
import sys
import unittest
from datetime import datetime, timedelta, timezone
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from test_console import ConsoleCase  # noqa: E402
import console_app_tz  # noqa: E402


def hours_ago(h):
    return (datetime.now(timezone.utc) - timedelta(hours=h)).isoformat(timespec="seconds")


class TestBackdatedEntries(ConsoleCase):
    def create(self, **extra):
        body = {"type": "activity", "key": "k1", "data": {"kind": "email_sent", "text": "Brij Group: Email sent"}}
        body.update(extra)
        r = self.api("post", "/v1/entries", body)
        self.assertIn(r.status_code, (200, 201), r.get_data(as_text=True))
        return r.get_json()

    def test_created_at_is_honoured_on_create(self):
        when = hours_ago(20)
        self.assertEqual(self.create(created_at=when)["created_at"], when)

    def test_a_bad_future_or_ancient_time_is_ignored(self):
        now = datetime.now(timezone.utc)
        for i, bad in enumerate(("not a time", (now + timedelta(hours=3)).isoformat(), (now - timedelta(days=400)).isoformat(), 12345, "")):
            row = self.create(key="bad%d" % i, created_at=bad)
            created = datetime.fromisoformat(row["created_at"])
            self.assertLess(abs((now - created).total_seconds()), 60, bad)

    def test_an_update_never_changes_created_at(self):
        first = self.create(created_at=hours_ago(30))
        again = self.create(created_at=hours_ago(1), data={"kind": "email_sent", "text": "changed"})
        self.assertEqual(again["id"], first["id"])
        self.assertEqual(again["created_at"], first["created_at"])
        self.assertEqual(again["data"]["text"], "changed")

    def kpi(self, page, label):
        import re
        m = re.search(r'kpi-label">%s</span></div>\s*<div class="kpi-value num">(\d+)<' % label, page)
        self.assertIsNotNone(m, label)
        return int(m.group(1))

    def test_the_overview_counts_by_the_real_time_not_the_sync_time(self):
        # relative to the IST day boundary (what "today" means), so the test does not depend on the hour it runs
        import console_app_tz
        midnight = console_app_tz.ist_midnight_utc()
        self.add("campaign", {"name": "C", "status": "active"}, key="c1")
        stamps = [midnight + timedelta(minutes=1), midnight - timedelta(hours=2), midnight - timedelta(days=20)]
        for i, when in enumerate(stamps):
            self.create(key="a%d" % i, created_at=when.isoformat(timespec="seconds"), data={"kind": "email_sent", "text": "x%d" % i})
        self.create(key="r1", created_at=(midnight + timedelta(minutes=1)).isoformat(timespec="seconds"), data={"kind": "lead_reply", "text": "reply"})
        if datetime.now(timezone.utc) < midnight + timedelta(minutes=2):
            self.skipTest("it is the first minutes of the IST day: the fixtures would be in the future")
        self.assertEqual([self.kpi(self.html("/?range=" + r), "Outreached") for r in ("today", "7d", "30d")], [1, 2, 3])
        self.assertEqual(self.kpi(self.html("/?range=7d"), "Replies"), 1)

class TestStatusAndTotalsShowOnThePages(ConsoleCase):
    @unittest.skip("old design, replaced 2026-11-30: see test_redesign.py")
    def test_a_contacted_lead_and_the_campaign_numbers_show(self):
        self.add("campaign", {"name": "C", "status": "active", "leads": 2, "sent": 0, "replies": 0}, key="c1")
        lead = self.add("lead", {"name": "Brij Group", "city": "Gandhinagar", "status": "researched", "contacted": False, "campaign_key": "c1"}, key="l1")
        self.assertIn("Not contacted yet", self.html("/leads"))
        r = self.api("patch", "/v1/entries/%d" % lead["id"], {"data": {"status": "contacted", "contacted": True}})
        self.assertEqual(r.status_code, 200)
        page = self.html("/leads")
        self.assertNotIn("Not contacted yet", page)
        self.assertIn("Message sent, waiting for a reply", page)
        camp = self.api("get", "/v1/entries?type=campaign").get_json()["items"][0]
        self.api("patch", "/v1/entries/%d" % camp["id"], {"data": {"sent": 7, "replies": 2}})
        html = self.html("/campaigns?status=active")
        self.assertRegex(html, r'data-label="Sent" class="r num">7<')
        self.assertRegex(html, r'data-label="Replies" class="r num">2<')


if __name__ == "__main__":
    unittest.main()
