# -*- coding: utf-8 -*-
"""Tests for console/email_hooks.py (Resend webhook -> email_event entries). Run from the repo root:  python -m unittest discover console/tests -v"""
import base64
import json
import sys
import time
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import email_hooks as H  # noqa: E402

SECRET = "whsec_" + base64.b64encode(b"0123456789abcdef0123456789abcdef").decode()
NOW = 1_800_000_000


def event(kind="email.delivered", to=("lead@example.com",), email_id="em_1", created="2026-10-19T04:30:00.000Z", **data):
    body = {"type": kind, "created_at": created, "data": dict({"email_id": email_id, "to": list(to), "subject": "A short video", "created_at": created}, **data)}
    return json.dumps(body).encode("utf-8")


def signed(body, msg_id="msg_abc", ts=NOW, secret=SECRET):
    return {"svix-id": msg_id, "svix-timestamp": str(ts), "svix-signature": H.sign(secret, msg_id, ts, body)}


class Store:
    def __init__(self):
        self.rows = []

    def __call__(self, key, created_at, data):
        self.rows.append((key, created_at, data))


class TestVerify(unittest.TestCase):
    def test_a_correct_fresh_signature_passes(self):
        body = event()
        self.assertTrue(H.verify(SECRET, signed(body), body, now=NOW + 5))

    def test_known_answer_matches_the_svix_scheme(self):
        # HMAC-SHA256 over "<id>.<timestamp>.<body>" with the base64-decoded secret, base64 output, "v1," prefix
        import hashlib, hmac
        body = b'{"a":1}'
        key = base64.b64decode(SECRET[len("whsec_"):])
        want = "v1," + base64.b64encode(hmac.new(key, b"msg_1.1800000000." + body, hashlib.sha256).digest()).decode()
        self.assertEqual(H.sign(SECRET, "msg_1", 1800000000, body), want)

    def test_every_way_to_be_wrong_fails(self):
        body = event()
        good = signed(body)
        self.assertFalse(H.verify(SECRET, good, body + b" ", now=NOW))                                   # body changed
        self.assertFalse(H.verify(SECRET, dict(good, **{"svix-id": "other"}), body, now=NOW))           # id changed
        self.assertFalse(H.verify(SECRET, good, body, now=NOW + 301))                                   # too old (replay)
        self.assertFalse(H.verify(SECRET, good, body, now=NOW - 301))                                   # from the future
        self.assertFalse(H.verify(SECRET, dict(good, **{"svix-signature": "v1,AAAA"}), body, now=NOW))
        self.assertFalse(H.verify(SECRET, {k: v for k, v in good.items() if k != "svix-signature"}, body, now=NOW))
        self.assertFalse(H.verify(SECRET, dict(good, **{"svix-timestamp": "not a number"}), body, now=NOW))
        other = "whsec_" + base64.b64encode(b"another secret another secret!!!").decode()
        self.assertFalse(H.verify(other, good, body, now=NOW))                                          # signed with a different secret
        for bad in ("", None, "whsec_", "whsec_***not base64***", "plain"):
            self.assertFalse(H.verify(bad, good, body, now=NOW), repr(bad))

    def test_two_signatures_in_the_header_one_valid_is_enough(self):
        body = event()
        h = signed(body)
        h["svix-signature"] = "v1,AAAAAAAA " + h["svix-signature"]
        self.assertTrue(H.verify(SECRET, h, body, now=NOW))


class TestHardening(unittest.TestCase):
    """Findings of the independent review (2026-10-19)."""

    def test_a_degenerate_secret_is_refused_not_used(self):
        body = event()
        for weak in ("whsec_", "whsec_ ", "whsec_AA==", "whsec_AAAA", "whsec_" + base64.b64encode(b"short key 15 by").decode()):
            self.assertIsNone(H._secret_key(weak), weak)
            self.assertEqual(H.handle(body, {"svix-id": "m", "svix-timestamp": str(NOW), "svix-signature": "v1,AAAA"}, weak, Store(), now=NOW)[0], 503, weak)
        self.assertIsNotNone(H._secret_key("whsec_" + base64.b64encode(b"sixteen bytes ok!").decode()))      # exactly 16 bytes is fine

    def test_hostile_headers_never_crash_the_check(self):
        body = event()
        good = signed(body)
        for ts in ("9" * 400, "1e400", "-" * 5, "١٢"):
            self.assertFalse(H.verify(SECRET, dict(good, **{"svix-timestamp": ts}), body, now=NOW), ts)
        self.assertFalse(H.verify(SECRET, dict(good, **{"svix-signature": "v1,é中文"}), body, now=NOW))
        self.assertTrue(H.verify(SECRET, dict(good, **{"svix-signature": "v1,é " + good["svix-signature"]}), body, now=NOW))   # a junk part does not hide a good one


class TestParse(unittest.TestCase):
    def test_delivered_event_becomes_an_entry(self):
        key, created, data = H.parse_event(json.loads(event()), "msg_1")
        self.assertEqual((key, created), ("msg_1", "2026-10-19T04:30:00+00:00"))
        self.assertEqual((data["type"], data["email_id"], data["to"], data["source"]), ("email.delivered", "em_1", "lead@example.com", "resend"))

    def test_bounce_and_click_details_are_short_text(self):
        _k, _c, d = H.parse_event(json.loads(event("email.bounced", bounce={"type": "Permanent", "subType": "General", "message": "x" * 900})), "m")
        self.assertTrue(d["detail"].startswith("Permanent General"))
        self.assertLessEqual(len(d["detail"]), 200)
        _k, _c, d = H.parse_event(json.loads(event("email.clicked", click={"link": "https://secret.example/?t=1"})), "m")
        self.assertEqual(d["detail"], "clicked a link")                              # the link itself is not stored

    def test_what_we_do_not_use_or_cannot_trust_is_dropped(self):
        for payload in ({}, [], "x", {"type": "email.delivered"}, {"type": "contact.created", "data": {}},
                        json.loads(event(to=("not an address",))), json.loads(event(email_id="")), json.loads(event(created="garbage"))):
            self.assertIsNone(H.parse_event(payload, "m"), payload)

    def test_hostile_values_are_clipped(self):
        _k, _c, d = H.parse_event(json.loads(event(subject="S" * 900, to=("A" * 50 + "@Example.COM",))), "m" * 500)
        self.assertEqual(len(d["subject"]), 150)
        self.assertEqual(d["to"], ("a" * 50 + "@example.com"))
        self.assertLessEqual(len(H.parse_event(json.loads(event()), "m" * 500)[0]), 120)


class TestHandle(unittest.TestCase):
    def test_a_good_event_is_stored_once_per_key(self):
        store, body = Store(), event()
        self.assertEqual(H.handle(body, signed(body), SECRET, store, now=NOW), (200, "stored"))
        self.assertEqual(len(store.rows), 1)
        self.assertEqual(store.rows[0][0], "msg_abc")

    def test_no_secret_means_503_and_nothing_stored(self):
        store, body = Store(), event()
        self.assertEqual(H.handle(body, signed(body), "", store, now=NOW)[0], 503)
        self.assertEqual(store.rows, [])

    def test_a_forged_request_is_401_and_nothing_stored(self):
        store, body = Store(), event("email.bounced")
        forged = {"svix-id": "x", "svix-timestamp": str(NOW), "svix-signature": "v1,AAAA"}
        self.assertEqual(H.handle(body, forged, SECRET, store, now=NOW)[0], 401)
        self.assertEqual(store.rows, [])

    def test_a_huge_or_non_json_body_is_400(self):
        store = Store()
        huge = b"x" * (H.MAX_BODY + 1)
        self.assertEqual(H.handle(huge, signed(huge), SECRET, store, now=NOW)[0], 400)
        junk = b"not json at all"
        self.assertEqual(H.handle(junk, signed(junk), SECRET, store, now=NOW)[0], 400)
        self.assertEqual(store.rows, [])

    def test_an_event_type_we_do_not_use_is_acknowledged_and_ignored(self):
        store = Store()
        body = json.dumps({"type": "domain.updated", "created_at": "2026-10-19T04:30:00Z", "data": {}}).encode()
        self.assertEqual(H.handle(body, signed(body), SECRET, store, now=NOW), (200, "ignored"))
        self.assertEqual(store.rows, [])

    def test_real_clock_default_works(self):
        store, body = Store(), event()
        ts = int(time.time())
        self.assertEqual(H.handle(body, signed(body, ts=ts), SECRET, store)[0], 200)


if __name__ == "__main__":
    unittest.main()
