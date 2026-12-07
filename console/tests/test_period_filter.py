# -*- coding: utf-8 -*-
"""Tests for the Overview date filter (2026-10-22): Today (default) | 7 days | This month | All data | Date range, and the KPI cards that follow it
(Leads found, Outreached, Replies, Engaged). Run from the repo root:  python -m unittest discover console/tests -v"""
import re
import sys
import unittest
from datetime import datetime, timedelta, timezone
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from test_console import ConsoleCase, console_app  # noqa: E402
import console_app_tz  # noqa: E402

TZ = console_app.LOCAL_TZ


def iso(dt):
    return dt.astimezone(timezone.utc).isoformat(timespec="seconds")


class TestResolvePeriod(unittest.TestCase):
    NOW = datetime(2026, 10, 22, 11, 30, tzinfo=TZ)          # a Thursday, in the console's own timezone

    def period(self, **args):
        return console_app.resolve_period(args, now=self.NOW)

    def test_the_default_is_today_from_local_midnight(self):
        p = self.period()
        self.assertEqual(p["key"], "today")
        self.assertEqual(p["since"], datetime(2026, 10, 22, 0, 0, tzinfo=TZ).astimezone(timezone.utc))
        self.assertIsNone(p["until"])

    def test_unknown_values_fall_back_to_today(self):
        self.assertEqual(self.period(range="banana")["key"], "today")

    def test_seven_days_means_today_and_the_six_days_before(self):
        self.assertEqual(self.period(range="7d")["since"], datetime(2026, 10, 16, 0, 0, tzinfo=TZ).astimezone(timezone.utc))

    def test_this_month_starts_on_the_first(self):
        self.assertEqual(self.period(range="month")["since"], datetime(2026, 10, 1, 0, 0, tzinfo=TZ).astimezone(timezone.utc))

    def test_all_data_has_no_bounds(self):
        p = self.period(range="all")
        self.assertIsNone(p["since"])
        self.assertIsNone(p["until"])

    def test_a_custom_range_includes_the_whole_to_day(self):
        p = self.period(range="custom", **{"from": "2026-10-10", "to": "2026-10-12"})
        self.assertEqual(p["since"], datetime(2026, 10, 10, 0, 0, tzinfo=TZ).astimezone(timezone.utc))
        self.assertEqual(p["until"], datetime(2026, 10, 13, 0, 0, tzinfo=TZ).astimezone(timezone.utc))
        self.assertEqual(p["label"], "10 Oct to 12 Oct")
        self.assertFalse(p["bad"])

    def test_a_one_day_custom_range_and_reversed_dates(self):
        self.assertEqual(self.period(range="custom", **{"from": "2026-10-12", "to": "2026-10-12"})["label"], "12 Oct")
        p = self.period(range="custom", **{"from": "2026-10-12", "to": "2026-10-10"})
        self.assertEqual((p["from_value"], p["to_value"]), ("2026-10-10", "2026-10-12"))

    def test_bad_custom_dates_fall_back_to_the_last_seven_days_and_say_so(self):
        for args in ({}, {"from": "x", "to": "y"}, {"from": "2026-13-45", "to": "2026-10-10"}, {"from": "1900-01-01", "to": "2026-10-10"}):
            p = self.period(range="custom", **args)
            self.assertTrue(p["bad"], args)
            self.assertEqual((p["from_value"], p["to_value"]), ("2026-10-16", "2026-10-22"))

    def test_the_old_thirty_day_link_still_works(self):
        self.assertEqual(self.period(range="30d")["since"], datetime(2026, 9, 23, 0, 0, tzinfo=TZ).astimezone(timezone.utc))


class TestOverviewFilter(ConsoleCase):
    def setUp(self):
        super().setUp()
        self.midnight = console_app_tz.ist_midnight_utc()
        if datetime.now(timezone.utc) < self.midnight + timedelta(minutes=3):
            self.skipTest("first minutes of the local day: the fixtures would be in the future")

    def entry(self, etype, key, when, data):
        r = self.api("post", "/v1/entries", {"type": etype, "key": key, "created_at": iso(when), "data": data})
        self.assertIn(r.status_code, (200, 201), r.get_data(as_text=True))

    def sent(self, key, lead, when, kind="email_sent"):
        self.entry("activity", key, when, {"kind": kind, "lead": lead, "text": "%s: sent" % lead})

    def kpi(self, page, label):
        m = re.search(r'kpi-label">%s</span></div>\s*<div class="kpi-value num">(\d+)<' % label, page)
        self.assertIsNotNone(m, label)
        return int(m.group(1))

    def kpi_sub(self, page, label):
        m = re.search(r'kpi-label">%s</span></div>\s*<div class="kpi-value num">\d+</div>\s*<div class="kpi-sub"><span data-kpi-sub>([^<]*)' % label, page)
        self.assertIsNotNone(m, label)
        return m.group(1).strip()

    def seed(self):
        today, yesterday, last_month = self.midnight + timedelta(minutes=2), self.midnight - timedelta(hours=3), self.midnight - timedelta(days=45)
        self.entry("lead", "l-today", today, {"name": "Lead Today"})
        self.entry("lead", "l-yesterday", yesterday, {"name": "Lead Yesterday"})
        self.entry("lead", "l-old", last_month, {"name": "Lead Old"})
        self.sent("s1", "Lead Today", today)                              # an email + a WhatsApp to the SAME lead today = 1 lead outreached, 2 messages
        self.sent("s2", "Lead Today", today + timedelta(minutes=1), kind="whatsapp_sent")
        self.sent("s3", "Lead Yesterday", yesterday)
        self.sent("s4", "Lead Old", last_month)
        self.entry("activity", "r1", today, {"kind": "lead_reply", "lead": "Lead Today", "text": "Lead Today: replied"})
        self.entry("activity", "p1", today, {"kind": "page_opened", "lead": "Lead Today", "text": "Lead Today: opened"})
        self.entry("activity", "p2", today + timedelta(minutes=1), {"kind": "video_played", "lead": "Lead Today", "text": "Lead Today: video"})   # same lead: still 1 engaged

    def test_the_default_view_is_today_and_counts_each_lead_once(self):
        self.seed()
        page = self.html("/")
        self.assertEqual(self.kpi(page, "Leads found"), 1)
        self.assertIn("3 in total", self.kpi_sub(page, "Leads found"))
        self.assertEqual(self.kpi(page, "Outreached"), 1)
        self.assertEqual(self.kpi_sub(page, "Outreached"), "2 messages: 1 email, 1 WhatsApp")
        self.assertEqual(self.kpi(page, "Replies"), 1)
        self.assertEqual(self.kpi(page, "Engaged"), 1)
        self.assertIn("Showing <strong>today</strong>", page)

    def test_seven_days_month_and_all(self):
        self.seed()
        seven = self.html("/?range=7d")
        self.assertEqual((self.kpi(seven, "Leads found"), self.kpi(seven, "Outreached")), (2, 2))
        everything = self.html("/?range=all")
        self.assertEqual((self.kpi(everything, "Leads found"), self.kpi(everything, "Outreached")), (3, 3))
        month = self.html("/?range=month")
        start = datetime.now(TZ).replace(day=1, hour=0, minute=0, second=0, microsecond=0).astimezone(timezone.utc)
        stamps = (self.midnight + timedelta(minutes=2), self.midnight - timedelta(hours=3), self.midnight - timedelta(days=45))
        self.assertEqual(self.kpi(month, "Leads found"), sum(1 for d in stamps if d >= start))

    def test_a_custom_range_picks_exactly_those_days(self):
        self.seed()
        yesterday = (datetime.now(TZ) - timedelta(days=1)).date()
        page = self.html("/?range=custom&from=%s&to=%s" % (yesterday.isoformat(), yesterday.isoformat()))
        # "Lead Yesterday" was created 3 hours before local midnight, i.e. on the previous local day
        self.assertEqual((self.kpi(page, "Leads found"), self.kpi(page, "Outreached")), (1, 1))
        self.assertIn('name="from" value="%s"' % yesterday.isoformat(), page)
        old_day = (datetime.now(TZ) - timedelta(days=45)).date()
        old = self.html("/?range=custom&from=%s&to=%s" % (old_day.isoformat(), old_day.isoformat()))
        self.assertEqual(self.kpi(old, "Outreached"), 1)

    def test_bad_custom_dates_do_not_crash_the_page(self):
        self.seed()
        page = self.html("/?range=custom&from=nonsense&to=2026-99-99")
        self.assertIn("those dates were not valid", page)
        self.assertEqual(self.kpi(page, "Leads found"), 2)                    # the last 7 days

    def test_the_filter_bar_marks_the_active_choice_and_shows_the_form_only_for_a_date_range(self):
        for rng, label in (("today", "Today"), ("7d", "7 days"), ("month", "This month"), ("all", "All data"), ("custom", "Date range")):
            page = self.html("/?range=" + rng)
            self.assertRegex(page, r'aria-current="true">%s</a>' % label)
            self.assertEqual('class="range-form"' in page, rng == "custom", rng)
        self.assertNotIn("range=30d", self.html("/"))


if __name__ == "__main__":
    unittest.main()
