# -*- coding: utf-8 -*-
"""Tests for the WhatsApp-style journey tracker: leads_view.journey / pipeline_stage (pure) and how /leads and / (Overview) show them.
Run from the repo root:  python -m unittest discover console/tests -v"""
import re
import sys
import unittest
from datetime import datetime, timedelta, timezone
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from test_console import ConsoleCase  # noqa: E402
import leads_view as lv  # noqa: E402

NOW = datetime(2026, 10, 16, 12, 0, 0, tzinfo=timezone.utc)      # fixed "now" so the "waiting for WhatsApp" rule is predictable


def ago(minutes):
    return (NOW - timedelta(minutes=minutes)).isoformat(timespec="seconds").replace("+00:00", "Z")


def group(result, key):
    return next((g for g in result["groups"] if g["key"] == key), None)


def states(result, key):
    return [s["state"] for s in group(result, key)["steps"]]


def labels(result, key):
    return [s["label"] for s in group(result, key)["steps"]]


def ticks(result):
    return {t["ch"]: t["glyph"] for t in result["ticks"]}


def wa_failed_email_delivered():
    """The first real case: Meta withheld the WhatsApp template (131049) but the email was delivered."""
    return {"level": "delivered", "sent_at": ago(300), "wa_sent_at": ago(300), "wa_sent_times": [ago(300)], "failed": {"at": ago(299), "code": 131049, "text": "Message failed"},
            "email": {"sent_at": ago(298), "status": "delivered", "event_at": ago(297), "count": 1, "sent_times": [ago(298)]}, "web": {"opens": 0}, "taps": [], "demo": None}


def wa_read_page_demo_yes():
    """The best case: read on WhatsApp, opened the page, watched most of the video, finished the demo with a yes, hand-off open."""
    return {"level": "hot", "sent_at": ago(900), "wa_sent_at": ago(900), "wa_sent_times": [ago(900)], "delivered_at": ago(899), "read_at": ago(880),
            "web": {"opens": 3, "first_open": ago(870), "last_open": ago(120), "mobile": True, "in_whatsapp": True, "video_played": True, "video_p25": True, "video_p50": True,
                    "video_p75": True, "video_end": False, "cta": ["cta_hero"], "cta_at": ago(860), "calc": False},
            "taps": [{"at": ago(859), "label": "Show me the demo"}, {"at": ago(840), "label": "Yes, contact me"}],
            "demo": {"started_at": ago(858), "updated_at": ago(830), "step": "cta", "status": "handed_off", "result": "yes", "reached_cta": True, "finished_at": ago(830)},
            "handoff": True, "stopped": False}


def email_only_bounced():
    return {"level": "failed", "sent_at": ago(120), "wa_sent_at": None, "wa_sent_times": [], "failed": None,
            "email": {"sent_at": ago(120), "status": "bounced", "event_at": ago(119), "count": 1, "sent_times": [ago(120)]}, "web": {"opens": 0}, "taps": [], "demo": None}


class TestJourneyPure(unittest.TestCase):
    def test_whatsapp_failed_131049_and_email_delivered(self):
        j = lv.journey(wa_failed_email_delivered(), now=NOW)
        self.assertEqual([g["key"] for g in j["groups"]], ["wa", "email", "page", "chat"])
        self.assertEqual(states(j, "wa"), ["done", "failed", "skipped"])
        self.assertEqual(labels(j, "wa"), ["Sent", "Delivered", "Read"])
        failed = group(j, "wa")["steps"][1]
        self.assertEqual(failed["glyph"], "x")
        self.assertIn("Meta did not deliver this marketing message", failed["detail"])
        self.assertIn("has not engaged with business messages recently", failed["detail"])
        self.assertEqual(group(j, "wa")["summary"], "Not delivered")
        self.assertEqual(states(j, "email"), ["done", "done", "pending", "pending"])
        self.assertIn("Mail apps often open emails by themselves", group(j, "email")["note"])
        self.assertEqual(states(j, "page"), ["pending"] * 4)
        self.assertEqual(states(j, "chat"), ["pending"] * 4)
        self.assertEqual(j["furthest_key"], "delivered")
        self.assertEqual(ticks(j), {"WA": "x", "Mail": "2", "Page": "-", "Demo": "-"})

    def test_whatsapp_read_then_page_then_demo_yes(self):
        j = lv.journey(wa_read_page_demo_yes(), now=NOW)
        self.assertEqual(states(j, "wa"), ["done", "done", "done"])
        self.assertEqual([s["glyph"] for s in group(j, "wa")["steps"]], ["1", "2", "2blue"])          # 1 grey tick, 2 grey ticks, 2 blue ticks
        self.assertEqual(group(j, "wa")["steps"][0]["at"], lv.ist_label(ago(900)))
        self.assertEqual(states(j, "page"), ["done", "done", "pending", "done"])
        page = group(j, "page")["steps"]
        self.assertEqual(page[0]["detail"], "3 times, from WhatsApp, on a phone")
        self.assertEqual(page[1]["detail"], "75% watched")
        self.assertEqual(states(j, "chat"), ["done", "done", "done", "done"])
        chat = group(j, "chat")["steps"]
        self.assertEqual(chat[2]["detail"], "Said yes, contact me")
        self.assertIn("Hand-off is open", chat[3]["detail"])
        self.assertEqual(j["furthest"], "Asked for a person")
        self.assertEqual(ticks(j), {"WA": "2blue", "Page": "dot", "Demo": "check"})                  # no email was sent: no Mail item

    def test_video_depth_words(self):
        for key, words in (("video_p25", "25% watched"), ("video_p50", "50% watched"), ("video_p75", "75% watched"), ("video_end", "Watched to the end")):
            j = lv.journey({"wa_sent_at": ago(60), "web": {"opens": 1, "video_played": True, key: True}}, now=NOW)
            self.assertEqual(group(j, "page")["steps"][1]["detail"], words)

    def test_email_only_and_bounced(self):
        j = lv.journey(email_only_bounced(), now=NOW)
        self.assertEqual([g["key"] for g in j["groups"]], ["email", "page", "chat"])            # no WhatsApp group: nothing was sent there
        self.assertEqual(states(j, "email"), ["done", "failed", "skipped", "skipped"])
        self.assertEqual(group(j, "email")["steps"][1]["detail"], "Bounced: that address does not accept mail")
        self.assertEqual(j["furthest_key"], "failed")
        self.assertEqual(ticks(j), {"Mail": "x", "Page": "-", "Demo": "-"})

    def test_email_ladder_opened_and_clicked_only_when_the_status_says_so(self):
        for status, expected in (("sent", ["done", "pending", "pending", "pending"]), ("delivered", ["done", "done", "pending", "pending"]),
                                 ("opened", ["done", "done", "done", "pending"]), ("clicked", ["done", "done", "done", "done"])):
            j = lv.journey({"email": {"sent_at": ago(90), "status": status, "event_at": ago(80)}}, now=NOW)
            self.assertEqual(states(j, "email"), expected, status)
        spam = lv.journey({"email": {"sent_at": ago(90), "status": "complained", "event_at": ago(80)}}, now=NOW)
        self.assertEqual(states(spam, "email"), ["done", "done", "failed"])
        self.assertEqual(group(spam, "email")["steps"][2]["detail"], "Marked our email as spam")
        self.assertEqual(spam["furthest_key"], "stopped")

    def test_nothing_sent_gives_no_groups(self):
        for nothing in ({}, None, "text", [], 5, True, {"level": "none"}, {"sent_at": None, "wa_sent_at": None, "email": None, "web": {"opens": 0}, "taps": [], "demo": None},
                        {"web": {"opens": 0, "video_played": False}, "taps": [], "demo": {}, "failed": {}}):
            j = lv.journey(nothing, now=NOW)
            self.assertEqual(j["groups"], [], repr(nothing))
            self.assertEqual(j["ticks"], [])
            self.assertEqual(j["furthest_key"], "none")

    def test_old_entry_with_only_sent_at_counts_as_a_whatsapp_send_but_not_when_email_exists(self):
        j = lv.journey({"sent_at": ago(10)}, now=NOW)
        self.assertEqual(states(j, "wa"), ["done", "pending", "pending"])
        j = lv.journey({"sent_at": ago(10), "email": {"sent_at": ago(10), "status": "sent"}}, now=NOW)
        self.assertIsNone(group(j, "wa"))

    def test_the_waiting_text_only_appears_after_a_long_silence(self):
        quiet = lv.journey({"wa_sent_at": ago(180)}, now=NOW)
        self.assertEqual(group(quiet, "wa")["steps"][1]["detail"], "Sent: waiting for WhatsApp to confirm delivery")
        fresh = lv.journey({"wa_sent_at": ago(5)}, now=NOW)
        self.assertEqual(group(fresh, "wa")["steps"][1]["detail"], "")
        self.assertEqual(states(fresh, "wa"), ["done", "pending", "pending"])

    def test_meta_codes_in_plain_english(self):
        cases = ((131049, "has not engaged with business messages recently"), ("131049", "has not engaged"), (131026, "not on WhatsApp, or an old app"),
                 (131050, "opted out of marketing messages"), (131047, "24-hour reply window is closed"), (130429, "WhatsApp could not deliver it (code 130429)"),
                 (None, "(code unknown)"), ("abc", "(code unknown)"), (True, "(code unknown)"), (10 ** 30, "(code unknown)"), (["x"], "(code unknown)"), ({}, "(code unknown)"))
        for code, fragment in cases:
            self.assertIn(fragment, lv.wa_fail_reason(code), repr(code))

    def test_a_stop_tap_is_its_own_failed_step_and_the_rest_is_not_reached(self):
        for label in ("STOP", "stop", "  Stop sending me messages"):
            j = lv.journey({"wa_sent_at": ago(100), "delivered_at": ago(99), "taps": [{"at": ago(50), "label": label}]}, now=NOW)
            chat = group(j, "chat")
            self.assertEqual(chat["steps"][-1]["label"], "Asked to stop")
            self.assertEqual(chat["steps"][-1]["state"], "failed")
            self.assertEqual(chat["steps"][0]["state"], "skipped", "a STOP is not a reply we count")
            self.assertTrue(all(s["state"] in ("skipped", "failed") for s in chat["steps"]))
            self.assertEqual(j["furthest_key"], "stopped")
            self.assertEqual(j["furthest"], "Asked to stop")
            self.assertEqual(ticks(j)["Demo"], "x")
            self.assertEqual(chat["summary"], "Asked to stop")
        again = lv.journey({"wa_sent_at": ago(100), "taps": [{"at": ago(50), "label": "Stopping by tomorrow"}]}, now=NOW)
        self.assertNotEqual(again["furthest_key"], "stopped")

    def test_a_demo_that_was_stopped_midway(self):
        j = lv.journey({"wa_sent_at": ago(100), "taps": [{"at": ago(60), "label": "Start demo"}],
                        "demo": {"started_at": ago(59), "updated_at": ago(50), "step": "q2", "status": "stopped", "result": "stopped"}}, now=NOW)
        self.assertEqual(states(j, "chat"), ["done", "done", "skipped", "skipped", "failed"])

    def test_a_demo_in_progress(self):
        j = lv.journey({"wa_sent_at": ago(100), "taps": [{"at": ago(60), "label": "Start demo"}], "demo": {"started_at": ago(59), "step": "q2", "status": "active", "result": None}}, now=NOW)
        chat = group(j, "chat")["steps"]
        self.assertEqual([s["state"] for s in chat], ["done", "done", "pending", "pending"])
        self.assertEqual(chat[2]["detail"], "Last step reached: q2")
        self.assertEqual(ticks(j)["Demo"], "dot")

    def test_several_sends_are_counted(self):
        j = lv.journey({"wa_sent_at": ago(500), "wa_sent_times": [ago(500), ago(20)], "email": {"sent_at": ago(400), "sent_times": [ago(400), ago(300), ago(30)], "status": "sent"}}, now=NOW)
        self.assertEqual(group(j, "wa")["steps"][0]["detail"], "Sent 2 times")
        self.assertEqual(group(j, "email")["steps"][0]["detail"], "Sent 3 times")

    def test_every_step_has_a_readable_aria_text(self):
        j = lv.journey(wa_read_page_demo_yes(), now=NOW)
        delivered = group(j, "wa")["steps"][1]
        self.assertEqual(delivered["aria"], "Delivered, " + lv.ist_label(ago(899)))
        pending = lv.journey({"wa_sent_at": ago(5)}, now=NOW)
        self.assertEqual(group(pending, "wa")["steps"][2]["aria"], "Read, not yet")
        failed = group(lv.journey(wa_failed_email_delivered(), now=NOW), "wa")["steps"]
        self.assertTrue(failed[1]["aria"].startswith("Delivered, failed"))
        self.assertEqual(failed[2]["aria"], "Read, not reached")

    def test_state_is_never_done_without_proof(self):
        proofless = [
            {"wa_sent_at": "not a time", "delivered_at": "xyz", "read_at": "", "email": {"sent_at": "nope", "status": "opened-ish"}},
            {"wa_sent_at": ago(5), "delivered_at": None, "read_at": None},
            {"web": {"opens": 0, "first_open": None, "video_played": False, "cta": [], "calc": False}, "wa_sent_at": ago(5)},
            {"wa_sent_at": ago(5), "taps": [{"label": ""}, {"at": ago(3)}, "text", None, 5], "demo": {"junk": 1}, "handoff": False, "stopped": False},
            {"wa_sent_at": ago(5), "web": {"opens": "7", "video_played": "yes", "calc": "true", "cta": "cta_hero", "mobile": "yes"}, "handoff": "yes", "stopped": "yes"},
        ]
        for data in proofless:
            j = lv.journey(data, now=NOW)
            done = {(g["key"], s["label"]) for g in j["groups"] for s in g["steps"] if s["state"] == "done"}
            self.assertLessEqual(done, {("wa", "Sent")}, repr(data))
            if group(j, "page"):
                self.assertEqual(states(j, "page"), ["pending"] * 4, repr(data))
            self.assertNotEqual(j["furthest_key"], "stopped", repr(data))
        # the only proof of a read is a real read time: Delivered / Read stay pending with just a send
        j = lv.journey({"wa_sent_at": ago(5)}, now=NOW)
        self.assertEqual(states(j, "wa"), ["done", "pending", "pending"])
        # a read time proves delivery too (a read message was delivered), but never the other way round
        j = lv.journey({"wa_sent_at": ago(5), "read_at": ago(2)}, now=NOW)
        self.assertEqual(states(j, "wa"), ["done", "done", "done"])
        j = lv.journey({"wa_sent_at": ago(5), "delivered_at": ago(4)}, now=NOW)
        self.assertEqual(states(j, "wa"), ["done", "done", "pending"])

    def test_pending_and_skipped_steps_carry_no_time_or_glyph(self):
        for data in (wa_failed_email_delivered(), wa_read_page_demo_yes(), email_only_bounced(), {"wa_sent_at": ago(5)}):
            for g in lv.journey(data, now=NOW)["groups"]:
                for s in g["steps"]:
                    self.assertIn(s["state"], ("done", "pending", "failed", "skipped"))
                    if s["state"] in ("pending", "skipped"):
                        self.assertEqual((s["at"], s["glyph"]), ("", ""), s)

    def test_hostile_huge_and_wrong_typed_values_never_crash(self):
        bomb = "<script>alert(1)</script>" + "x" * 5000
        hostile = [
            {"wa_sent_at": bomb, "wa_sent_times": bomb, "delivered_at": 12, "read_at": {"a": 1}, "failed": bomb, "email": bomb, "web": bomb, "taps": bomb, "demo": bomb, "handoff": bomb, "stopped": bomb},
            {"wa_sent_at": ago(5), "wa_sent_times": [bomb] * 500, "failed": {"at": bomb, "code": bomb}, "email": {"sent_at": bomb, "sent_times": [None, 5, bomb], "status": bomb, "count": bomb},
             "web": {"opens": bomb, "first_open": bomb, "cta": [bomb] * 500, "video_p25": bomb}, "taps": [{"label": bomb, "at": bomb}] * 500, "demo": {"step": bomb, "status": bomb, "result": bomb}},
            {"wa_sent_at": "9999-12-31T23:59:59Z", "delivered_at": "0001-01-01T00:00:00+14:00", "web": {"opens": float("inf")}, "taps": [{"label": float("nan")}], "failed": {"code": float("nan")}},
            {"web": {"opens": 10 ** 40, "first_open": ago(5)}, "email": {"count": -5, "status": None}, "demo": {"result": ["yes"], "started_at": 5}},
            {"wa_sent_at": ago(5), "failed": {"code": 10 ** 40, "at": None}, "taps": [[], {}, {"label": None}, {"label": ["x"]}], "wa_sent_times": [True, False, None]},
        ]
        for data in hostile:
            j = lv.journey(data, now=NOW)
            for g in j["groups"]:
                for s in g["steps"]:
                    self.assertLessEqual(len(s["detail"]), 200, s)
                    self.assertLessEqual(len(s["aria"]), 400)
                    self.assertLessEqual(len(s["at"]), 30)
            self.assertLessEqual(len(j["groups"]), 4)
        # the oversized label is clipped, never reproduced in full
        j = lv.journey({"wa_sent_at": ago(5), "taps": [{"at": ago(3), "label": bomb}]}, now=NOW)
        self.assertLessEqual(len(group(j, "chat")["steps"][0]["detail"]), 50)

    def test_ist_label_survives_impossible_dates(self):
        self.assertEqual(lv.ist_label("9999-12-31T23:59:59Z"), "")
        self.assertEqual(lv.ist_label("2026-13-45T99:00:00Z"), "")
        self.assertEqual(lv.ist_label(["x"]), "")
        self.assertEqual(lv.ist_label("2026-10-16T09:39:35Z"), "16 Oct, 3:09 PM")
        self.assertEqual(lv.ist_label("2026-10-16T09:39:35"), "16 Oct, 3:09 PM")             # no timezone written: treated as UTC


class TestPipelineStage(unittest.TestCase):
    def stage(self, status, eng=None, **lead):
        return lv.pipeline_stage(dict({"status": status}, **lead), eng)

    def test_each_lead_lands_in_exactly_one_stage(self):
        self.assertEqual(self.stage("researched"), "researched")
        self.assertEqual(self.stage("new", contacted=False), "researched")
        self.assertEqual(self.stage("contacted"), "contacted")
        self.assertEqual(self.stage("contacted", {"wa_sent_at": ago(5)}), "contacted")
        self.assertEqual(self.stage("contacted", {"wa_sent_at": ago(5), "delivered_at": ago(4)}), "delivered")
        self.assertEqual(self.stage("contacted", {"email": {"sent_at": ago(5), "status": "delivered"}}), "delivered")
        self.assertEqual(self.stage("contacted", {"wa_sent_at": ago(5), "read_at": ago(4)}), "delivered")
        self.assertEqual(self.stage("contacted", {"wa_sent_at": ago(5), "web": {"opens": 1}}), "engaged")
        self.assertEqual(self.stage("contacted", {"email": {"sent_at": ago(5), "status": "clicked"}}), "engaged")
        self.assertEqual(self.stage("contacted", {"wa_sent_at": ago(5), "taps": [{"at": ago(3), "label": "Hi"}]}), "replied")
        self.assertEqual(self.stage("contacted", wa_read_page_demo_yes()), "replied")
        self.assertEqual(self.stage("replied"), "replied")
        self.assertEqual(self.stage("interested"), "replied")
        self.assertEqual(self.stage("meeting"), "meeting")
        self.assertEqual(self.stage("won", wa_read_page_demo_yes()), "meeting")

    def test_engagement_beats_a_status_that_lags_behind(self):
        self.assertEqual(self.stage("researched", {"wa_sent_at": ago(5), "delivered_at": ago(4)}), "delivered")

    def test_closed_leads_are_counted_apart(self):
        for status in ("lost", "rejected", "do_not_contact"):
            self.assertEqual(self.stage(status), "closed")
        self.assertEqual(self.stage("contacted", {"wa_sent_at": ago(5), "taps": [{"at": ago(3), "label": "STOP"}]}), "closed")
        self.assertEqual(self.stage("contacted", {"email": {"sent_at": ago(5), "status": "complained"}}), "closed")

    def test_garbage_never_crashes(self):
        for lead, eng in ((None, None), ("x", "y"), ({"status": ["a"]}, {"web": "x"}), ({"status": "contacted", "contacted": {"a": 1}}, 5)):
            self.assertIn(lv.pipeline_stage(lead, eng), [key for key, _l, _s in lv.PIPELINE] + ["closed"])

    def test_counts_add_up(self):
        pairs = [({"status": "researched"}, None), ({"status": "contacted"}, {"wa_sent_at": ago(5)}), ({"status": "lost"}, None), ({"status": "meeting"}, None)]
        counts = lv.pipeline_counts(pairs)
        self.assertEqual(counts, {"researched": 1, "contacted": 1, "delivered": 0, "engaged": 0, "replied": 0, "meeting": 1, "closed": 1})


# ------------------------------------------------------------------------------------------------------------------------------ pages
def lead(name, slug=None, status="contacted", **extra):
    data = {"name": name, "city": "Ahmedabad", "product": "AI automation", "campaign": "C", "campaign_key": "c", "grade": "B", "status": status, "contacted": status != "researched"}
    if slug:
        data["page_url"] = "https://www.ivinfotech.com/campaign/" + slug
    data.update(extra)
    return data


class TestJourneyPages(ConsoleCase):
    def seed_four(self):
        ids = {}
        ids["brij"] = self.add("lead", lead("Brij Group", "brij-sandalwood-5mbzd3"), key="l1")["id"]
        self.add("engagement", wa_failed_email_delivered(), key="brij-sandalwood-5mbzd3")
        ids["pride"] = self.add("lead", lead("Pride Aura", "pride-aura-e6ph9g", status="replied"), key="l2")["id"]
        self.add("engagement", wa_read_page_demo_yes(), key="pride-aura-e6ph9g")
        ids["sun"] = self.add("lead", lead("Sunrise Traders", "sunrise-traders-q7x2lm"), key="l3")["id"]
        self.add("engagement", email_only_bounced(), key="sunrise-traders-q7x2lm")
        ids["fresh"] = self.add("lead", lead("Fresh Estates", "fresh-estates-a1b2c3"), key="l4")["id"]
        self.add("engagement", {"level": "sent", "wa_sent_at": ago(5), "wa_sent_times": [ago(5)], "sent_at": ago(5)}, key="fresh-estates-a1b2c3")
        return ids

    def test_the_journey_card_shows_failed_reason_ticks_and_the_mail_note(self):
        ids = self.seed_four()
        page = self.html("/leads?lead=%d" % ids["brij"])
        self.assertIn(">Journey<", page)
        self.assertIn("Furthest so far", page)
        self.assertIn("WhatsApp message", page)
        self.assertIn("Meta did not deliver this marketing message", page)
        self.assertIn('class="jreason"', page)
        self.assertIn('class="jstep st-failed"', page)
        self.assertIn('class="jstep st-skipped"', page)
        self.assertIn("Mail apps often open emails by themselves", page)
        self.assertIn('<span class="sr-only">Delivered, failed', page)                 # screen-reader text for the failed step
        self.assertLess(page.index(">Journey<"), page.index("Since we messaged them"), "the Journey card sits ABOVE the old card")

    def test_whatsapp_ticks_are_drawn_for_sent_delivered_and_read(self):
        ids = self.seed_four()
        page = self.html("/leads?lead=%d" % ids["pride"])
        self.assertIn('class="tick t1"', page)                                         # one tick (sent)
        self.assertIn('class="tick t2"', page)                                         # two grey ticks (delivered)
        self.assertIn('class="tick t2 blue"', page)                                    # two blue ticks (read)
        self.assertIn("75% watched", page)
        self.assertIn("Said yes, contact me", page)
        self.assertIn("Hand-off is open", page)
        self.assertIn("Asked for a person", page)

    @unittest.skip("old design, replaced 2026-11-30: see test_redesign.py")
    def test_every_row_has_a_text_labelled_strip(self):
        self.seed_four()
        page = self.html("/leads")
        self.assertIn('aria-label="WhatsApp: not delivered"', page)
        self.assertIn('aria-label="WhatsApp: read"', page)
        self.assertIn('aria-label="WhatsApp: sent"', page)
        self.assertIn('aria-label="Email: bounced"', page)
        self.assertIn('aria-label="Email: delivered"', page)
        self.assertIn('aria-label="Landing page: opened"', page)
        self.assertIn('aria-label="Demo: finished"', page)
        for word in ("WA", "Mail", "Page", "Demo"):
            self.assertIn('<span class="tk-ch" aria-hidden="true">%s</span>' % word, page)       # a visible text label, never colour alone
        self.assertEqual(page.count('class="ticks"'), 4)

    @unittest.skip("old design, replaced 2026-11-30: see test_redesign.py")
    def test_a_lead_nobody_messaged_has_no_journey_and_no_strip(self):
        lead_id = self.add("lead", lead("Researched Only", status="researched"), key="r1")["id"]
        page = self.html("/leads?lead=%d" % lead_id)
        self.assertNotIn(">Journey<", page)
        self.assertNotIn('class="ticks"', page)
        self.assertNotIn("class=\"jgroups\"", page)

    def test_hostile_text_is_escaped_and_no_inline_style_is_used(self):
        lead_id = self.add("lead", lead("Evil Co", "evil-co-abcdef"), key="e1")["id"]
        bad = {"wa_sent_at": ago(5), "wa_sent_times": [ago(5)], "taps": [{"at": ago(3), "label": "<script>alert(1)</script>"}, {"at": ago(2), "label": "<img src=x onerror=alert(1)>"}],
               "demo": {"started_at": ago(2), "step": "<b onmouseover=alert(1)>", "status": "active"}, "web": {"opens": 2}}
        self.add("engagement", bad, key="evil-co-abcdef")
        page = self.html("/leads?lead=%d" % lead_id)
        self.assertNotIn("<script>alert(1)</script>", page)
        self.assertNotIn("<img src=x", page)
        self.assertNotIn("<b onmouseover", page)
        self.assertIn("&lt;img src=x onerror=alert(1)&gt;", page)
        self.assertIn('class="jstep', page)
        # the console CSP is style-src 'self': an inline style="" would be blocked, so the new parts must not use any
        self.assertNotIn(' style="', page)
        self.assertNotIn(" onclick=", page)

    def test_a_huge_wrong_typed_entry_still_renders_the_pages(self):
        lead_id = self.add("lead", lead("Weird Co", "weird-co-abcdef"), key="w1")["id"]
        self.add("engagement", {"wa_sent_at": "9999-12-31T23:59:59Z", "delivered_at": ["x"], "failed": "yes", "email": "bad", "web": {"opens": "lots", "cta": "x"}, "taps": "tap", "demo": 5,
                                "level": "hot", "headline": "h"}, key="weird-co-abcdef")
        self.assertIn("Weird Co", self.html("/leads?lead=%d" % lead_id))
        self.assertIn("Pipeline", self.html("/"))


class TestPipelinePages(ConsoleCase):
    def counts(self, page):
        found = re.findall(r'<span class="pipe-label">([^<]+)</span></span>\s*<span class="pipe-count num">(\d+)</span>', page)
        return {label: int(n) for label, n in found}

    def seed(self):
        self.add("lead", lead("Researched Only", status="researched"), key="r1")
        for i, (name, eng) in enumerate((("Sent Co", {"wa_sent_at": ago(5)}), ("Sent Co Two", {"wa_sent_at": ago(6)}), ("Delivered Co", {"wa_sent_at": ago(9), "delivered_at": ago(8)}),
                                         ("Engaged Co", {"wa_sent_at": ago(9), "delivered_at": ago(8), "web": {"opens": 1}}),
                                         ("Replied Co", {"wa_sent_at": ago(9), "taps": [{"at": ago(3), "label": "Hi"}]}))):
            slug = "pipe-%d-abcdef" % i
            self.add("lead", lead(name, slug), key="p%d" % i)
            self.add("engagement", eng, key=slug)
        self.add("lead", lead("Meeting Co", status="meeting"), key="m1")
        self.add("lead", lead("Lost Co", status="lost"), key="x1")

    def test_the_overview_pipeline_tile_counts_each_lead_once(self):
        self.seed()
        page = self.html("/")
        self.assertIn("Pipeline", page)
        self.assertEqual(self.counts(page), {"Researched": 1, "Contacted": 2, "Delivered": 1, "Engaged": 1, "Replied": 1, "Meeting or later": 1})
        self.assertIn("7 leads in the pipeline", page)
        self.assertIn("1 closed", page)
        self.assertIn('href="/leads?stage=delivered"', page)
        self.assertIn('href="/leads?stage=closed"', page)
        self.assertEqual(len(re.findall(r'<progress class="bar" max="100" value="\d+" aria-label="[^"]+: \d+ of 7 leads">', page)), 6)
        self.assertNotIn(' style="', page)

    def test_a_stage_with_nobody_in_it_is_not_a_link(self):
        self.add("lead", lead("Researched Only", status="researched"), key="r1")
        page = self.html("/")
        self.assertIn('href="/leads?stage=researched"', page)
        self.assertNotIn('href="/leads?stage=delivered"', page)
        self.assertEqual(self.counts(page)["Delivered"], 0)

    def test_the_overview_without_leads_says_so_and_the_existing_tiles_stay(self):
        page = self.html("/")
        self.assertIn("No leads in the pipeline yet", page)
        for existing in ("Leads found", "Outreached", "Replies", "Engaged", "Leads found, day by day"):
            self.assertIn(existing, page)

    @unittest.skip("old design, replaced 2026-11-30: see test_redesign.py")
    def test_clicking_a_number_opens_exactly_those_leads(self):
        self.seed()
        page = self.html("/leads?stage=delivered")
        self.assertIn("Delivered Co", page)
        for other in ("Sent Co", "Engaged Co", "Replied Co", "Meeting Co", "Lost Co", "Researched Only"):
            self.assertNotIn("<strong>%s</strong>" % other, page)
        self.assertIn('<span class="kicker">Stage</span><span class="chip-link" aria-current="true">Delivered</span>', page)
        self.assertIn("Clear filters", page)
        closed = self.html("/leads?stage=closed")
        self.assertIn("<strong>Lost Co</strong>", closed)
        self.assertNotIn("<strong>Delivered Co</strong>", closed)

    def test_an_unknown_stage_is_ignored(self):
        self.seed()
        page = self.html("/leads?stage=<script>")
        self.assertIn("<strong>Delivered Co</strong>", page)
        self.assertIn("<strong>Lost Co</strong>", page)
        self.assertNotIn("<script>", page)

    def test_the_tile_and_the_filter_agree_for_every_stage(self):
        self.seed()
        overview = self.counts(self.html("/"))
        names = {"Researched": "researched", "Contacted": "contacted", "Delivered": "delivered", "Engaged": "engaged", "Replied": "replied", "Meeting or later": "meeting"}
        for label, n in overview.items():
            page = self.html("/leads?stage=" + names[label])
            self.assertEqual(len(re.findall(r'class="lead-item"', page)), n, label)


class TestReviewFixes(unittest.TestCase):
    """Findings of the independent review of 2026-10-19."""

    def test_an_email_open_is_a_grey_tick_never_the_blue_read_tick(self):
        j = lv.journey({"sent_at": ago(100), "email": {"status": "opened", "sent_at": ago(100), "event_at": ago(99), "delivered_at": ago(99)}}, now=NOW)
        mail = group(j, "email")
        opened = [s for s in mail["steps"] if s["label"] == "Opened"][0]
        self.assertEqual((opened["state"], opened["glyph"]), ("done", "2"))
        self.assertEqual(mail["chip"], "idle")
        self.assertEqual(ticks(j)["Mail"], "2")
        self.assertIn("does not prove it was read", mail["note"])

    def test_a_lead_that_nothing_reached_is_not_counted_as_contacted(self):
        dead = {"level": "failed", "wa_sent_at": ago(100), "failed": {"at": ago(99), "code": 131026}, "email": {"status": "bounced", "sent_at": ago(98)}}
        self.assertEqual(lv.pipeline_stage({"status": "contacted", "contacted": True}, dead), "researched")
        working = {"level": "delivered", "wa_sent_at": ago(100), "failed": {"at": ago(99), "code": 131049}, "email": {"status": "delivered", "sent_at": ago(98)}}
        self.assertEqual(lv.pipeline_stage({"status": "contacted", "contacted": True}, working), "delivered")

    def test_stop_is_recognised_for_real_requests_but_not_for_ordinary_sentences(self):
        for label in ("STOP", "stop", "Stop.", "  Stop sending me messages", "unsubscribe", "Stop messaging us please"):
            self.assertTrue(lv.STOP_RE.match(label), label)
        for label in ("Stop by tomorrow", "Stopping by", "Don't stop the demo", "Yes, send the demo", "Bus stop near the site"):
            self.assertFalse(lv.STOP_RE.match(label), label)


if __name__ == "__main__":
    unittest.main()
