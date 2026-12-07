# -*- coding: utf-8 -*-
"""Leads / Campaigns redesign (2026-11-30): msg_view helpers aur naye pages."""
import json
import os
import sys
import tempfile
import unittest
from datetime import timedelta, timezone
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import app as console_app  # noqa: E402
import msg_view as mv  # noqa: E402

IST = timezone(timedelta(hours=5, minutes=30))
KEY = "test-api-key-0123456789abcdefgh"
ENG = {"wa_sent_times": ["2026-11-30T04:58:00Z"], "delivered_at": "2026-11-30T04:59:00Z", "read_at": "2026-11-30T05:10:00Z",
       "taps": [{"at": "2026-11-30T05:12:00Z", "label": "Yes <b>please</b>"}]}


class TestFacts(unittest.TestCase):
    def test_states(self):
        f = mv.facts({"status": "contacted"}, ENG, [])
        self.assertEqual([mv.matches(f, k) for k in ("new", "messaged", "delivered", "seen", "replied", "noreply", "failed")], [False, True, True, True, True, False, False])
        self.assertEqual(mv.short_state(f, IST)["label"], "Replied")
        self.assertEqual(mv.short_state(mv.facts({"status": "researched"}, None, []), IST)["label"], "Not messaged yet")
        failed = mv.facts({}, {"wa_sent_times": ["2026-11-30T04:58:00Z"], "failed": {"at": "2026-11-30T04:59:00Z", "code": 131049}}, [])
        self.assertEqual(mv.short_state(failed, IST)["label"], "Not delivered")

    def test_stop_is_not_a_reply(self):
        f = mv.facts({}, {"wa_sent_times": ["2026-11-30T04:58:00Z"], "taps": [{"at": "2026-11-30T05:00:00Z", "label": "STOP"}]}, [])
        self.assertTrue(f["stopped"])
        self.assertFalse(f["replied"])

    def test_an_automatic_greeting_is_not_a_reply(self):
        act = {"id": 1, "data": {"kind": "lead_reply", "at": "2026-11-30T05:00:00Z", "text": "X: Tapped or wrote: Thank you"}}
        f = mv.facts({"status": "contacted"}, {"wa_sent_times": ["2026-11-30T04:58:00Z"], "auto_greetings": ["2026-11-30T05:00:00Z"]}, [act])
        self.assertFalse(f["replied"])

    def test_chat_has_exact_words_and_never_counts_a_send_twice(self):
        msg = {"id": 1, "data": {"at": "2026-11-30T04:58:10Z", "body": "Hello A", "footer": "STOP", "buttons": ["Yes"]}}
        f = mv.facts({}, ENG, [], [msg])
        self.assertEqual(len(f["sent"]), 1)
        chat = mv.chat(f, [msg], IST)
        self.assertEqual([c["dir"] for c in chat], ["day", "out", "in"])
        self.assertEqual((chat[1]["body"], chat[1]["tick"], chat[1]["time"]), ("Hello A", "2blue", "10:28 am"))


class TestPages(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.app = console_app.create_app({"DB_PATH": os.path.join(self.tmp.name, "t.db"), "API_KEY": KEY, "SECRET_KEY": "x" * 40, "TESTING": True})
        self.c = self.app.test_client()
        with self.c.session_transaction() as s:
            s["owner"] = True
        self.camp = self.put("campaign", "camp-1", {"name": "Salon camp", "status": "active", "start": "2026-11-28", "product": "Web"})
        self.lead = self.put("lead", "lead-aaaaaa", {"name": "Salon A", "city": "Mehsana", "campaign_key": "camp-1", "engagement_key": "lead-aaaaaa", "status": "contacted", "researched": "2026-11-28"})
        self.put("lead", "lead-bbbbbb", {"name": "Salon B", "city": "Unjha", "campaign_key": "camp-1", "status": "researched", "researched": "2026-11-30"})
        self.put("engagement", "lead-aaaaaa", ENG)
        self.put("message", "msg-1", {"lead_key": "lead-aaaaaa", "lead": "Salon A", "at": "2026-11-30T04:58:00Z", "body": "નમસ્તે Salon A <script>x</script>", "buttons": ["હા"]})

    def tearDown(self):
        self.tmp.cleanup()

    def put(self, kind, key, data):
        r = self.c.post("/v1/entries", data=json.dumps({"type": kind, "key": key, "data": data}), content_type="application/json", headers={"Authorization": "Bearer " + KEY})
        self.assertIn(r.status_code, (200, 201), r.data)
        return r.get_json()["id"]

    def html(self, url):
        r = self.c.get(url)
        self.assertEqual(r.status_code, 200, url)
        text = r.get_data(as_text=True)
        self.assertNotIn("style=", text)
        self.assertNotIn("<script>x", text)
        return text

    def test_lead_page_shows_the_real_message_and_the_journey(self):
        h = self.html("/leads?lead=%d" % self.lead)
        for part in ('class="wa-chat"', "નમસ્તે Salon A &lt;script&gt;", 'class="stepper"', "Yes &lt;b&gt;please", "Replied", "Salon camp"):
            self.assertIn(part, h)

    def test_filters(self):
        self.assertNotIn("Salon B</strong>", self.html("/leads?msg=messaged"))
        self.assertNotIn("Salon A</strong>", self.html("/leads?msg=new"))
        self.assertNotIn("Salon A</strong>", self.html("/leads?city=Unjha"))
        self.assertIn("Salon A</strong>", self.html("/leads?day=2026-11-30&sort=recent"))
        self.html("/leads?msg=zzz&city=zzz&day=garbage&sort=x")

    def test_campaign_list_and_detail(self):
        h = self.html("/campaigns")
        self.assertIn('href="/campaigns/%d"' % self.camp, h)
        self.assertNotIn("cal-layout", h)
        d = self.html("/campaigns/%d?day=2026-11-30" % self.camp)
        for part in ("Total leads", "30 Nov 2026", "Leads found", "Salon A", "Salon B", "campaign=camp-1", "Start</span>"):
            self.assertIn(part, d)
        self.html("/campaigns/%d?day=0001-01-01&m=zzzz" % self.camp)
        self.assertEqual(self.c.get("/campaigns/99999").status_code, 404)


if __name__ == "__main__":
    unittest.main()
