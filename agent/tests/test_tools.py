# -*- coding: utf-8 -*-
"""Offline tests for the agent tools (no network, temp state, fake env). Run: python -m unittest discover agent/tests -v"""
import json
import os
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

TMP = tempfile.mkdtemp(prefix="agent_test_")
FAKE_ENV = Path(TMP) / "fake.env"
FAKE_ENV.write_text("RESEND_API_KEY=re_fake_key_123456\nRESEND_FROM_EMAIL=sales@example.test\nRESEND_FROM_NAME=Test Sender\n"
                    "COMPANY_PHYSICAL_ADDRESS=1 Test Road, Mehsana\nWHATSAPP_TOKEN=tok_fake_123456\nWHATSAPP_WABA_ID=123456789\n"
                    "WHATSAPP_PHONE_ID=987654321\n", encoding="utf-8")
CFG = Path(TMP) / "config.json"
CFG.write_text(json.dumps({"daily_caps": {"total_outbound": 2, "email": 2, "whatsapp_template": 1}, "send_window_ist": ["00:00", "23:59"]}), encoding="utf-8")
os.environ.update({"AGENT_STATE_DIR": str(Path(TMP) / "state"), "AGENT_ENV_FILE": str(FAKE_ENV), "AGENT_CONFIG_FILE": str(CFG)})

TOOLS = Path(__file__).resolve().parents[1] / "tools"
sys.path.insert(0, str(TOOLS))
import common as C  # noqa: E402
import wa  # noqa: E402


def run(tool, *args):
    # AGENT_TEST_MODE=1 switches on the test-only flag --skip-remote-check (it is refused without it)
    env = dict(os.environ, AGENT_TEST_MODE="1")
    p = subprocess.run([sys.executable, str(TOOLS / tool), *args], capture_output=True, text=True, encoding="utf-8", env=env)
    return p.returncode, p.stdout + p.stderr


class TestCommon(unittest.TestCase):
    def test_phone_normalisation(self):
        self.assertEqual(C.norm_phone("+91 99788 00128"), "<PHONE>")
        self.assertEqual(C.norm_phone("0<PHONE>"), "<PHONE>")
        self.assertIsNone(C.norm_phone("12345"))
        self.assertIsNone(C.norm_phone("5978800128"))  # does not start with 6-9

    def test_email_normalisation(self):
        self.assertEqual(C.norm_email(" A@B.com "), "a@b.com")
        self.assertIsNone(C.norm_email("a@b.com, c@d.com"))
        self.assertIsNone(C.norm_email("not-an-email"))

    def test_masking_hides_data(self):
        self.assertNotIn("99788", C.mask_phone("<PHONE>"))
        self.assertTrue(C.mask_email("owner@example.com").startswith("ow***@"))

    def test_scrubber(self):
        s = C.Scrubber(["secret_token_abcdef"])
        self.assertNotIn("secret_token_abcdef", s("x secret_token_abcdef y"))

    def test_suppression_roundtrip(self):
        self.assertFalse(C.is_suppressed("<PHONE>"))
        C.add_suppression("+91 99000 00001", "test")
        self.assertTrue(C.is_suppressed("<PHONE>"))
        self.assertTrue(C.is_suppressed("<PHONE>"))

    def test_caps(self):
        self.assertTrue(C.check_cap("email")[0])
        C.bump("email"); C.bump("email")
        ok, msg = C.check_cap("email")
        self.assertFalse(ok)
        self.assertIn("cap", msg)


class TestWaSpec(unittest.TestCase):
    good = {"name": "iv_demo_v1", "language": "en", "category": "MARKETING",
            "body": "Hi {{1}}, we noticed {{2}} gets enquiries on WhatsApp. Want a free sample? Tap YES.",
            "body_examples": ["Acme team", "Acme Heights"], "footer": "Reply STOP to opt out",
            "buttons": [{"type": "QUICK_REPLY", "text": "Yes, send it"}, {"type": "QUICK_REPLY", "text": "Stop"}]}

    def test_good_spec(self):
        self.assertEqual(wa.validate_spec(self.good), [])

    def test_bad_specs(self):
        bad = dict(self.good, name="X")
        self.assertTrue(any("name" in e for e in wa.validate_spec(bad)))
        bad = dict(self.good, category="UTILITY")
        self.assertTrue(any("MARKETING" in e for e in wa.validate_spec(bad)))
        bad = dict(self.good, body="{{1}} start variable and {{2}}", body_examples=["a", "b"])
        self.assertTrue(any("start or end" in e for e in wa.validate_spec(bad)))
        bad = dict(self.good, body_examples=["only one"])
        self.assertTrue(any("body_examples" in e for e in wa.validate_spec(bad)))
        bad = dict(self.good, footer="", buttons=[{"type": "QUICK_REPLY", "text": "Yes"}])
        self.assertTrue(any("opt-out" in e for e in wa.validate_spec(bad)))

    alert = {"name": "iv_lead_alert_v1", "language": "en", "category": "UTILITY", "purpose": "owner_alert", "footer": "",
             "body": "IV Infotech sales agent update: {{1}}\n\nDetails: {{2}}\n\nPlease open the chat to reply.", "body_examples": ["a lead needs you", "Project X. They wrote: call me"]}

    def test_the_owner_alert_template_is_the_only_utility_exception(self):
        self.assertEqual(wa.validate_spec(self.alert), [])
        self.assertTrue(any("MARKETING" in e for e in wa.validate_spec(dict(self.alert, purpose=""))))            # no purpose = still a cold-intro rule
        self.assertTrue(any("MARKETING" in e for e in wa.validate_spec(dict(self.alert, name="iv_demo_v2"))))      # wrong name prefix
        self.assertTrue(any("MARKETING" in e for e in wa.validate_spec(dict(self.alert, buttons=[{"type": "URL", "text": "Open", "url": "https://x.example/"}]))))
        self.assertTrue(any("MARKETING" in e for e in wa.validate_spec(dict(self.alert, body="Hi {{1}} see https://x.example/offer and {{2}} ok"))))      # a link in the body
        self.assertTrue(wa.validate_spec(dict(self.alert, category="MARKETING")))      # a MARKETING spec with the alert purpose still has to carry an opt-out

    def test_components(self):
        comps = wa.build_components(self.good)
        self.assertEqual([c["type"] for c in comps], ["BODY", "FOOTER", "BUTTONS"])
        send = wa.build_send_components(["A", "B"], header_video_url="https://x/y.mp4", url_suffix="abc")
        self.assertEqual([c["type"] for c in send], ["header", "body", "button"])


class TestCli(unittest.TestCase):
    def test_email_dry_run_and_blocks(self):
        body = Path(TMP) / "b.txt"
        body.write_text("Hello,\n\nA short personal note.\nhttps://www.ivinfotech.com/campaign/abc", encoding="utf-8")
        rc, out = run("send_email.py", "--to", "owner@example.com", "--subject", "A note about your WhatsApp enquiries", "--body-file", str(body), "--lead", "Test")
        self.assertEqual(rc, 0, out)
        self.assertIn("DRY-RUN", out)
        self.assertIn("reply \"stop\"", out)
        self.assertNotIn("re_fake_key", out)
        rc, out = run("send_email.py", "--to", "bad", "--subject", "x", "--body-file", str(body))
        self.assertEqual(rc, 2)
        rc, out = run("send_email.py", "--to", "owner@example.com", "--subject", "Re: hi", "--body-file", str(body))
        self.assertEqual(rc, 2)
        self.assertIn("fake a reply", out)

    def test_wa_send_blocks_suppressed_and_invalid(self):
        C.add_suppression("<PHONE>", "test")
        rc, out = run("wa.py", "send-template", "--to", "<PHONE>", "--template", "iv_demo_v1", "--skip-remote-check", "--lead", "T")
        self.assertEqual(rc, 2)
        self.assertIn("suppression", out)
        rc, out = run("wa.py", "send-template", "--to", "123", "--template", "iv_demo_v1", "--skip-remote-check")
        self.assertEqual(rc, 2)
        self.assertIn("valid Indian mobile", out)
        rc, out = run("wa.py", "send-template", "--to", "<PHONE>", "--template", "iv_demo_v1", "--skip-remote-check", "--lead", "T",
                      "--body-param", "A", "--body-param", "B")
        self.assertEqual(rc, 0, out)
        self.assertIn("DRY-RUN", out)
        self.assertNotIn("tok_fake", out)

    def test_paused_blocks_live(self):
        (Path(os.environ["AGENT_STATE_DIR"]) / "PAUSED").write_text("test", encoding="utf-8")
        try:
            now = C.now_ist().isoformat(timespec="seconds")
            rc, out = run("wa.py", "reply", "--to", "<PHONE>", "--text", "hello", "--inbound-at", now, "--live")
            self.assertEqual(rc, 2)
            self.assertIn("PAUSED", out)
        finally:
            (Path(os.environ["AGENT_STATE_DIR"]) / "PAUSED").unlink()

    def test_wa_reply_window(self):
        rc, out = run("wa.py", "reply", "--to", "<PHONE>", "--text", "hi", "--inbound-at", "2020-01-01T10:00:00+05:30")
        self.assertEqual(rc, 2)
        self.assertIn("24h window", out)
        now = C.now_ist().isoformat(timespec="seconds")
        rc, out = run("wa.py", "reply", "--to", "<PHONE>", "--text", "hello there", "--inbound-at", now, "--lead", "T")
        self.assertEqual(rc, 0, out)
        self.assertIn("DRY-RUN", out)


if __name__ == "__main__":
    unittest.main()
