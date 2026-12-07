# -*- coding: utf-8 -*-
"""Tests for engagement_sync.push_to_pages and its helpers: the live facts reach the pages the owner looks at (lead status, activity feed, campaign Sent / Replies) and
a stale card is removed. The console API is replaced by an in-memory fake. Covers the findings of the independent review of 2026-10-17.
Run from the repo root:  python -m unittest agent.tests.test_engagement_pages -v"""
import re
import sys
import unittest
from pathlib import Path
from unittest import mock

sys.path.insert(0, str(Path(__file__).resolve().parent))
from test_engagement_sync import E, NOW, PRIDE, at, email_row, read_pride, send_row  # noqa: E402


class FakeConsole:
    """The console API in memory: GET list by type (+ key filter, newest `limit` only), POST upsert by (type, key) with created_at, PATCH shallow merge, DELETE."""

    def __init__(self):
        self.rows, self.next_id, self.calls, self.bodies = [], 1, [], []

    def add(self, etype, key, data):
        self.rows.append({"id": self.next_id, "type": etype, "key": key, "data": dict(data), "created_at": "2026-10-17T03:00:00+00:00"})
        self.next_id += 1
        return self.rows[-1]

    def __call__(self, method, path, body=None):
        self.calls.append((method, path))
        if body is not None:
            self.bodies.append((method, body))
        m = re.match(r"^/v1/entries\?type=(\w+)(?:&key=([^&]+))?(?:&limit=(\d+))?(?:&offset=(\d+))?", path)
        if method == "GET" and m:
            items = [r for r in self.rows if r["type"] == m.group(1) and (not m.group(2) or r["key"] == m.group(2))]
            limit, offset = int(m.group(3) or 100), int(m.group(4) or 0)
            return 200, {"items": list(reversed(items))[offset:offset + min(limit, 500)]}            # newest first and at most 500 per page, like the console
        if method == "POST":
            hit = next((r for r in self.rows if r["type"] == body["type"] and r["key"] == body.get("key")), None)
            if hit:
                hit["data"] = body["data"]
                return 200, hit
            row = self.add(body["type"], body.get("key"), body["data"])
            row["created_at"] = body.get("created_at") or row["created_at"]
            return 201, row
        m = re.match(r"^/v1/entries/(\d+)$", path)
        if m:
            row = next((r for r in self.rows if r["id"] == int(m.group(1))), None)
            if not row:
                return 404, {}
            if method == "PATCH":
                row["data"].update(body["data"])
                return 200, row
            if method == "DELETE":
                self.rows.remove(row)
                return 200, {"ok": True}
        return 400, {}

    def of(self, etype):
        return [r for r in self.rows if r["type"] == etype]

    def writes(self):
        return [c for c in self.calls if c[0] != "GET"]


def lead_info(entry_id, status="researched", contacted=False, campaign_key="c1", last_touch=None, next_step=None):
    return {"lead": "Brij Group", "numbers": set(), "emails": set(), "lead_key": "k", "entry_id": entry_id, "status": status, "contacted": contacted,
            "campaign_key": campaign_key, "last_touch": last_touch, "next_step": next_step}


def tap(minutes, label="Yes, send the demo"):
    return {"at": E.iso(at(minutes)), "label": label}


class PagesCase(unittest.TestCase):
    def setUp(self):
        self.fake = FakeConsole()
        patcher = mock.patch.object(E, "console_call", self.fake)
        patcher.start()
        self.addCleanup(patcher.stop)
        self.camp = self.fake.add("campaign", "c1", {"name": "AI automation - Gujarat real estate", "status": "active", "sent": 0, "replies": 0})
        self.lead = self.fake.add("lead", "re-brij", {"name": "Brij Group", "status": "researched", "contacted": False})

    def card(self, rows, email=None, taps=None, **web):
        info = read_pride(rows, email)
        info["taps"] = taps or []
        w = E.summarise_web([], E.parse_iso(info["sent_at"]))
        w.update(web)
        return E.assemble(PRIDE, {"lead": "Brij Group", "lead_key": "k"}, info, w, NOW)

    def run_push(self, summaries, leads=None, slugs=None, **kw):
        leads = leads or {PRIDE: lead_info(self.lead["id"])}
        E.push_to_pages(slugs or [PRIDE], leads, summaries, **kw)

    def wa_card(self, **kw):
        return self.card([send_row(at(0), "Pride Group", "2111", "wamid.P1")], **kw)


class TestSignals(PagesCase):
    def test_signals_carry_a_machine_kind_for_the_facts_that_matter(self):
        card = self.card([send_row(at(0), "Pride Group", "2111", "wamid.P1"), (at(0.1), "Pride Group", "wa_failed", "x", {"wamid": "wamid.P1", "error_code": 131049, "error": "x"})],
                         [email_row("delivered", minutes=-1)])
        kinds = sorted(s["kind"] for s in card["signals"] if s.get("kind"))
        self.assertEqual(kinds, sorted(["email_sent", "email_delivered", "template_sent", "wa_failed"]))

    def test_every_send_is_its_own_signal(self):
        card = self.card([send_row(at(0), "Pride Group", "2111", "wamid.P1"), send_row(at(30), "Pride Group", "2111", "wamid.P2")],
                         [email_row("delivered", minutes=1), email_row("delivered", minutes=2)])
        kinds = [s["kind"] for s in card["signals"] if s.get("kind") in ("email_sent", "template_sent")]
        self.assertEqual(sorted(kinds), ["email_sent", "email_sent", "template_sent", "template_sent"])

    def test_a_stop_tap_is_not_a_reply_signal(self):
        card = self.wa_card(taps=[tap(5, "STOP"), tap(6, "Stop")])
        self.assertFalse(any(s.get("kind") == "lead_reply" for s in card["signals"]))
        self.assertTrue(any("STOP" in s["text"] for s in card["signals"]))               # the card timeline still lists it


class TestStatus(PagesCase):
    def test_the_lead_moves_from_researched_to_contacted_and_never_back(self):
        card = self.wa_card()
        self.run_push({PRIDE: card})
        self.assertEqual((self.lead["data"]["status"], self.lead["data"]["contacted"]), ("contacted", True))
        self.assertEqual(self.lead["data"]["last_touch"], card["sent_at"])
        self.lead["data"]["status"] = "meeting"
        self.run_push({PRIDE: card}, {PRIDE: lead_info(self.lead["id"], status="meeting", contacted=True)})
        self.assertEqual(self.lead["data"]["status"], "meeting")                       # a human-set later stage is never touched

    def test_a_real_reply_makes_it_replied_but_a_click_alone_does_not(self):
        replied = self.wa_card(taps=[tap(5)])
        self.run_push({PRIDE: replied}, {PRIDE: lead_info(self.lead["id"], status="contacted", contacted=True)})
        self.assertEqual(self.lead["data"]["status"], "replied")
        clicked = dict(self.wa_card(), level="hot")                                    # hot from an email / page click, nobody wrote
        self.assertFalse(E.real_reply(clicked))
        self.assertEqual(E.lead_patch(lead_info(1, status="contacted", contacted=True, last_touch=clicked["sent_at"], next_step=E.clip_next(clicked["next"])), clicked), None)

    def test_a_later_human_status_is_never_moved_backwards(self):
        replied = self.wa_card(taps=[tap(5)])
        for later in ("interested", "meeting", "won"):
            patch = E.lead_patch(lead_info(1, status=later, contacted=True), replied) or {}
            self.assertNotIn("status", patch, later)

    def test_unknown_or_blocking_statuses_are_left_alone(self):
        replied = self.wa_card(taps=[tap(5)])
        for status in ("hold", "rejected", "do_not_contact", "lost", "something_the_agent_invented"):
            patch = E.lead_patch(lead_info(1, status=status), replied) or {}
            self.assertNotIn("status", patch, status)

    def test_a_stop_means_do_not_contact_except_for_won_or_meeting(self):
        stopped = dict(self.wa_card(), level="stopped")
        self.assertEqual(E.lead_patch(lead_info(1, status="contacted", contacted=True), stopped)["status"], "do_not_contact")
        self.assertEqual(E.lead_patch(lead_info(1, status="replied", contacted=True), stopped)["status"], "do_not_contact")
        self.assertNotIn("status", E.lead_patch(lead_info(1, status="meeting", contacted=True), stopped) or {})
        self.assertNotIn("status", E.lead_patch(lead_info(1, status="rejected"), stopped) or {})

    def test_nothing_is_marked_contacted_when_every_channel_failed(self):
        dead = self.card([send_row(at(0), "Pride Group", "2111", "wamid.P1"), (at(0.1), "Pride Group", "wa_failed", "x", {"wamid": "wamid.P1", "error_code": 131026, "error": "x"})],
                         [email_row("bounced")])
        self.assertEqual(dead["level"], "failed")
        patch = E.lead_patch(lead_info(1), dead) or {}
        self.assertNotIn("status", patch)
        self.assertNotIn("contacted", patch)

    def test_the_next_step_is_kept_fresh_and_clipped_at_a_word(self):
        card = dict(self.wa_card(), next="word " * 80)
        patch = E.lead_patch(lead_info(1, status="contacted", contacted=True, last_touch=card["sent_at"]), card)
        self.assertLessEqual(len(patch["next_step"]), 160)
        self.assertTrue(patch["next_step"].endswith("..."))
        self.assertEqual(E.clip_next("short sentence."), "short sentence.")


class TestActivity(PagesCase):
    def test_activity_lines_get_the_real_time_of_the_send_and_are_not_added_twice(self):
        card = self.card([send_row(at(0), "Pride Group", "2111", "wamid.P1"), (at(1), "Pride Group", "wa_delivered", "x", {"wamid": "wamid.P1"})], [email_row("delivered", minutes=5)])
        self.run_push({PRIDE: card})
        acts = self.fake.of("activity")
        self.assertEqual(sorted(a["data"]["kind"] for a in acts), ["email_delivered", "email_sent", "template_sent", "wa_delivered"])
        self.assertTrue(all(a["data"]["text"].startswith("Brij Group: ") and a["data"]["campaign"] == "AI automation - Gujarat real estate" for a in acts))
        self.assertEqual(next(a for a in acts if a["data"]["kind"] == "template_sent")["created_at"], E.iso(at(0)))
        self.run_push({PRIDE: card})
        self.assertEqual(len(self.fake.of("activity")), 4)

    def test_an_email_event_without_a_known_time_is_not_backdated(self):
        card = self.card([], [dict(email_row("bounced", minutes=-600), event_at=None)])           # a row from the pushed file: Resend's API gives no event time
        self.run_push({PRIDE: card})
        bodies = {b["data"]["kind"]: b for m, b in self.fake.bodies if m == "POST"}
        self.assertEqual(bodies["email_sent"]["created_at"], E.iso(at(-600)))
        self.assertNotIn("created_at", bodies["email_bounced"])                        # the row gets the time we first saw it

    def test_an_email_event_with_a_webhook_time_uses_that_exact_time(self):
        row = dict(email_row("opened", minutes=0), event_at=E.iso(at(95)), delivered_at=E.iso(at(2)))
        card = self.card([], [row])
        self.run_push({PRIDE: card})
        bodies = {b["data"]["kind"]: b for m, b in self.fake.bodies if m == "POST"}
        self.assertEqual(bodies["email_opened"]["created_at"], E.iso(at(95)))
        self.assertEqual(bodies["email_delivered"]["created_at"], E.iso(at(2)))
        self.assertEqual(bodies["email_sent"]["created_at"], E.iso(at(0)))

    def test_one_row_per_send_and_one_per_lead_for_everything_else(self):
        card = self.card([send_row(at(0), "Pride Group", "2111", "wamid.P1"), send_row(at(30), "Pride Group", "2111", "wamid.P2")], [email_row("delivered", minutes=1)],
                         taps=[tap(5), tap(6, "Budget"), tap(7, "3 BHK")])
        self.run_push({PRIDE: card})
        kinds = sorted(a["data"]["kind"] for a in self.fake.of("activity"))
        self.assertEqual(kinds.count("template_sent"), 2)
        self.assertEqual(kinds.count("lead_reply"), 1)
        self.assertEqual(kinds.count("email_sent"), 1)

    def test_keys_do_not_move_when_the_story_grows(self):
        first = self.wa_card(first_open=E.iso(at(10)), last_open=E.iso(at(10)), opens=1, video_played=True, calc=True, in_whatsapp=False)
        self.run_push({PRIDE: first})
        n = len(self.fake.of("activity"))
        grown = self.wa_card(first_open=E.iso(at(10)), last_open=E.iso(at(90)), opens=3, video_played=True, video_end=True, calc=True, in_whatsapp=True)
        self.run_push({PRIDE: grown}, {PRIDE: lead_info(self.lead["id"], status="contacted", contacted=True, last_touch=grown["sent_at"], next_step=E.clip_next(grown["next"]))})
        self.assertEqual(len(self.fake.of("activity")), n)                               # same facts, later times / longer text: nothing new

    def test_an_old_row_past_the_list_window_is_not_rewritten(self):
        card = self.wa_card()
        self.run_push({PRIDE: card})
        row = self.fake.of("activity")[0]
        for i in range(520):                                                            # 520 newer rows push the old one out of the newest-500 window
            self.fake.add("activity", "filler-%d" % i, {"kind": "x"})
        self.fake.calls.clear()
        self.fake.bodies.clear()
        self.run_push({PRIDE: card}, {PRIDE: lead_info(self.lead["id"], status="contacted", contacted=True, last_touch=card["sent_at"], next_step=E.clip_next(card["next"]))})
        self.assertEqual([m for m, _ in self.fake.bodies if m == "POST"], [])
        self.assertEqual(row["data"]["kind"], "template_sent")

    def test_the_kinds_are_the_ones_the_console_counts(self):
        sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "console"))
        import app as console_app
        self.assertTrue({"email_sent", "template_sent"} <= console_app.SENT_KINDS)
        self.assertIn("lead_reply", console_app.REPLY_KINDS)

    def test_helpers_skip_signals_without_a_kind_or_time(self):
        self.assertEqual(E.activity_rows("s", "L", "C", {"signals": [{"at": "2026-10-17T00:00:00Z", "text": "x"}, {"kind": "page_opened"}]}), [])


class TestCampaign(PagesCase):
    def test_totals_count_messages_but_replies_count_leads(self):
        rows = [send_row(at(0), "Pride Group", "2111", "wamid.P1"), (at(0.1), "Pride Group", "wa_failed", "x", {"wamid": "wamid.P1", "error_code": 131049, "error": "x"})]
        card = self.card(rows, [email_row("delivered", minutes=1), email_row("bounced", minutes=2)], taps=[tap(9), tap(10, "Budget"), tap(11, "3 BHK"), tap(12, "Evening")], opens=2)
        other = self.card([], [email_row("bounced")])
        totals = E.campaign_totals([card, other])
        self.assertEqual(totals, {"sent": 4, "delivered": 1, "failed": 2, "replies": 1, "page_opens": 2})     # four taps by one lead = ONE reply
        self.run_push({PRIDE: card})
        self.assertEqual((self.camp["data"]["sent"], self.camp["data"]["replies"]), (3, 1))

    def test_a_lead_that_only_said_stop_is_not_a_reply(self):
        self.assertEqual(E.campaign_totals([self.wa_card(taps=[tap(5, "STOP")])])["replies"], 0)

    def test_each_lead_goes_to_one_campaign_never_a_guess(self):
        self.fake.add("campaign", "c2", {"name": "Other", "status": "active"})
        self.run_push({PRIDE: self.wa_card()}, {PRIDE: lead_info(self.lead["id"], campaign_key="")})         # no key + two active campaigns: unresolved
        self.assertEqual((self.camp["data"]["sent"], self.fake.of("campaign")[1]["data"].get("sent")), (0, None))
        self.run_push({PRIDE: self.wa_card()}, {PRIDE: lead_info(self.lead["id"], campaign_key="c2")})
        self.assertEqual((self.camp["data"]["sent"], self.fake.of("campaign")[1]["data"]["sent"]), (0, 1))

    def test_a_single_active_campaign_is_used_when_the_lead_has_no_key(self):
        self.run_push({PRIDE: self.wa_card()}, {PRIDE: lead_info(self.lead["id"], campaign_key="")})
        self.assertEqual(self.camp["data"]["sent"], 1)


class TestSafety(PagesCase):
    def test_a_stale_card_of_a_lead_that_was_never_messaged_is_removed(self):
        self.fake.add("engagement", PRIDE, {"level": "delivered"})
        self.fake.add("engagement", "somebody-elses-slug", {"level": "sent"})
        self.run_push({}, slugs=[PRIDE])
        self.assertEqual([r["key"] for r in self.fake.of("engagement")], ["somebody-elses-slug"])

    def test_nothing_is_deleted_or_overwritten_from_a_partial_picture(self):
        self.fake.add("engagement", PRIDE, {"level": "delivered"})
        self.camp["data"]["sent"] = 50
        self.run_push({}, slugs=[PRIDE], leads_complete=False)
        self.assertEqual(len(self.fake.of("engagement")), 1)
        self.run_push({PRIDE: self.wa_card()}, leads_complete=False)
        self.assertEqual(self.camp["data"]["sent"], 50)                                  # the totals would have come from a lead list that hit the API limit
        self.run_push({}, slugs=[PRIDE], allow_delete=False)                             # the email file was missing or unreadable
        self.assertEqual(len(self.fake.of("engagement")), 1)

    def test_a_second_run_changes_nothing(self):
        card = self.wa_card()
        self.run_push({PRIDE: card})
        self.fake.calls.clear()
        self.run_push({PRIDE: card}, {PRIDE: lead_info(self.lead["id"], status="contacted", contacted=True, last_touch=card["sent_at"], next_step=E.clip_next(card["next"]))})
        self.assertEqual(self.fake.writes(), [])

    def test_the_json_file_check_tells_missing_from_empty(self):
        import tempfile
        with tempfile.TemporaryDirectory() as tmp:
            good, bad = Path(tmp) / "good.json", Path(tmp) / "bad.json"
            good.write_text('{"emails": []}', encoding="utf-8")
            bad.write_text("{nope", encoding="utf-8")
            self.assertTrue(E.json_file_ok(str(good)))
            self.assertFalse(E.json_file_ok(str(bad)))
            self.assertFalse(E.json_file_ok(str(Path(tmp) / "missing.json")))



class TestEmailEvents(unittest.TestCase):
    """rows_from_events / merge_email_rows: the Resend webhook entries become email rows with real times, merged with the pushed file."""

    def ev(self, kind, minutes, email_id="em_1", to="Lead@Example.com"):
        return {"data": {"type": kind, "email_id": email_id, "to": to, "at": E.iso(at(minutes)), "source": "resend"}}

    def test_the_strongest_event_wins_and_times_are_real(self):
        rows = E.rows_from_events([self.ev("email.sent", 0), self.ev("email.delivered", 1), self.ev("email.opened", 90)])
        self.assertEqual(len(rows), 1)
        row = rows[0]
        self.assertEqual((row["id"], row["to"], row["last_event"]), ("em_1", "lead@example.com", "opened"))
        self.assertEqual((row["sent_at"], row["delivered_at"], row["event_at"]), (E.iso(at(0)), E.iso(at(1)), E.iso(at(90))))

    def test_a_bounce_beats_everything_but_a_complaint(self):
        self.assertEqual(E.rows_from_events([self.ev("email.delivered", 1), self.ev("email.bounced", 2)])[0]["last_event"], "bounced")
        self.assertEqual(E.rows_from_events([self.ev("email.bounced", 2), self.ev("email.complained", 3)])[0]["last_event"], "complained")

    def test_delivery_delayed_is_still_just_sent(self):
        self.assertEqual(E.rows_from_events([self.ev("email.sent", 0), self.ev("email.delivery_delayed", 5)])[0]["last_event"], "sent")

    def test_a_missing_sent_event_uses_the_first_event_seen(self):
        row = E.rows_from_events([self.ev("email.opened", 90), self.ev("email.delivered", 3)])[0]
        self.assertIsNone(row["sent_at"])
        self.assertEqual(row["first_event_at"], E.iso(at(3)))
        self.assertEqual(E.merge_email_rows([], [row])[0]["sent_at"], E.iso(at(3)))

    def test_junk_events_are_ignored(self):
        junk = [{"data": {}}, {"data": {"type": "email.opened"}}, {"data": {"type": "other", "email_id": "x", "to": "a@b.c", "at": E.iso(at(1))}},
                {"data": {"type": "email.opened", "email_id": "x", "to": "a@b.c", "at": "garbage"}}, {}]
        self.assertEqual(E.rows_from_events(junk), [])

    def test_events_and_the_pushed_file_are_merged_by_email_id(self):
        file_rows = [{"id": "em_1", "to": "lead@example.com", "sent_at": E.iso(at(0)), "last_event": "delivered"},
                     {"id": "em_old", "to": "old@example.com", "sent_at": E.iso(at(-900)), "last_event": "bounced"}]
        merged = {r["id"]: r for r in E.merge_email_rows(file_rows, E.rows_from_events([self.ev("email.opened", 90), self.ev("email.delivered", 1)]))}
        self.assertEqual(set(merged), {"em_1", "em_old"})
        self.assertEqual((merged["em_1"]["last_event"], merged["em_1"]["event_at"], merged["em_1"]["sent_at"]), ("opened", E.iso(at(90)), E.iso(at(0))))   # the file keeps the real send time
        self.assertEqual(merged["em_old"]["last_event"], "bounced")                                                     # history survives

    def test_a_click_seconds_after_delivery_is_a_link_scanner_not_a_person(self):
        rows = E.rows_from_events([self.ev("email.sent", 0), self.ev("email.delivered", 0.2), self.ev("email.clicked", 0.3)])
        self.assertEqual(rows[0]["last_event"], "opened")
        self.assertTrue(rows[0]["scanner_click"])
        file_rows = [{"id": "em_1", "to": "lead@example.com", "sent_at": E.iso(at(0)), "last_event": "clicked"}]      # the pushed Resend file saw the same scanner click
        self.assertEqual(E.merge_email_rows(file_rows, rows)[0]["last_event"], "opened")

    def test_a_click_minutes_later_still_counts_and_keeps_its_time(self):
        rows = E.rows_from_events([self.ev("email.sent", 0), self.ev("email.delivered", 0.2), self.ev("email.clicked", 0.3), self.ev("email.clicked", 7)])
        self.assertEqual((rows[0]["last_event"], rows[0]["event_at"]), ("clicked", E.iso(at(7))))
        self.assertFalse(rows[0].get("scanner_click"))

    def test_a_card_built_from_webhook_rows_shows_opened_and_hot_signals(self):
        info = read_pride([], E.merge_email_rows([], E.rows_from_events([self.ev("email.sent", 0, to="<EMAIL>"), self.ev("email.delivered", 1, to="<EMAIL>"),
                                                                         self.ev("email.opened", 90, to="<EMAIL>")])))
        card = E.assemble(PRIDE, {"lead": "Pride", "lead_key": "k"}, info, E.summarise_web([], E.parse_iso(info["sent_at"])), NOW)
        self.assertEqual(card["level"], "delivered")                            # an open alone is not engagement
        texts = {s["kind"]: s for s in card["signals"] if s.get("kind")}
        self.assertEqual(texts["email_opened"]["at"], E.iso(at(90)))
        self.assertTrue(texts["email_opened"].get("exact"))
        self.assertEqual(texts["email_delivered"]["at"], E.iso(at(1)))


class TestScannerVisits(unittest.TestCase):
    """A page open seconds after a send is a mail/link scanner (Great Spaces, 2026-10-19: 6 s after the email), not the lead."""

    def web(self, minutes):
        return {"ts": at(minutes), "slug": "s", "kind": "page", "name": "", "bytes": 0, "bot": False, "mobile": False, "in_whatsapp": False, "key": ("1.2.3.4", "ua")}

    def test_opens_within_the_scanner_window_are_dropped_later_ones_stay(self):
        info = {"email": {"sent_times": [E.iso(at(0))]}, "wa_sent_times": []}
        kept = E.drop_scanner_visits([self.web(0.1), self.web(0.4), self.web(5)], info)
        self.assertEqual([e["ts"] for e in kept], [at(5)])

    def test_a_template_send_has_the_same_window_and_no_sends_means_nothing_is_dropped(self):
        self.assertEqual(len(E.drop_scanner_visits([self.web(0.2)], {"email": {}, "wa_sent_times": [E.iso(at(0))]})), 0)
        self.assertEqual(len(E.drop_scanner_visits([self.web(0.2)], {})), 1)


class TestReviewFixesRound3(PagesCase):
    """Findings of the independent review of the journey tracker + webhook (2026-10-19)."""

    def test_all_email_events_are_read_even_past_one_page(self):
        for i in range(1203):
            self.fake.add("email_event", "k%d" % i, {"email_id": "em_%d" % i})
        items = E.read_all_events()
        self.assertEqual(len(items), 1203)
        self.assertEqual(len({e["key"] for e in items}), 1203)

    def test_a_failing_event_read_means_none_not_an_empty_list(self):
        with mock.patch.object(E, "console_call", lambda *a, **k: (500, {})):
            self.assertIsNone(E.read_all_events())

    def test_the_fake_console_pages_like_the_real_one(self):
        # guard for the test double itself: the real API now accepts offset
        for i in range(5):
            self.fake.add("email_event", "k%d" % i, {})
        self.assertEqual(E.read_all_events().__len__(), 5)

    def test_a_weaker_later_event_does_not_downgrade_a_stronger_pushed_status(self):
        file_rows = [{"id": "em_1", "to": "a@b.c", "sent_at": E.iso(at(0)), "last_event": "clicked", "event_at": E.iso(at(50))}]
        events = [{"id": "em_1", "to": "a@b.c", "sent_at": None, "first_event_at": E.iso(at(10)), "last_event": "opened", "event_at": E.iso(at(60)), "delivered_at": E.iso(at(1))}]
        row = E.merge_email_rows(file_rows, events)[0]
        self.assertEqual((row["last_event"], row["event_at"], row["delivered_at"]), ("clicked", E.iso(at(50)), E.iso(at(1))))
        events[0]["last_event"] = "bounced"
        self.assertEqual(E.merge_email_rows(file_rows, events)[0]["last_event"], "bounced")                 # a stronger event still wins

    def test_an_auto_reply_from_the_leads_number_is_not_a_tap(self):
        import json
        import sqlite3
        import tempfile
        with tempfile.TemporaryDirectory() as tmp:
            db = str(Path(tmp) / "crm.db")
            from test_engagement_sync import tiny_crm
            tiny_crm(db, [send_row(at(0), "Pride Group", "2111", "wamid.P1")])
            c = sqlite3.connect(db)
            for text, intent in (("Thank you for contacting us, we are away", "AUTO_REPLY"), ("Yes, send the demo", None), ("STOP", "STOP")):
                c.execute("INSERT INTO agent_inbound_feed(channel, sender, kind, text, intent, received_at) VALUES ('WHATSAPP', ?, 'text', ?, ?, ?)", ("<PHONE>", text, intent, E.iso(at(5))))
            c.commit()
            c.close()
            info = E.read_crm(db, {PRIDE: "Pride Aura"}, {PRIDE: {"<PHONE>"}}, NOW)[PRIDE]
        self.assertEqual([t["label"] for t in info["taps"]], ["Yes, send the demo", "STOP"])
        self.assertTrue(info["stopped"])

    def test_a_clicked_email_next_step_is_not_no_reaction(self):
        card = self.card([], [email_row("clicked")])
        self.assertEqual(card["level"], "engaged")
        self.assertIn("Clicked a link in the email", card["next"])
        self.assertNotIn("no reaction", card["next"])


if __name__ == "__main__":
    unittest.main()
