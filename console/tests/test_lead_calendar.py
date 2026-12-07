# -*- coding: utf-8 -*-
"""Tests for the Overview 'Leads found, day by day' calendar (2026-10-28): which day a lead counts for, the colour levels, the day lists and the page itself.
Run from the repo root:  python -m unittest discover console/tests -v"""
import json
import re
import sys
import unittest
from datetime import date, datetime, time as dtime, timedelta, timezone
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from test_console import ConsoleCase, console_app  # noqa: E402
import lead_calendar as lc  # noqa: E402

TZ = timezone(timedelta(minutes=330))             # IST, like the console
TODAY = date(2026, 10, 28)


def entry(eid, name, researched=None, created="2026-10-20T04:00:00Z", **data):
    d = {"name": name, "status": "researched", "campaign": "Real estate"}
    if researched is not None:
        d["researched"] = researched
    d.update(data)
    return {"id": eid, "key": "k%d" % eid, "data": d, "created_at": created}


class TestFoundDay(unittest.TestCase):
    def day(self, e):
        return lc.found_day(e, TZ, TODAY)

    def test_the_researched_date_wins_over_the_time_the_entry_was_stored(self):
        self.assertEqual(self.day(entry(1, "A", researched="2026-10-15", created="2026-10-19T04:00:00Z")), date(2026, 10, 15))

    def test_a_researched_text_with_a_note_after_the_date_still_counts(self):
        self.assertEqual(self.day(entry(1, "A", researched="2026-10-27 (daily-leads run + chat-session ad check)")), date(2026, 10, 27))

    def test_without_a_researched_date_the_ist_day_of_creation_is_used(self):
        # 20:00 UTC on the 26th is already 01:30 on the 27th in India
        self.assertEqual(self.day(entry(1, "A", created="2026-10-26T20:00:00Z")), date(2026, 10, 27))
        self.assertEqual(self.day(entry(2, "B", created="2026-10-26T17:00:00Z")), date(2026, 10, 26))

    def test_garbage_and_future_dates_never_crash_and_are_ignored(self):
        for bad in ("banana", "2026-13-40", "", None, 12345, "2099-01-01", "1999-05-05"):
            e = entry(1, "A", researched=bad, created="not a date")
            self.assertIsNone(self.day(e), bad)

    def test_a_broken_researched_date_falls_back_to_the_creation_day(self):
        self.assertEqual(self.day(entry(1, "A", researched="soon", created="2026-10-22T05:00:00Z")), date(2026, 10, 22))

    def test_data_that_is_not_a_dict_is_safe(self):
        self.assertEqual(lc.found_day({"id": 1, "data": "oops", "created_at": "2026-10-22T05:00:00Z"}, TZ, TODAY), date(2026, 10, 22))


class TestGroupByDay(unittest.TestCase):
    def item(self, when):
        return {"id": 1, "created_at": when, "data": {}}

    def test_items_are_grouped_by_their_ist_day(self):
        # 20:00 UTC on the 26th is already the 27th in India
        out = lc.group_by_day([self.item("2026-10-26T20:00:00Z"), self.item("2026-10-27T03:00:00Z"), self.item("2026-10-26T17:00:00Z")], TZ, TODAY)
        self.assertEqual({k: len(v) for k, v in out.items()}, {"2026-10-27": 2, "2026-10-26": 1})

    def test_future_ancient_and_unreadable_times_are_left_out(self):
        out = lc.group_by_day([self.item("2099-01-01T00:00:00Z"), self.item("1999-01-01T00:00:00Z"), self.item("banana"), self.item(None), {"id": 9}], TZ, TODAY)
        self.assertEqual(out, {})


class TestLevels(unittest.TestCase):
    def test_zero_is_level_zero_and_a_single_lead_stays_light(self):
        self.assertEqual(lc.level_for(0, 4), 0)
        self.assertEqual(lc.level_for(1, 4), 1)

    def test_levels_grow_with_the_count(self):
        self.assertEqual([lc.level_for(n, 8) for n in (1, 2, 3, 4, 5, 6, 7, 8)], [1, 1, 2, 2, 3, 3, 4, 4])

    def test_the_busiest_day_is_always_the_darkest_when_there_are_enough_leads(self):
        out = lc.build([entry(i, "L%d" % i, researched="2026-10-27") for i in range(1, 7)] + [entry(9, "Solo", researched="2026-10-26")], TODAY, TZ)
        self.assertEqual(out["days"]["2026-10-27"]["lv"], 4)
        self.assertEqual(out["days"]["2026-10-26"]["lv"], 1)

    def test_when_every_day_has_only_one_lead_nothing_is_dark(self):
        out = lc.build([entry(1, "A", researched="2026-10-26"), entry(2, "B", researched="2026-10-27")], TODAY, TZ)
        self.assertTrue(all(d["lv"] == 1 for d in out["days"].values()))


class TestBuild(unittest.TestCase):
    def build(self, entries):
        return lc.build(entries, TODAY, TZ, href_for=lambda eid: "/leads?lead=%s" % eid)

    def test_counts_per_day_total_peak_and_first(self):
        out = self.build([entry(1, "A", researched="2026-10-15"), entry(2, "B", researched="2026-10-15"), entry(3, "C", researched="2026-10-27"), entry(4, "D", researched="2099-01-01")])
        self.assertEqual({k: v["n"] for k, v in out["days"].items()}, {"2026-10-15": 2, "2026-10-27": 1})
        self.assertEqual((out["total"], out["peak"], out["first"], out["busiest"]), (3, 2, "2026-10-15", "2026-10-15"))

    def test_the_page_opens_on_today_when_today_has_leads_else_on_the_latest_day(self):
        self.assertEqual(self.build([entry(1, "A", researched="2026-10-28"), entry(2, "B", researched="2026-10-20")])["default"], "2026-10-28")
        self.assertEqual(self.build([entry(1, "A", researched="2026-10-26"), entry(2, "B", researched="2026-10-20")])["default"], "2026-10-26")

    def test_with_no_leads_everything_is_empty_but_valid(self):
        out = self.build([])
        self.assertEqual((out["days"], out["total"], out["peak"], out["default"], out["first"], out["busiest"]), ({}, 0, 0, "2026-10-28", "2026-10-28", ""))

    def test_leads_of_a_day_are_sorted_by_grade_then_name_and_carry_a_link(self):
        out = self.build([entry(1, "Zed", researched="2026-10-27", grade="C"), entry(2, "Beta", researched="2026-10-27", grade="B"), entry(3, "Alpha", researched="2026-10-27", grade="B"),
                          entry(4, "Top", researched="2026-10-27", grade="A"), entry(5, "NoGrade", researched="2026-10-27")])
        leads = out["days"]["2026-10-27"]["leads"]
        self.assertEqual([x["name"] for x in leads], ["Top", "Alpha", "Beta", "Zed", "NoGrade"])
        self.assertEqual(leads[0]["href"], "/leads?lead=4")

    def test_a_lead_carries_status_chip_and_contacted_flag(self):
        out = self.build([entry(1, "Sent Co", researched="2026-10-27", status="contacted", contacted=True), entry(2, "New Co", researched="2026-10-27")])
        by = {x["name"]: x for x in out["days"]["2026-10-27"]["leads"]}
        self.assertEqual((by["Sent Co"]["status_chip"], by["Sent Co"]["contacted"]), ("ok", True))
        self.assertEqual((by["New Co"]["status_chip"], by["New Co"]["contacted"]), ("idle", False))

    def test_weird_entries_do_not_break_the_build(self):
        weird = [{"id": 1, "data": None, "created_at": None}, {"id": 2}, {"id": 3, "data": {"name": ["x"], "grade": {"a": 1}}, "created_at": "2026-10-20T00:00:00Z"}, "not even a dict"[:0] or {"id": 4, "data": {}}]
        out = self.build(weird)
        json.dumps(out)                                   # must stay serialisable for the page
        self.assertEqual(out["total"], 1)

    def test_the_avatar_colour_is_stable_and_in_range(self):
        self.assertEqual(lc.avatar_class("Real estate"), lc.avatar_class("Real estate"))
        self.assertTrue(all(1 <= lc.avatar_class(s) <= 6 for s in ("", "x", "Clinics: WhatsApp patient desk", None)))


class TestOverviewPage(ConsoleCase):
    def lead(self, name, researched, **extra):
        data = {"name": name, "status": "researched", "campaign": "Real estate", "researched": researched}
        data.update(extra)
        return self.add("lead", data)

    def payload(self, page):
        m = re.search(r"data-lc='([^']*)'", page)
        self.assertIsNotNone(m, "the calendar data attribute is missing")
        return json.loads(m.group(1))

    def test_the_three_old_panels_are_gone_and_the_calendar_is_there(self):
        page = self.html("/")
        for gone in ("Needs your attention", "Coming up", "Follow-ups due", 'id="h-activity"', 'id="h-up"', 'id="h-attn"'):
            self.assertNotIn(gone, page)
        for kept in ("Leads found", "Outreached", "Replies", "Engaged", "Pipeline", "Limits and credits"):
            self.assertIn(kept, page)
        self.assertIn("Leads found, day by day", page)
        self.assertIn('id="lc"', page)
        self.assertIn("lead_calendar.js", page)

    def test_the_page_carries_the_per_day_data_without_inline_script(self):
        self.lead("Alpha Developers", "2026-10-15")
        self.lead("Beta Builders", "2026-10-15", grade="A")
        self.lead("Gamma Homes", "2026-10-20")
        page = self.html("/")
        data = self.payload(page)
        self.assertEqual({k: v["n"] for k, v in data["days"].items()}, {"2026-10-15": 2, "2026-10-20": 1})
        self.assertEqual([x["name"] for x in data["days"]["2026-10-15"]["leads"]], ["Beta Builders", "Alpha Developers"])
        self.assertNotRegex(page, r"<script(?![^>]*\bsrc=)[^>]*>")       # the CSP forbids inline scripts

    def test_lead_names_with_quotes_and_tags_cannot_break_the_attribute(self):
        self.lead("Evil' onmouseover='x\"><script>alert(1)</script>", "2026-10-15")
        page = self.html("/")
        self.assertNotIn("<script>alert(1)</script>", page)
        self.assertIn("Evil", self.payload(page)["days"]["2026-10-15"]["leads"][0]["name"])

    def test_each_lead_in_the_panel_links_to_its_lead_page(self):
        made = self.lead("Link Co", "2026-10-15")
        data = self.payload(self.html("/"))
        self.assertEqual(data["days"]["2026-10-15"]["leads"][0]["href"], "/leads?lead=%s" % made["id"])

    def test_an_empty_console_still_renders_the_calendar_shell(self):
        data = self.payload(self.html("/"))
        self.assertEqual((data["total"], data["days"]), (0, {}))


class TestKpiCards(unittest.TestCase):
    """The four cards for one scope (a period or a calendar day): the same function feeds the page and every day of the calendar."""

    def act(self, aid, kind, lead):
        return {"id": aid, "data": {"kind": kind, "lead": lead, "text": "%s: x" % lead}}

    def cards(self, found, acts, total=9, where="on this day"):
        return {c["label"]: c for c in console_app.kpi_cards(found, acts, total, where)}

    def test_the_four_cards_and_their_order(self):
        self.assertEqual([c["label"] for c in console_app.kpi_cards(0, [], 0, "in this period")], ["Leads found", "Outreached", "Replies", "Engaged"])

    def test_a_lead_is_counted_once_however_many_messages_it_got(self):
        c = self.cards(3, [self.act(1, "email_sent", "Alpha"), self.act(2, "whatsapp_sent", "Alpha"), self.act(3, "whatsapp_sent", "Beta")])
        self.assertEqual((c["Outreached"]["value"], c["Outreached"]["sub"]), (2, "3 messages: 1 email, 2 WhatsApp"))
        self.assertEqual(c["Leads found"]["value"], 3)

    def test_replies_and_the_reply_rate(self):
        c = self.cards(0, [self.act(1, "whatsapp_sent", "Alpha"), self.act(2, "whatsapp_sent", "Beta"), self.act(3, "lead_reply", "Alpha")])
        self.assertEqual((c["Replies"]["value"], c["Replies"]["sub"]), (1, "50% reply rate"))

    def test_engaged_counts_each_lead_once(self):
        c = self.cards(0, [self.act(1, "page_opened", "Alpha"), self.act(2, "video_played", "Alpha"), self.act(3, "cta_clicked", "Beta")])
        self.assertEqual(c["Engaged"]["value"], 2)

    def test_quiet_scope_says_so_in_the_words_it_was_given(self):
        c = self.cards(0, [], total=0, where="in this period")
        self.assertEqual((c["Outreached"]["sub"], c["Replies"]["sub"], c["Leads found"]["sub"]), ("nothing sent in this period", "no sends in this period", "none yet"))
        self.assertEqual(self.cards(0, [])["Outreached"]["sub"], "nothing sent on this day")

    def test_the_total_shown_under_leads_found_is_the_whole_console(self):
        self.assertEqual(self.cards(1, [], total=31)["Leads found"]["sub"], "31 in total")


def page_data(case, page):
    m = re.search(r"data-lc='([^']*)'", page)
    case.assertIsNotNone(m, "the calendar data attribute is missing")
    return json.loads(m.group(1))


class TestOverviewKpiFollowsTheCalendar(ConsoleCase):
    """2026-10-28: the KPI cards sit above the calendar and show the day that is picked in it (the page carries every day's numbers in the same JSON)."""

    def setUp(self):
        super().setUp()
        self.today = datetime.now(TZ).date()
        self.d1, self.d2 = self.today - timedelta(days=1), self.today - timedelta(days=3)

    def stamp(self, day):
        return datetime.combine(day, dtime(12, 0), tzinfo=TZ).astimezone(timezone.utc).isoformat(timespec="seconds")

    def lead(self, name, day):
        return self.add("lead", {"name": name, "status": "researched", "researched": day.isoformat()})

    def act(self, key, kind, lead, day):
        r = self.api("post", "/v1/entries", {"type": "activity", "key": key, "created_at": self.stamp(day), "data": {"kind": kind, "lead": lead, "text": "%s: x" % lead}})
        self.assertIn(r.status_code, (200, 201), r.get_data(as_text=True))

    def seed(self):
        for name, day in (("A", self.d1), ("B", self.d1), ("C", self.d2)):
            self.lead(name, day)
        for key, kind, lead, day in (("s1", "email_sent", "A", self.d1), ("s2", "whatsapp_sent", "A", self.d1), ("s3", "whatsapp_sent", "B", self.d1),
                                     ("r1", "lead_reply", "A", self.d1), ("p1", "page_opened", "B", self.d1), ("p2", "video_played", "B", self.d1),
                                     ("s4", "email_sent", "C", self.d2)):
            self.act(key, kind, lead, day)

    def kpi(self, page, label):
        m = re.search(r'kpi-label">%s</span></div>\s*<div class="kpi-value num">(\d+)<' % label, page)
        self.assertIsNotNone(m, label)
        return int(m.group(1))

    def test_every_day_carries_its_own_kpi_numbers(self):
        self.seed()
        data = page_data(self, self.html("/"))
        self.assertEqual(data["kpi"][self.d1.isoformat()],
                         [[2, "3 in total"], [2, "3 messages: 1 email, 2 WhatsApp"], [1, "33% reply rate"], [1, "opened the page or played the video"]])
        self.assertEqual(data["kpi"][self.d2.isoformat()],
                         [[1, "3 in total"], [1, "1 message: 1 email, 0 WhatsApp"], [0, "0% reply rate"], [0, "opened the page or played the video"]])
        # a day on which nothing happened has no row of its own: the page falls back to this all-zero one
        self.assertEqual(data["kpi_empty"], [[0, "3 in total"], [0, "nothing sent on this day"], [0, "no sends on this day"], [0, "opened the page or played the video"]])
        self.assertNotIn(self.today.isoformat(), data["kpi"])

    def test_a_picked_day_shows_the_numbers_the_server_shows_for_that_one_day(self):
        self.seed()
        labels = ("Leads found", "Outreached", "Replies", "Engaged")
        for day in (self.d1.isoformat(), self.d2.isoformat()):
            page = self.html("/?range=custom&from=%s&to=%s" % (day, day))
            self.assertEqual([self.kpi(page, label) for label in labels], [pair[0] for pair in page_data(self, page)["kpi"][day]], day)

    def test_the_page_opens_on_today_and_the_other_ranges_open_on_no_day(self):
        data = page_data(self, self.html("/"))
        self.assertEqual((data["scope"], data["range"]["to"]), (self.today.isoformat(), self.today.isoformat()))
        seven = page_data(self, self.html("/?range=7d"))
        self.assertEqual((seven["scope"], seven["range"]["from"], seven["range"]["to"], seven["range"]["title"]),
                         ("", (self.today - timedelta(days=6)).isoformat(), self.today.isoformat(), "The last 7 days"))
        everything = page_data(self, self.html("/?range=all"))
        self.assertEqual((everything["scope"], everything["range"]["from"], everything["range"]["title"]), ("", "", "All time"))
        one = self.d1.isoformat()
        self.assertEqual(page_data(self, self.html("/?range=custom&from=%s&to=%s" % (one, one)))["scope"], one)
        two = page_data(self, self.html("/?range=custom&from=%s&to=%s" % (self.d2.isoformat(), one)))
        self.assertEqual((two["scope"], two["range"]["from"], two["range"]["to"]), ("", self.d2.isoformat(), one))
        self.assertEqual(page_data(self, self.html("/?range=custom&from=junk&to=junk"))["scope"], "")

    def test_leads_found_counts_the_day_the_calendar_shows(self):
        # stored just now but researched three days ago: the calendar puts it on that day, so the KPI must too
        self.lead("Old research", self.d2)
        self.assertEqual(self.kpi(self.html("/"), "Leads found"), 0)
        self.assertEqual(self.kpi(self.html("/?range=7d"), "Leads found"), 1)
        day = self.d2.isoformat()
        self.assertEqual(self.kpi(self.html("/?range=custom&from=%s&to=%s" % (day, day)), "Leads found"), 1)

    def test_the_page_order_is_kpis_calendar_hello_tile_limits_and_pipeline_last(self):
        page = self.html("/")
        marks = ['data-kpi="0"', 'data-kpi="3"', 'id="h-cal"', 'id="h-hero"', 'id="h-res"', 'id="h-pipe"']
        at = [page.index(m) for m in marks]
        self.assertEqual(at, sorted(at))
        self.assertEqual(len(set(at)), len(at))

    def test_the_cards_and_the_showing_line_carry_the_hooks_the_script_needs(self):
        page = self.html("/")
        self.assertEqual(len(re.findall(r'data-kpi="\d"', page)), 4)
        self.assertEqual(page.count("<span data-kpi-sub>"), 4)
        self.assertIn('id="period-note"', page)
        self.assertIn("Showing <strong>today</strong>", page)


if __name__ == "__main__":
    unittest.main()
