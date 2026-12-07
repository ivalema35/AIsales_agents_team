# -*- coding: utf-8 -*-
"""Offline tests for agent/engagement/engagement_sync.py (web log + CRM database -> one 'what happened' summary per lead).
Run from the repo root:  python -m unittest agent.tests.test_engagement_sync -v"""
import json
import re
import sqlite3
import sys
import tempfile
import unittest
from datetime import datetime, timedelta, timezone
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "engagement"))
import engagement_sync as E  # noqa: E402

SLUG = "brij-sandalwood-5mbzd3"
OTHER = "pride-aura-e6ph9g"
NUMBER = "<PHONE>"
UTC = timezone.utc
SENT = datetime(2026, 10, 16, 9, 39, 35, tzinfo=UTC)
NOW = datetime(2026, 10, 16, 12, 0, 0, tzinfo=UTC)
ANDROID_WA = "Mozilla/5.0 (Linux; Android 16; RMX5000) AppleWebKit/537.36 Chrome/154.0 Mobile Safari/537.36 WA4A/2.26.39.79"
DESKTOP = "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 Chrome/150.0 Safari/537.36"


def line(ts, path, ua=ANDROID_WA, status=200, size=1000, method="GET", ip="203.0.113.7"):
    stamp = ts.strftime("%d/%b/%Y:%H:%M:%S +0000")
    return '%s - - [%s] "%s %s HTTP/2" %d %d "-" "%s"' % (ip, stamp, method, path, status, size, ua)


def at(minutes):
    return SENT + timedelta(minutes=minutes)


LOG = [
    line(at(-30), "/campaign/" + SLUG, ua="Mozilla/5.0 HeadlessChrome/156.0"),                      # our own test, before the send, a bot UA
    line(at(-20), "/campaign/" + SLUG, ua=DESKTOP),                                                     # a human but BEFORE the send (owner / our check)
    line(at(0.5), "/assets/campaign/%s/video.mp4" % SLUG, ua="facebookexternalhit/1.1", size=2037272),    # Meta fetching the header video: not a person
    line(at(12), "/campaign/" + SLUG),                                                                  # the lead opens the page from WhatsApp
    line(at(12.5), "/campaign/" + SLUG),                                                                # a reload within 2 minutes: same open
    line(at(12), "/assets/campaign/%s/video.mp4" % SLUG, size=409600, status=206),                      # preload=metadata chunk
    line(at(13), "/assets/campaign/%s/video.mp4" % SLUG, size=1500000, status=206),                     # more of it: the video was played
    line(at(13), "/assets/campaign/%s/e.gif?e=play&_=1" % SLUG),
    line(at(14), "/assets/campaign/%s/e.gif?e=p25&_=2" % SLUG),
    line(at(15), "/assets/campaign/%s/e.gif?e=p50&_=3" % SLUG),
    line(at(16), "/assets/campaign/%s/e.gif?e=calc&_=4" % SLUG),
    line(at(17), "/assets/campaign/%s/e.gif?e=cta_hero&_=5" % SLUG),
    line(at(17), "/assets/campaign/%s/e.gif?e=bogus&_=6" % SLUG),                                       # an unknown beacon name is ignored
    line(at(40), "/campaign/" + SLUG),                                                                  # a second open much later
    line(at(41), "/campaign/" + OTHER),                                                                 # another lead's page: not ours
    line(at(42), "/campaign/" + SLUG, status=404),                                                      # not a page view
    line(at(43), "/campaign/" + SLUG, method="POST"),
    "garbage line that is not a log line",
]


def make_crm(path, with_demo=True, with_read=True):
    c = sqlite3.connect(path)
    c.executescript("""
    CREATE TABLE agent_activity (id INTEGER PRIMARY KEY AUTOINCREMENT, ts TEXT, lead_ref TEXT, channel TEXT, direction TEXT, kind TEXT, summary TEXT, payload_json TEXT);
    CREATE TABLE agent_inbound_feed (id INTEGER PRIMARY KEY AUTOINCREMENT, channel TEXT, provider_message_id TEXT, lead_id TEXT, conversation_id TEXT, sender TEXT, kind TEXT, text TEXT, intent TEXT, received_at TEXT);
    CREATE TABLE demo_sessions (id INTEGER PRIMARY KEY AUTOINCREMENT, phone TEXT, project_key TEXT, project_name TEXT, step TEXT, answers TEXT, status TEXT, last_q TEXT, unrecognised INT, msgs_sent INT, needs_resend INT, source TEXT, created_at TEXT, updated_at TEXT, last_inbound_at TEXT);
    CREATE TABLE agent_handoffs (id INTEGER PRIMARY KEY AUTOINCREMENT, ts TEXT, lead_ref TEXT, lead_name TEXT, contact TEXT, reason TEXT, brief TEXT, priority TEXT, status TEXT, todo_item_id TEXT);
    """)

    def act(ts, lead, kind, payload):
        c.execute("INSERT INTO agent_activity(ts, lead_ref, channel, direction, kind, summary, payload_json) VALUES (?,?,?,?,?,?,?)",
                  (E.iso(ts), lead, "whatsapp", "out", kind, "x", json.dumps(payload)))
    act(at(-25), "Owner test: Brij Group", "template_sent", {"wamid": "wamid.OWNERTEST", "project": "BRIJ Sandalwood"})        # the owner's own test is not the lead
    act(SENT, "Brij Group", "template_sent", {"wamid": "wamid.BRIJ1", "project": "BRIJ Sandalwood", "template": "iv_en_realestate_demo_v1"})
    act(at(1), "Brij Group", "wa_delivered", {"wamid": "wamid.BRIJ1"})
    if with_read:
        act(at(11), "Brij Group", "wa_read", {"wamid": "wamid.BRIJ1"})
    c.execute("INSERT INTO agent_inbound_feed(channel, sender, kind, text, intent, received_at) VALUES ('WHATSAPP', ?, 'button', '[button] Yes, send the demo', NULL, ?)", (NUMBER, E.iso(at(12))))
    c.execute("INSERT INTO agent_inbound_feed(channel, sender, kind, text, intent, received_at) VALUES ('WHATSAPP', '910000000000', 'text', 'someone else', NULL, ?)", (E.iso(at(12)),))
    if with_demo:
        answers = json.dumps({"budget": "75 lakh to 1.5 cr", "type": "3 BHK", "time": "Evening", "slot": "Sat 24 Oct, 6 PM", "_slots": ["x"]})
        c.execute("INSERT INTO demo_sessions(phone, project_key, project_name, step, answers, status, source, created_at, updated_at) VALUES (?,?,?,?,?,?,?,?,?)",
                  (NUMBER, "brijsandalwood", "BRIJ Sandalwood", "cta", answers, "handed_off", "button", E.iso(at(12.2)), E.iso(at(20))))
        act(at(20), "demo:+91 ******3210", "demo_yes", {"project": "BRIJ Sandalwood"})
        c.execute("INSERT INTO agent_handoffs(ts, lead_ref, lead_name, contact, reason, brief, priority, status) VALUES (?,?,?,?,?,?,?,?)",
                  (E.iso(at(20)), "demo:x", "BRIJ Sandalwood (demo)", "+" + NUMBER, "yes", "b", "high", "open"))
    c.commit()
    c.close()


def build(**kwargs):
    d = tempfile.mkdtemp()
    db = str(Path(d) / "crm.db")
    make_crm(db, **kwargs)
    crm = E.read_crm(db, {SLUG: "BRIJ Sandalwood"}, {SLUG: {NUMBER}}, NOW)[SLUG]
    events = E.parse_log(LOG, [SLUG])
    web = E.summarise_web(events, E.parse_iso(crm["sent_at"]))
    return E.assemble(SLUG, {"lead": "Brij Group", "lead_key": "re-gj-brij-group"}, crm, web, NOW)


class TestLog(unittest.TestCase):
    def test_only_our_pages_good_requests_and_known_beacons_are_parsed(self):
        events = E.parse_log(LOG, [SLUG])
        self.assertTrue(all(e["slug"] == SLUG for e in events))
        self.assertFalse(any(e["name"] == "bogus" for e in events))
        self.assertEqual(sum(1 for e in events if e["kind"] == "page"), 5)    # 2 pre-send visits + 3 after (a 404 and a POST do not count)
        self.assertFalse(any(e["ts"] == at(42) for e in events))        # the 404 and the POST are not views

    def test_bots_and_pre_send_visits_are_not_counted_and_reloads_collapse(self):
        events = E.parse_log(LOG, [SLUG])
        web = E.summarise_web(events, SENT)
        self.assertEqual(web["opens"], 2)                              # the lead's open + the later one (reload within 2 min is the same open)
        self.assertEqual(web["first_open"], E.iso(at(12)))
        self.assertTrue(web["mobile"] and web["in_whatsapp"])
        everything = E.summarise_web(events, None)
        self.assertEqual(everything["opens"], 3)                       # the human visit 20 minutes BEFORE the send exists, but is not counted after `since`

    def test_video_play_needs_more_than_the_metadata_chunk(self):
        only_preload = [e for e in E.parse_log(LOG, [SLUG]) if not (e["kind"] == "beacon") and not (e["kind"] == "video" and e["bytes"] == 1500000)]
        self.assertFalse(E.summarise_web(only_preload, SENT)["video_played"])
        self.assertTrue(E.summarise_web(E.parse_log(LOG, [SLUG]), SENT)["video_played"])

    def test_beacons_become_facts(self):
        web = E.summarise_web(E.parse_log(LOG, [SLUG]), SENT)
        self.assertTrue(web["video_p25"] and web["video_p50"] and not web["video_p75"] and not web["video_end"])
        self.assertEqual(web["cta"], ["cta_hero"])
        self.assertTrue(web["calc"] and not web["faq"])

    def test_bot_detection(self):
        for ua in ("facebookexternalhit/1.1", "WhatsApp/2.26 A", "Mozilla/5.0 HeadlessChrome/156", "python-requests/2", "curl/8", "", "-", "Googlebot/2.1"):
            self.assertTrue(E.is_bot(ua), ua)
        for ua in (ANDROID_WA, DESKTOP):
            self.assertFalse(E.is_bot(ua), ua)

    def test_first_number_takes_only_the_first_phone_in_a_text(self):
        self.assertEqual(E.first_number("+91 98765 43210 (https://wa.me/<PHONE>)"), "<PHONE>")
        self.assertEqual(E.first_number("<PHONE>"), "<PHONE>")
        self.assertEqual(E.first_number("no number here"), "")


class TestSummary(unittest.TestCase):
    def test_a_lead_who_said_yes_in_the_demo_is_hot_with_a_reply_deadline_and_the_story_is_in_order(self):
        d = build()
        self.assertEqual(d["level"], "hot")
        self.assertEqual(d["sent_at"], E.iso(SENT))
        self.assertEqual(d["delivered_at"], E.iso(at(1)))
        self.assertEqual(d["read_at"], E.iso(at(11)))
        self.assertEqual(d["demo"]["result"], "yes")
        self.assertIn("asked for a person", E.headline_of(dict(d, demo=dict(d["demo"], result="person"))).lower())
        self.assertIn("said yes", d["headline"].lower())
        self.assertIn("opened the page 2 times", d["headline"].lower())
        self.assertIn("reply on WhatsApp now", d["next"])
        times = [s["at"] for s in d["signals"]]
        self.assertEqual(times, sorted(times))
        texts = " | ".join(s["text"] for s in d["signals"])
        for needle in ("Template message sent", "Reached their phone", "They opened the message", "Tapped or wrote: Yes, send the demo", "Started the demo",
                       "Opened the landing page (from WhatsApp)", "Played the video", "Used the calculator", "Clicked the WhatsApp button"):
            self.assertIn(needle, texts)

    def test_the_owners_own_test_send_is_not_the_lead(self):
        d = build()
        self.assertEqual(d["sent_at"], E.iso(SENT))                    # not at(-25), the owner test

    def test_other_peoples_messages_and_numbers_never_leak_into_the_summary(self):
        d = build()
        blob = json.dumps(d)
        self.assertNotIn("someone else", blob)
        self.assertFalse(re.search(r"\b91\d{10}\b", blob), "a full phone number must not be stored in the console")
        self.assertNotIn(NUMBER, blob)

    def test_levels_without_a_demo(self):
        d = build(with_demo=False)
        self.assertEqual(d["level"], "hot")                            # the CTA click on the page is a hot signal on its own
        d = build(with_demo=False, with_read=False)
        d["web"] = {}
        d["cta_clicked"] = False
        d["taps"] = []
        self.assertEqual(E.level_of(d), "delivered")
        d["delivered_at"] = None
        self.assertEqual(E.level_of(d), "sent")
        d["read_at"] = E.iso(at(5))
        self.assertEqual(E.level_of(d), "read")
        d["web"] = {"opens": 1}
        self.assertEqual(E.level_of(d), "engaged")
        self.assertEqual(E.level_of({"failed": {"text": "x"}, "read_at": "x"}), "failed")
        self.assertEqual(E.level_of({"stopped": True}), "stopped")
        self.assertEqual(E.level_of({}), "none")

    def test_next_steps_are_plain_and_never_promise_what_they_do_not_know(self):
        base = {"sent_at": "x", "web": {}, "taps": []}
        self.assertIn("Waiting for delivery", E.next_step_of(dict(base, level="sent"), NOW))
        self.assertIn("not read", E.next_step_of(dict(base, level="delivered"), NOW))
        self.assertIn("did nothing yet", E.next_step_of(dict(base, level="read"), NOW))
        self.assertIn("Looked at the page", E.next_step_of(dict(base, level="engaged", web={"opens": 1}), NOW))
        self.assertIn("Do not message again", E.next_step_of(dict(base, level="stopped"), NOW))
        self.assertIn("could not deliver", E.next_step_of(dict(base, level="failed", failed={"text": "Message undeliverable"}), NOW))
        self.assertIn("Do not retry the template today", E.next_step_of(dict(base, level="failed", failed={"code": 131049, "text": "x"}), NOW))
        self.assertIn("not on WhatsApp", E.next_step_of(dict(base, level="failed", failed={"code": 131026, "text": "x"}), NOW))
        self.assertIn("opted out", E.next_step_of(dict(base, level="failed", failed={"code": 131050, "text": "x"}), NOW))
        self.assertIn("stopped at 'time'", E.next_step_of(dict(base, level="engaged", demo={"step": "time", "result": None}), NOW))

    def test_an_unchanged_lead_is_not_rewritten(self):
        a, b = build(), build()
        b["updated"] = "2099-01-01T00:00:00Z"
        self.assertEqual(E.stable(a), E.stable(b))


PRIDE = "pride-aura-e6ph9g"
PRIDE_NUMBERS = {"<PHONE>", "<PHONE>"}
PRIDE_EMAIL = "<EMAIL>"


def tiny_crm(path, rows):
    """A CRM database with only template/status rows: rows = [(ts, lead_ref, kind, summary, payload)]."""
    c = sqlite3.connect(path)
    c.executescript("""
    CREATE TABLE agent_activity (id INTEGER PRIMARY KEY AUTOINCREMENT, ts TEXT, lead_ref TEXT, channel TEXT, direction TEXT, kind TEXT, summary TEXT, payload_json TEXT);
    CREATE TABLE agent_inbound_feed (id INTEGER PRIMARY KEY AUTOINCREMENT, channel TEXT, provider_message_id TEXT, lead_id TEXT, conversation_id TEXT, sender TEXT, kind TEXT, text TEXT, intent TEXT, received_at TEXT);
    CREATE TABLE demo_sessions (id INTEGER PRIMARY KEY AUTOINCREMENT, phone TEXT, project_key TEXT, project_name TEXT, step TEXT, answers TEXT, status TEXT, last_q TEXT, unrecognised INT, msgs_sent INT, needs_resend INT, source TEXT, created_at TEXT, updated_at TEXT, last_inbound_at TEXT);
    CREATE TABLE agent_handoffs (id INTEGER PRIMARY KEY AUTOINCREMENT, ts TEXT, lead_ref TEXT, lead_name TEXT, contact TEXT, reason TEXT, brief TEXT, priority TEXT, status TEXT, todo_item_id TEXT);
    """)
    for ts, lead, kind, summary, payload in rows:
        c.execute("INSERT INTO agent_activity(ts, lead_ref, channel, direction, kind, summary, payload_json) VALUES (?,?,?,?,?,?,?)",
                  (E.iso(ts), lead, "whatsapp", "out", kind, summary, json.dumps(payload)))
    c.commit()
    c.close()


def send_row(when, label, last4, wamid):
    return (when, label, "template_sent", "WhatsApp template 'iv_en_realestate_demo_v1' sent to +91 ******%s" % last4, {"wamid": wamid, "project": "Pride Aura"})


def read_pride(rows, email_rows=None):
    with tempfile.TemporaryDirectory() as tmp:
        db = str(Path(tmp) / "crm.db")
        tiny_crm(db, rows)
        return E.read_crm(db, {PRIDE: "Pride Aura"}, {PRIDE: PRIDE_NUMBERS}, NOW, emails_by_slug={PRIDE: {PRIDE_EMAIL}}, email_status=email_rows)[PRIDE]


def email_row(status, to=PRIDE_EMAIL, minutes=0):
    return {"id": "e1", "to": to, "sent_at": E.iso(at(minutes)), "last_event": status, "event_at": E.iso(at(minutes + 1))}


def summarise(info):
    web = E.summarise_web([], parse_sent(info))
    return E.assemble(PRIDE, {"lead": "Pride Group - Pride Aura", "lead_key": "k"}, info, web, NOW)


def parse_sent(info):
    return E.parse_iso(info["sent_at"])


class TestAttribution(unittest.TestCase):
    """Found 2026-10-16: the boss's test (Pride Aura content, his own number) showed up as Pride being 'Delivered'."""

    def test_a_test_send_to_someone_elses_number_is_not_the_lead(self):
        rows = [send_row(at(0), "Boss test (personal number, owner asked)", "6361", "wamid.BOSS"),
                (at(1), "Boss test (personal number, owner asked)", "wa_delivered", "x", {"wamid": "wamid.BOSS"})]
        self.assertIsNone(read_pride(rows))

    def test_a_send_with_a_neutral_label_to_a_number_that_is_not_the_leads_is_still_not_the_lead(self):
        self.assertIsNone(read_pride([send_row(at(0), "Pride Group", "6361", "wamid.X")]))

    def test_a_send_to_the_leads_own_number_counts(self):
        info = read_pride([send_row(at(0), "Pride Group", "2111", "wamid.P1"), (at(1), "Pride Group", "wa_delivered", "x", {"wamid": "wamid.P1"})])
        self.assertEqual(info["sends"], 1)
        self.assertEqual(info["delivered_at"], E.iso(at(1)))
        self.assertEqual(info["wa_sent_at"], E.iso(at(0)))

    def test_label_prefixes_of_our_own_tests_are_never_leads(self):
        for label in ("Owner test (own number)", "owner test: Pride Group", "Boss test (x)", "test send"):
            self.assertIsNone(read_pride([send_row(at(0), label, "2111", "wamid.T")]), label)

    def test_old_rows_without_a_receiver_still_work(self):
        row = (at(0), "Pride Group", "template_sent", "x", {"wamid": "wamid.OLD", "project": "Pride Aura"})
        self.assertEqual(read_pride([row])["sends"], 1)


class TestEmailFacts(unittest.TestCase):
    def test_an_email_only_lead_gets_a_card_with_the_email_story(self):
        info = read_pride([], [email_row("delivered")])
        self.assertEqual(info["sent_at"], E.iso(at(0)))
        self.assertIsNone(info["wa_sent_at"])
        d = summarise(info)
        self.assertEqual(d["level"], "delivered")
        self.assertEqual(d["headline"], "Email delivered. No reaction yet.")
        texts = [s["text"] for s in d["signals"]]
        self.assertTrue(any(t.startswith("Email sent") for t in texts))
        self.assertIn("Email delivered", texts)
        self.assertFalse(any("Template message sent" in t for t in texts))
        self.assertIn("Email delivered, no reaction", d["next"])

    def test_whatsapp_failed_but_email_delivered_is_not_failed(self):
        rows = [send_row(at(0), "Pride Group", "2111", "wamid.P1"), (at(0.1), "Pride Group", "wa_failed", "x", {"wamid": "wamid.P1", "error_code": 131049, "error": "healthy ecosystem"})]
        d = summarise(read_pride(rows, [email_row("delivered", minutes=-1)]))
        self.assertEqual(d["level"], "delivered")
        self.assertIn("WhatsApp message was not delivered, but the email was", d["headline"])
        self.assertIn("do not retry the template today", d["next"])
        self.assertTrue(any("could not deliver it (Meta code 131049)" in s["text"] for s in d["signals"]))

    def test_a_template_without_any_meta_receipt_is_not_called_delivered(self):
        rows = [send_row(at(0), "Pride Group", "2111", "wamid.P1")]
        d = summarise(read_pride(rows, [email_row("delivered", minutes=-1)]))
        self.assertIn("has not confirmed delivery", d["headline"])
        self.assertNotIn("Delivered on WhatsApp", d["headline"])

    def test_every_channel_dead_is_failed(self):
        rows = [send_row(at(0), "Pride Group", "2111", "wamid.P1"), (at(0.1), "Pride Group", "wa_failed", "x", {"wamid": "wamid.P1", "error_code": 131026, "error": "undeliverable"})]
        d = summarise(read_pride(rows, [email_row("bounced")]))
        self.assertEqual(d["level"], "failed")
        self.assertEqual(d["headline"], "Neither the WhatsApp message nor the email could be delivered.")
        self.assertIn("Both channels failed", d["next"])

    def test_a_bounced_email_alone_is_failed_and_says_so(self):
        d = summarise(read_pride([], [email_row("bounced")]))
        self.assertEqual(d["level"], "failed")
        self.assertIn("The email bounced", d["headline"])
        self.assertTrue(any("Email bounced" in s["text"] for s in d["signals"]))

    def test_a_bounced_email_with_a_working_whatsapp_is_not_failed(self):
        rows = [send_row(at(0), "Pride Group", "2111", "wamid.P1"), (at(0.1), "Pride Group", "wa_delivered", "x", {"wamid": "wamid.P1"})]
        d = summarise(read_pride(rows, [email_row("bounced")]))
        self.assertEqual(d["level"], "delivered")

    def test_spam_complaint_means_stopped(self):
        d = summarise(read_pride([], [email_row("complained")]))
        self.assertEqual(d["level"], "stopped")
        self.assertIn("Do not contact again", d["headline"])

    def test_an_email_open_alone_does_not_raise_the_level_but_a_click_makes_it_engaged(self):
        opened = summarise(read_pride([], [email_row("opened")]))
        self.assertEqual(opened["level"], "delivered")                       # mail apps open emails by themselves
        self.assertIn("often open emails by themselves", opened["headline"])
        clicked = summarise(read_pride([], [email_row("clicked")]))
        self.assertEqual(clicked["level"], "engaged")
        self.assertIn("lick", clicked["headline"]); self.assertIn("link in the email", clicked["headline"])

    def test_an_email_to_an_address_that_is_not_the_leads_is_ignored(self):
        self.assertIsNone(read_pride([], [email_row("delivered", to="someone@else.example")]))
        self.assertIsNone(read_pride([], [email_row("delivered", to="owner@own.example")]))

    def test_email_address_matching_ignores_case_and_spaces(self):
        self.assertIsNotNone(read_pride([], [email_row("delivered", to=" PrideRealtors2024@Gmail.com ")]))

    def test_two_emails_to_one_lead_one_bounced_one_delivered(self):
        info = read_pride([], [email_row("bounced"), email_row("delivered", minutes=2)])
        self.assertEqual(info["email"]["status"], "delivered")
        self.assertEqual(info["email"]["count"], 2)


class TestIgnoreWindows(unittest.TestCase):
    def events(self):
        return E.parse_log([line(at(1), "/campaign/" + SLUG, ua=DESKTOP), line(at(30), "/campaign/" + SLUG, ua=DESKTOP), line(at(1), "/campaign/" + OTHER, ua=DESKTOP)], [SLUG, OTHER])

    def test_events_inside_a_window_of_that_slug_are_dropped(self):
        kept = E.drop_ignored(self.events(), [{"slug": SLUG, "from": E.iso(at(0)), "to": E.iso(at(5)), "why": "owner test click"}])
        self.assertEqual(sorted((e["slug"], e["ts"].minute) for e in kept), sorted([(SLUG, at(30).minute), (OTHER, at(1).minute)]))

    def test_bad_windows_are_skipped_not_fatal(self):
        self.assertEqual(len(E.drop_ignored(self.events(), [{"slug": SLUG}, {"from": "x", "to": "y"}, {"slug": SLUG, "from": "bad", "to": "bad"}])), 3)

    def test_json_files_missing_or_broken_are_an_empty_list(self):
        with tempfile.TemporaryDirectory() as tmp:
            self.assertEqual(E.load_json_list(str(Path(tmp) / "nope.json"), "emails"), [])
            bad = Path(tmp) / "bad.json"
            bad.write_text("{not json", encoding="utf-8")
            self.assertEqual(E.load_json_list(str(bad), "emails"), [])
            good = Path(tmp) / "good.json"
            good.write_text(json.dumps({"emails": [{"to": "a@b.c"}, "junk", 5]}), encoding="utf-8")
            self.assertEqual(E.load_json_list(str(good), "emails"), [{"to": "a@b.c"}])
            lst = Path(tmp) / "list.json"
            lst.write_text(json.dumps([{"slug": "x"}]), encoding="utf-8")
            self.assertEqual(E.load_json_list(str(lst)), [{"slug": "x"}])


class TestBusinessGreeting(unittest.TestCase):
    GREETING = "\n".join(["*Parshwanath Emerald*", "2 BHK Dream Homes", "10-Storey Building", "4 Side Open Views*", "Spacious 156 sqyd flat only @ 55 lakh all including", "",
                          "Sample House Ready & Possession Shortly.", "", "*Address:*", "Chandkheda to Adalaj road"])

    def test_a_long_ready_made_block_is_a_business_greeting_but_a_short_reply_is_not(self):
        self.assertTrue(E.looks_like_business_greeting(self.GREETING))
        for text in ("Yes, send the demo", "4 BHK", "Hello sir, please call me on this number tomorrow", "", None):
            self.assertFalse(E.looks_like_business_greeting(text))

    def test_a_short_stock_greeting_is_a_greeting_but_a_person_who_says_thanks_or_will_get_back_is_not(self):
        for text in ("Thank you for contacting Swagat Builders! Please let us know how we can help you.", "Thanks for reaching out. How can we assist you today?",
                     "We are currently away. We will reply in business hours.", "Welcome to Pride Group"):
            self.assertTrue(E.looks_like_business_greeting(text), text)
        for text in ("Thanks, will discuss with my partner and get back to you", "Yes please call me tomorrow", "Our team will call you, send the details", "ok send the demo"):
            self.assertFalse(E.looks_like_business_greeting(text), text)

    def test_a_greeting_is_a_timeline_line_but_not_a_reply(self):
        d = {"sent_at": "2026-10-19T10:04:42Z", "wa_sent_at": "2026-10-19T10:04:42Z", "auto_greetings": ["2026-10-19T10:20:38Z"], "taps": []}
        rows = E.build_signals(d)
        kinds = [r[2] if isinstance(r, (list, tuple)) and len(r) > 2 else None for r in rows]
        self.assertNotIn("lead_reply", str(rows))
        self.assertIn("automatic greeting", str(rows))
        self.assertFalse(E.real_reply({"signals": [{"kind": "wa_autoreply"}]}))


if __name__ == "__main__":
    unittest.main()
