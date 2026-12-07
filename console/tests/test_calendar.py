# -*- coding: utf-8 -*-
"""Tests for calendar_view.py (the month grid, bars, lanes, agenda). Pure functions: no Flask, no database."""
import sys
import unittest
from datetime import date
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import calendar_view as cv  # noqa: E402

TODAY = date(2026, 10, 15)          # a Thursday


def ev(title, start, end=None, status="active", kind="campaign"):
    s = date.fromisoformat(start)
    return {"title": title, "start": s, "end": date.fromisoformat(end) if end else s, "status": status, "kind": kind, "campaign": title}


def camp(name, **data):
    return {"key": name.lower(), "data": dict({"name": name}, **data)}


class TestBuildMonth(unittest.TestCase):
    def test_grid_shape_weeks_start_on_monday_and_today_is_marked(self):
        m = cv.build_month(2026, 10, [], TODAY)
        self.assertEqual(m["label"], "October 2026")
        self.assertEqual(m["weekdays"][0], "Mon")
        self.assertIn(len(m["weeks"]), (5, 6))
        self.assertTrue(all(len(w["days"]) == 7 for w in m["weeks"]))
        self.assertEqual(m["weeks"][0]["days"][0]["date"], "2026-09-28")       # 1 Oct 2026 is a Thursday: the grid starts on Monday 28 Sep
        self.assertFalse(m["weeks"][0]["days"][0]["in_month"])
        todays = [d for w in m["weeks"] for d in w["days"] if d["is_today"]]
        self.assertEqual([d["date"] for d in todays], ["2026-10-15"])
        self.assertTrue(m["is_current"])
        self.assertEqual((m["prev"], m["next"]), ("2026-09", "2026-11"))

    def test_a_bar_that_crosses_a_week_is_cut_in_two_with_continuation_flags(self):
        m = cv.build_month(2026, 10, [ev("Long", "2026-10-14", "2026-10-21")], TODAY)       # Wed 14 -> Wed 21
        bars = [(i, b) for i, w in enumerate(m["weeks"]) for b in w["bars"]]
        self.assertEqual(len(bars), 2)
        (_, first), (_, second) = bars
        self.assertEqual((first["col"], first["span"], first["left"], first["right"]), (3, 5, False, True))     # Wed..Sun
        self.assertEqual((second["col"], second["span"], second["left"], second["right"]), (1, 3, True, False))  # Mon..Wed

    def test_overlapping_events_use_lanes_and_the_rest_becomes_plus_more(self):
        events = [ev("A", "2026-10-15"), ev("B", "2026-10-15"), ev("C", "2026-10-15"), ev("D", "2026-10-15")]
        m = cv.build_month(2026, 10, events, TODAY)
        week = next(w for w in m["weeks"] if any(d["date"] == "2026-10-15" for d in w["days"]))
        self.assertEqual(sorted(b["lane"] for b in week["bars"]), [1, 2, 3])
        day = next(d for d in week["days"] if d["date"] == "2026-10-15")
        self.assertEqual((day["more"], day["count"]), (1, 4))

    def test_non_overlapping_events_share_a_lane(self):
        m = cv.build_month(2026, 10, [ev("A", "2026-10-12", "2026-10-13"), ev("B", "2026-10-14", "2026-10-15")], TODAY)
        week = next(w for w in m["weeks"] if w["bars"])
        self.assertEqual([b["lane"] for b in week["bars"]], [1, 1])

    def test_dots_list_the_distinct_statuses_of_a_day(self):
        m = cv.build_month(2026, 10, [ev("A", "2026-10-15"), ev("B", "2026-10-15", status="paused"), ev("C", "2026-10-15", status="paused")], TODAY)
        day = next(d for w in m["weeks"] for d in w["days"] if d["date"] == "2026-10-15")
        self.assertEqual(day["dots"], ["active", "paused"])

    def test_events_outside_the_month_do_not_appear_but_edge_weeks_show_neighbours(self):
        m = cv.build_month(2026, 10, [ev("Sep", "2026-09-29")], TODAY)               # visible in the first (partly September) week
        self.assertEqual(sum(len(w["bars"]) for w in m["weeks"]), 1)
        m = cv.build_month(2026, 10, [ev("Aug", "2026-08-01", "2026-08-05")], TODAY)
        self.assertEqual(sum(len(w["bars"]) for w in m["weeks"]), 0)


class TestMonthMath(unittest.TestCase):
    def test_shift_month_across_years(self):
        self.assertEqual(cv.shift_month(2026, 1, -1), (2025, 12))
        self.assertEqual(cv.shift_month(2026, 12, 1), (2027, 1))
        self.assertEqual(cv.shift_month(2026, 10, 0), (2026, 10))

    def test_parse_month_falls_back_to_today(self):
        self.assertEqual(cv.parse_month("2027-03", TODAY), (2027, 3))
        for bad in (None, "", "abc", "2026-13", "2026-00", "1999-05", "2101-01", "2026"):
            self.assertEqual(cv.parse_month(bad, TODAY), (2026, 10), bad)

    def test_parse_date_accepts_dates_and_timestamps_only(self):
        self.assertEqual(cv.parse_date("2026-10-23"), date(2026, 10, 23))
        self.assertEqual(cv.parse_date("2026-10-23T08:30:00Z"), date(2026, 10, 23))
        for bad in (None, "", "tomorrow", "2026-02-30", 12345):
            self.assertIsNone(cv.parse_date(bad), bad)


class TestCollectEvents(unittest.TestCase):
    def test_campaigns_milestones_events_and_unscheduled(self):
        campaigns = [camp("Dated", start="2026-10-12", end="2026-10-20", status="active", milestones=[{"date": "2026-10-15", "label": "Batch 1"}, {"date": "junk"}, "x"]),
                     camp("No dates", status="draft"), camp("Swapped", start="2026-10-30", end="2026-10-25")]
        events = [{"data": {"title": "Follow up", "date": "2026-10-16", "campaign": "Dated"}}, {"data": {"title": "No date"}}]
        out, unscheduled = cv.collect_events(campaigns, events)
        self.assertEqual([u["title"] for u in unscheduled], ["No dates"])
        titles = sorted(e["title"] for e in out)
        self.assertEqual(titles, ["Dated", "Dated: Batch 1", "Follow up", "Swapped"])
        swapped = next(e for e in out if e["title"] == "Swapped")
        self.assertEqual((swapped["start"], swapped["end"]), (date(2026, 10, 25), date(2026, 10, 30)), "end before start is put right")
        self.assertEqual(next(e for e in out if e["title"] == "Follow up")["kind"], "event")

    def test_a_single_dated_campaign_is_a_one_day_bar(self):
        out, _ = cv.collect_events([camp("One", start="2026-10-20")], [])
        self.assertEqual(out[0]["start"], out[0]["end"])


class TestAgenda(unittest.TestCase):
    def test_labels_order_and_horizon(self):
        events = [ev("Later", "2026-11-20"), ev("Soon", "2026-10-17"), ev("Tomorrow thing", "2026-10-16"), ev("Today thing", "2026-10-15"),
                  ev("Running", "2026-10-10", "2026-10-25"), ev("Past", "2026-10-01", "2026-10-05"), ev("Far", "2027-03-01")]
        items = cv.agenda(events, TODAY)
        self.assertEqual([i["title"] for i in items], ["Running", "Today thing", "Tomorrow thing", "Soon", "Later"][:len(items)])
        when = {i["title"]: i["when"] for i in items}
        self.assertEqual(when["Today thing"], "Today")
        self.assertEqual(when["Tomorrow thing"], "Tomorrow")
        self.assertEqual(when["Running"], "Running until 25 Oct")
        self.assertEqual(when["Soon"], "Sat 17 Oct")
        self.assertNotIn("Past", when)
        self.assertNotIn("Far", when)

    def test_limit(self):
        events = [ev("E%d" % i, "2026-10-%02d" % (16 + i % 10)) for i in range(30)]
        self.assertEqual(len(cv.agenda(events, TODAY, limit=5)), 5)


if __name__ == "__main__":
    unittest.main()
