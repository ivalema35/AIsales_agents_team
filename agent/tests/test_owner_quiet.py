# -*- coding: utf-8 -*-
"""Tests for owner-quiet mode (agent/state/OWNER_QUIET): the tools send the OWNER nothing while the file exists.
Run:  python -m unittest agent/tests/test_owner_quiet.py -v   (offline; no network is used: if a test tried to message the owner it would fail)"""
import json
import os
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

TOOLS = Path(__file__).resolve().parents[1] / "tools"
_TMP = tempfile.mkdtemp(prefix="agent_quiet_")
sys.path.insert(0, str(TOOLS))


class QuietCase(unittest.TestCase):
    """The tool modules import common.py, which reads the state folder at import time; they are imported here (in setUp, after every test
    module has set its environment, like test_gate.py) and the state folder is then replaced by a temp folder for the length of each test."""

    def setUp(self):
        global C, notify_owner, send_owner_file
        import common as C
        import notify_owner
        import send_owner_file
        self.dir = Path(tempfile.mkdtemp(prefix="quiet_state_", dir=_TMP))
        p = mock.patch.object(C, "STATE", self.dir)
        p.start()
        self.addCleanup(p.stop)

    def events(self):
        f = self.dir / "events.jsonl"
        return [json.loads(x) for x in f.read_text(encoding="utf-8").splitlines()] if f.exists() else []


class TestNotify(QuietCase):
    def test_quiet_mode_sends_nothing_and_says_so(self):
        (self.dir / "OWNER_QUIET").write_text("on", encoding="utf-8")
        with mock.patch.object(notify_owner, "_send_whatsapp", side_effect=AssertionError("WhatsApp used")), \
                mock.patch.object(notify_owner, "_send_email", side_effect=AssertionError("email used")), \
                mock.patch.object(notify_owner, "owner_window_open", side_effect=AssertionError("CRM asked")):
            r = notify_owner.notify("Lead X replied: wants a price.")
        self.assertTrue(r["ok"])
        self.assertTrue(r["suppressed"])
        self.assertEqual(r["channel"], "quiet")
        self.assertIn("NOT messaged", r["detail"])
        self.assertEqual([e["kind"] for e in self.events()], ["owner_notify_suppressed"])
        self.assertFalse((self.dir / "owner_outbox.jsonl").exists())          # the owner never saw it, so it is not in the "what he saw" log
        kept = [json.loads(x) for x in (self.dir / "owner_suppressed.jsonl").read_text(encoding="utf-8").splitlines()]
        self.assertEqual([k["text"] for k in kept], ["Lead X replied: wants a price."])      # kept for the attended chat: what the owner missed
        self.assertEqual(C.used_today("owner_notify"), 0)                     # and it does not use up the daily limit

    def test_a_bad_message_is_still_refused_in_quiet_mode(self):
        (self.dir / "OWNER_QUIET").write_text("on", encoding="utf-8")
        with self.assertRaises(ValueError):
            notify_owner.notify("Please reply OK K7M2Q to approve")           # approval-look-alike text is refused first, as before
        with self.assertRaises(ValueError):
            notify_owner.notify("   ")

    def test_without_the_file_the_normal_path_runs(self):
        with mock.patch.object(notify_owner, "owner_window_open", return_value=(True, "window open")), \
                mock.patch.object(notify_owner, "_send_whatsapp", return_value=(True, "sent on WhatsApp", False)) as w:
            r = notify_owner.notify("hello owner")
        self.assertTrue(r["ok"])
        self.assertEqual(r["channel"], "whatsapp")
        self.assertNotIn("suppressed", r)
        w.assert_called_once()


class TestOwnerFile(QuietCase):
    def test_a_file_is_not_sent_in_quiet_mode(self):
        (self.dir / "OWNER_QUIET").write_text("on", encoding="utf-8")
        video = self.dir / "clip.mp4"
        video.write_bytes(b"\x00\x00\x00\x18ftypmp42" + b"\x00" * 64)
        with mock.patch.object(send_owner_file, "check_file", return_value=(video, "video", "video/mp4", 100)), \
                mock.patch.object(send_owner_file.N, "owner_window_open", side_effect=AssertionError("CRM asked")):
            r = send_owner_file.send_file(str(video), "caption")
        self.assertFalse(r["ok"])
        self.assertIn("owner-quiet mode", r["detail"])


class TestProposeInQuietMode(QuietCase):
    def test_propose_refuses_instead_of_creating_an_approval_nobody_can_see(self):
        (self.dir / "OWNER_QUIET").write_text("on", encoding="utf-8")
        body = self.dir / "body.txt"
        body.write_text("Hello,\n\nA short note.\n", encoding="utf-8")
        env = dict(os.environ, AGENT_STATE_DIR=str(self.dir), AGENT_ENV_FILE=str(self.dir / "x.env"), AGENT_CONFIG_FILE=str(self.dir / "x.json"))
        (self.dir / "x.env").write_text("", encoding="utf-8")
        res = subprocess.run([sys.executable, str(TOOLS / "propose.py"), "email", "--to", "lead@example.com", "--subject", "Hello",
                              "--body-file", str(body)], capture_output=True, text=True, env=env, timeout=60)
        out = res.stdout + res.stderr
        self.assertEqual(res.returncode, 2, out)
        self.assertIn("owner-quiet mode is ON", out)
        self.assertNotIn("APPROVAL CODE", out)


if __name__ == "__main__":
    unittest.main()
