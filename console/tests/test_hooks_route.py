# -*- coding: utf-8 -*-
"""Tests for POST /hooks/resend (Resend webhook -> `email_event` entries) through the real Flask app. Run from the repo root:  python -m unittest discover console/tests -v"""
import base64
import json
import os
import sys
import time
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from test_console import ConsoleCase  # noqa: E402
import email_hooks as H  # noqa: E402

SECRET = "whsec_" + base64.b64encode(b"0123456789abcdef0123456789abcdef").decode()


def body_for(kind="email.delivered", email_id="em_1", to="lead@example.com", minutes_ago=5):
    when = time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime(time.time() - minutes_ago * 60))
    return json.dumps({"type": kind, "created_at": when, "data": {"email_id": email_id, "to": [to], "subject": "A video", "created_at": when}}).encode()


class TestResendRoute(ConsoleCase):
    def setUp(self):
        super().setUp()
        os.environ["CONSOLE_RESEND_WEBHOOK_SECRET"] = SECRET
        self.addCleanup(lambda: os.environ.pop("CONSOLE_RESEND_WEBHOOK_SECRET", None))

    def post(self, raw, msg_id="msg_1", secret=SECRET, ts=None, headers=None):
        ts = ts or int(time.time())
        hdr = {"svix-id": msg_id, "svix-timestamp": str(ts), "svix-signature": H.sign(secret, msg_id, ts, raw), "Content-Type": "application/json"}
        hdr.update(headers or {})
        return self.client.post("/hooks/resend", data=raw, headers=hdr)           # NO login, NO api key: the signature is the gate

    def events(self):
        return self.api("get", "/v1/entries?type=email_event&limit=100").get_json()["items"]

    def test_a_signed_event_is_stored_with_its_real_time_without_any_login(self):
        r = self.post(body_for(minutes_ago=90))
        self.assertEqual((r.status_code, r.get_json()), (200, {"ok": True, "detail": "stored"}))
        (e,) = self.events()
        self.assertEqual((e["key"], e["data"]["type"], e["data"]["to"]), ("msg_1", "email.delivered", "lead@example.com"))
        age = time.time() - __import__("datetime").datetime.fromisoformat(e["created_at"]).timestamp()
        self.assertTrue(80 * 60 < age < 100 * 60, age)                              # backdated to the event time, not "now"

    def test_resends_retry_does_not_duplicate(self):
        raw = body_for()
        self.assertEqual(self.post(raw).status_code, 200)
        self.assertEqual(self.post(raw).status_code, 200)
        self.assertEqual(len(self.events()), 1)

    def test_a_forged_or_stale_request_is_refused_and_stores_nothing(self):
        raw = body_for("email.bounced")
        other = "whsec_" + base64.b64encode(b"another secret another secret!!!").decode()
        self.assertEqual(self.post(raw, secret=other).status_code, 401)
        self.assertEqual(self.post(raw, ts=int(time.time()) - 3600).status_code, 401)
        self.assertEqual(self.client.post("/hooks/resend", data=raw, headers={"Content-Type": "application/json"}).status_code, 401)
        self.assertEqual(self.events(), [])

    def test_without_a_secret_it_answers_503_so_resend_retries_later(self):
        os.environ.pop("CONSOLE_RESEND_WEBHOOK_SECRET", None)
        self.assertEqual(self.post(body_for()).status_code, 503)
        self.assertEqual(self.events(), [])

    def test_a_rotated_secret_in_the_env_file_wins_over_an_old_process_environment(self):
        other = "whsec_" + base64.b64encode(b"a brand new rotated secret value").decode()
        envfile = self.dir / "console.env"
        envfile.write_text("CONSOLE_RESEND_WEBHOOK_SECRET=%s\n" % other, encoding="utf-8")
        os.environ["CONSOLE_ENV_FILE"] = str(envfile)
        self.addCleanup(lambda: os.environ.pop("CONSOLE_ENV_FILE", None))
        raw = body_for()
        self.assertEqual(self.post(raw, secret=SECRET).status_code, 401)                       # the old secret (still in os.environ) is no longer accepted
        self.assertEqual(self.post(raw, secret=other, msg_id="msg_2").status_code, 200)

    def test_the_entries_api_pages_with_an_offset(self):
        for i in range(7):
            self.add("email_event", {"n": i}, key="k%d" % i)
        first = self.api("get", "/v1/entries?type=email_event&limit=3").get_json()["items"]
        second = self.api("get", "/v1/entries?type=email_event&limit=3&offset=3").get_json()["items"]
        third = self.api("get", "/v1/entries?type=email_event&limit=3&offset=6").get_json()["items"]
        keys = [e["key"] for e in first + second + third]
        self.assertEqual((len(first), len(second), len(third)), (3, 3, 1))
        self.assertEqual(sorted(keys), sorted("k%d" % i for i in range(7)))                  # every entry exactly once
        self.assertEqual(self.api("get", "/v1/entries?type=email_event&offset=abc").status_code, 400)

    def test_the_secret_is_also_read_from_the_env_file_without_a_restart(self):
        os.environ.pop("CONSOLE_RESEND_WEBHOOK_SECRET", None)
        envfile = self.dir / "console.env"
        envfile.write_text('CONSOLE_PASSWORD=x\nCONSOLE_RESEND_WEBHOOK_SECRET="%s"\n' % SECRET, encoding="utf-8")
        os.environ["CONSOLE_ENV_FILE"] = str(envfile)
        self.addCleanup(lambda: os.environ.pop("CONSOLE_ENV_FILE", None))
        self.assertEqual(self.post(body_for()).status_code, 200)

    def test_a_huge_body_and_other_methods_are_refused(self):
        huge = b"x" * (H.MAX_BODY + 10)
        self.assertEqual(self.post(huge).status_code, 400)
        self.assertEqual(self.client.get("/hooks/resend").status_code, 405)
        self.assertEqual(self.client.put("/hooks/resend", data=b"{}").status_code, 405)

    def test_an_event_type_we_do_not_use_is_acknowledged_and_ignored(self):
        raw = json.dumps({"type": "domain.updated", "created_at": "2026-10-19T04:30:00Z", "data": {}}).encode()
        self.assertEqual(self.post(raw).get_json()["detail"], "ignored")
        self.assertEqual(self.events(), [])

    def test_the_hook_does_not_open_any_other_door(self):
        self.assertEqual(self.client.get("/").status_code, 302)                    # the pages still need a login
        self.assertEqual(self.client.get("/v1/entries").status_code, 401)           # the agent API still needs its key


if __name__ == "__main__":
    unittest.main()
