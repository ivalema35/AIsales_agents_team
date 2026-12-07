# -*- coding: utf-8 -*-
"""Tests for the live 'Needs your attention' and 'Coming up' tiles on the Overview (2026-10-22): they are built from the lead / engagement / sent-activity
entries, so they update by themselves (the stale 5-day-old handoffs were the reason). Run from the repo root:  python -m unittest discover console/tests -v"""
import sys
import unittest
from datetime import datetime, timedelta, timezone
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from test_console import ConsoleCase  # noqa: E402
import leads_view as lv  # noqa: E402

NOW = datetime(2026, 10, 22, 12, 0, tzinfo=timezone.utc)


def iso(dt):
    return dt.astimezone(timezone.utc).isoformat(timespec="seconds")


def lead(i, name, slug=None, status="contacted", **extra):
    data = {"name": name, "status": status, "page_url": "https://www.ivinfotech.com/campaign/%s" % (slug or "lead-%s-abcdef" % i)}
    data.update(extra)
    return {"id": i, "data": data}


def eng(slug, **data):
    return {"key": slug, "data": data}


def mail_sent(days_ago):
    return {"email": {"sent_at": iso(NOW - timedelta(days=days_ago)), "sent_times": [iso(NOW - timedelta(days=days_ago))], "status": "delivered"}}


class TestBuildAttention(unittest.TestCase):
    def build(self, leads, engagements=(), sent=None):
        by_slug = {e["key"]: e for e in engagements}
        return lv.build_attention(leads, by_slug, sent or {}, now=NOW)

    def test_a_reply_comes_first_then_hot_then_follow_ups(self):
        leads = [lead(1, "Due Lead"), lead(2, "Hot Lead"), lead(3, "Reply Lead")]
        engs = [eng("lead-1-abcdef", level="delivered", **mail_sent(5)),
                eng("lead-2-abcdef", level="hot", headline="Opened the page 3 times.", **mail_sent(1)),
                eng("lead-3-abcdef", level="engaged", headline="Asked for a person.", handoff=True, **mail_sent(2))]
        items = self.build(leads, engs)["items"]
        self.assertEqual([(i["kind"], i["name"]) for i in items], [("reply", "Reply Lead"), ("hot", "Hot Lead"), ("due", "Due Lead")])

    def test_a_follow_up_is_due_after_three_days_without_a_reaction(self):
        leads = [lead(1, "Fresh"), lead(2, "Old")]
        engs = [eng("lead-1-abcdef", level="delivered", **mail_sent(1)), eng("lead-2-abcdef", level="delivered", **mail_sent(4))]
        out = self.build(leads, engs)
        self.assertEqual([i["name"] for i in out["items"]], ["Old"])
        due = {f["name"]: f["due"] for f in out["followups"]}
        self.assertEqual(due["Fresh"], NOW - timedelta(days=1) + timedelta(days=3))
        self.assertEqual(sorted(due), ["Fresh", "Old"])

    def test_a_manual_whatsapp_counts_as_a_touch_even_without_an_engagement_card(self):
        out = self.build([lead(1, "Manual Lead")], sent={"manual lead": [NOW - timedelta(days=5)]})
        self.assertEqual([i["kind"] for i in out["items"]], ["due"])
        self.assertEqual(len(out["followups"]), 1)

    def test_a_stop_request_is_flagged_and_never_followed_up(self):
        out = self.build([lead(1, "Stopper")], [eng("lead-1-abcdef", level="sent", stopped=True, **mail_sent(6))])
        self.assertEqual([i["kind"] for i in out["items"]], ["stop"])
        self.assertEqual(out["followups"], [])

    def test_closed_and_meeting_leads_are_left_out(self):
        leads = [lead(1, "Lost", status="lost"), lead(2, "Won", status="won"), lead(3, "Call", status="meeting"), lead(4, "No", status="do_not_contact")]
        engs = [eng("lead-%d-abcdef" % i, level="delivered", **mail_sent(9)) for i in (1, 2, 3, 4)]
        out = self.build(leads, engs)
        self.assertEqual((out["items"], out["followups"]), ([], []))

    def test_a_lead_that_was_never_messaged_has_nothing(self):
        out = self.build([lead(1, "Researched Only", status="researched")])
        self.assertEqual((out["items"], out["followups"]), ([], []))

    def test_a_failed_delivery_is_flagged_but_not_followed_up(self):
        out = self.build([lead(1, "Bounced")], [eng("lead-1-abcdef", level="failed", headline="Neither the WhatsApp message nor the email could be delivered.", **mail_sent(2))])
        self.assertEqual([i["kind"] for i in out["items"]], ["failed"])

    def test_short_name_uses_the_project_part(self):
        self.assertEqual(lv.short_name("Shyamal Group - Shyamal Park Lane"), "Shyamal Park Lane")
        self.assertEqual(lv.short_name("Brij Group"), "Brij Group")

    def test_garbage_in_the_data_does_not_crash(self):
        weird = [{"id": 1, "data": {"name": "Weird", "status": 7, "page_url": None}}, {"id": 2, "data": "nope"}, {"id": 3, "data": {"name": ""}}]
        out = lv.build_attention(weird, {"x": {"data": "garbage"}}, {}, now=NOW)
        self.assertEqual(out["items"], [])


class TestOverviewTiles(ConsoleCase):
    def push(self, etype, key, data, when=None):
        body = {"type": etype, "key": key, "data": data}
        if when:
            body["created_at"] = iso(when)
        r = self.api("post", "/v1/entries", body)
        self.assertIn(r.status_code, (200, 201), r.get_data(as_text=True))

    @unittest.skip("old design, replaced 2026-11-30: see test_redesign.py")
    def test_the_campaigns_table_counts_its_leads_live(self):
        self.push("campaign", "c1", {"name": "Camp One", "status": "active", "leads": 1})
        for i in range(3):
            self.push("lead", "cl%d" % i, {"name": "L%d" % i, "campaign": "Camp One", "campaign_key": "c1"})
        page = self.html("/campaigns?view=list")
        self.assertRegex(page, r'data-label="Leads" class="r num"><a class="plain" href="[^"]*">3</a>')


if __name__ == "__main__":
    unittest.main()
