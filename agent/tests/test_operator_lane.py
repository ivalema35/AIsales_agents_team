# -*- coding: utf-8 -*-
"""Tests for the operator lane (agent/fastlane/operator_lane.py): the heartbeat's work done by ONE persistent Claude.
Run: python -m unittest discover agent/tests -v   (offline: fake CRM + fake WhatsApp from test_gate.py, fake Claude from fake_claude.py)"""
import json
import os
import subprocess
import sys
import threading
import time
import unittest
from http.server import ThreadingHTTPServer
from pathlib import Path

import test_gate as G

LANE = Path(__file__).resolve().parents[1] / "fastlane" / "operator_lane.py"
FAKE = Path(__file__).resolve().parent / "fake_claude.py"
FAST = {"poll_seconds": 0.3, "cooldown_seconds": 2, "max_tries": 2, "giveup_hours": 1, "stall_seconds": 4, "turn_timeout_seconds": 60,
        "respawn_seconds": 0.3}


def setUpModule():
    G.ROOT_TMP.mkdir(parents=True, exist_ok=True)
    G.SERVER = ThreadingHTTPServer(("127.0.0.1", 0), G.Handler)
    G.BASE = "http://127.0.0.1:%d" % G.SERVER.server_address[1]
    threading.Thread(target=G.SERVER.serve_forever, daemon=True).start()


def tearDownModule():
    G.SERVER.shutdown()
    G.SERVER.server_close()


class LaneCase(G.GateCase):
    def setUp(self):
        super().setUp()
        self.fake_dir = self.dir / "fake"
        self.fake_dir.mkdir()
        self.op = self.state / "operator"
        self.write_config(operator=dict(FAST))
        self.procs = []

    def tearDown(self):
        for p in self.procs:
            self.stop(p)
        super().tearDown()

    def env(self, **extra):
        env = os.environ.copy()
        for k in ("AGENT_CRM_URL", "AGENT_API_KEY", "OWNER_EMAIL", "AGENT_OWNER_OVERRIDE", "FASTLANE_NO_SPAWN"):
            env.pop(k, None)
        env.update(AGENT_STATE_DIR=str(self.state), AGENT_ENV_FILE=str(self.envfile), AGENT_CONFIG_FILE=str(self.cfgfile),
                   PYTHONIOENCODING="utf-8", AGENT_TEST_MODE="1", AGENT_CRM_URL=G.BASE + "/api/v1/agent", AGENT_API_KEY=G.API_KEY,
                   FASTLANE_CLAUDE_CMD=json.dumps([sys.executable, str(FAKE)]), FAKE_CLAUDE_DIR=str(self.fake_dir))
        env.update(extra)
        return env

    def start(self, **extra_env):
        p = subprocess.Popen([sys.executable, str(LANE), "run"], env=self.env(**extra_env), cwd=str(self.dir),
                             stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True, encoding="utf-8")
        self.procs.append(p)
        return p

    def stop(self, p):
        if p.poll() is None:
            self.op.mkdir(parents=True, exist_ok=True)
            (self.op / "STOP").write_text("1")
            try:
                p.wait(timeout=15)
            except subprocess.TimeoutExpired:
                p.kill()
        try:
            p.stdout.close()
        except Exception:
            pass

    def wait_for(self, cond, timeout=25, what="condition"):
        end = time.time() + timeout
        while time.time() < end:
            v = cond()
            if v:
                return v
            time.sleep(0.1)
        log = self.op / "operator.log"
        self.fail("timed out waiting for %s. lane log:\n%s" % (what, log.read_text(encoding="utf-8", errors="replace")[-2500:] if log.exists() else "(none)"))

    def todo(self, *lines):
        self.state.mkdir(parents=True, exist_ok=True)
        (self.state / "heartbeat_todo.md").write_text("# notes\n\n(none)\n" + "\n".join(lines) + "\n", encoding="utf-8")

    def received(self):
        p = self.fake_dir / "received.log"
        return [json.loads(x) for x in p.read_text(encoding="utf-8").splitlines()] if p.exists() else []

    def spawns(self):
        p = self.fake_dir / "spawns.log"
        return len(p.read_text(encoding="utf-8").splitlines()) if p.exists() else 0

    def hb_log(self):
        p = self.state / "heartbeat.log"
        return p.read_text(encoding="utf-8") if p.exists() else ""


class TestOperatorLane(LaneCase):
    def test_work_goes_to_one_persistent_session_that_keeps_its_conversation(self):
        self.todo("- [2026-10-15] request: research the Acme account (from WhatsApp #5)")
        self.start()
        self.wait_for(lambda: self.received(), what="the first turn")
        first = self.received()[0]["text"]
        self.assertIn("SESSION START", first)
        self.assertIn("WORK: to-do: - [2026-10-15] request: research the Acme account", first)
        self.wait_for(lambda: "operator lane: READY" in self.hb_log(), what="the result in heartbeat.log")
        self.todo("- [2026-10-15] request: research the Acme account (from WhatsApp #5)", "- [2026-10-15] request: second job for Beta Corp")
        self.wait_for(lambda: len(self.received()) >= 2, what="the second turn")
        second = self.received()[1]["text"]
        self.assertNotIn("SESSION START", second)
        self.assertIn("second job for Beta Corp", second)
        self.assertEqual(self.spawns(), 1, "a second Claude session was started: the conversation (memory) would be lost")

    def test_with_nothing_to_do_no_claude_is_started_at_all(self):
        self.start()
        self.wait_for(lambda: (self.op / "alive.json").exists(), what="the lane to start")
        time.sleep(1.5)
        self.assertEqual(self.spawns(), 0)
        self.assertEqual(self.received(), [])

    def test_lines_tagged_needs_desktop_are_left_for_the_desktop(self):
        self.todo("- [2026-10-15] request: scrape leads with Apify [needs-desktop]")
        self.start()
        self.wait_for(lambda: (self.op / "alive.json").exists(), what="the lane to start")
        time.sleep(1.5)
        self.assertEqual(self.spawns(), 0)

    def test_the_same_work_is_retried_after_the_cooldown_and_then_given_up_with_one_notice(self):
        self.todo("- [2026-10-15] request: a job the fake never marks done")
        self.start()
        self.wait_for(lambda: any("Operator ne ye kaam" in m["text"]["body"] for m in G.WORLD.bsp_sends if m.get("type") == "text"),
                      timeout=30, what="the give-up notice")
        self.assertEqual(len(self.received()), 2, "max_tries is 2: exactly two turns expected")
        time.sleep(3)
        self.assertEqual(len([m for m in G.WORLD.bsp_sends if "Operator ne ye kaam" in str(m)]), 1, "the owner was told more than once")
        self.assertEqual(len(self.received()), 2)

    def test_a_stalled_claude_is_restarted_and_the_work_tried_again(self):
        self.todo("- [2026-10-15] request: HANG forever")
        self.start()
        self.wait_for(lambda: self.spawns() >= 2, timeout=40, what="a restart after the stall")
        self.assertIn("silent", (self.op / "operator.log").read_text(encoding="utf-8"))

    def test_an_owner_message_is_work_when_the_fast_lane_is_down(self):
        G.WORLD.owner_inbox.append({"id": 1, "wamid": "wamid.A", "received_at": G.iso(0), "kind": "text", "text": "hi"})
        self.start()
        self.wait_for(lambda: self.received(), what="a turn for the owner message")
        self.assertIn("owner message #1 is unhandled (fast lane down", self.received()[0]["text"])

    def test_earlier_results_are_shown_to_a_new_session(self):
        self.op.mkdir(parents=True, exist_ok=True)
        (self.op / "recent.jsonl").write_text(json.dumps({"ts": "2026-10-15T05:00:00+00:00", "work": ["to-do: video for Gamma"],
                                                          "result": "built the Gamma video draft"}) + "\n", encoding="utf-8")
        self.todo("- [2026-10-15] request: continue")
        self.start()
        self.wait_for(lambda: self.received(), what="the first turn")
        self.assertIn("built the Gamma video draft", self.received()[0]["text"])

    def test_single_instance_and_clean_stop(self):
        p1 = self.start()
        self.wait_for(lambda: (self.op / "alive.json").exists(), what="the first lane")
        p2 = self.start()
        out, _ = p2.communicate(timeout=20)
        self.assertEqual(p2.returncode, 1)
        self.assertIn("already running", out)
        self.assertIsNone(p1.poll())
        (self.op / "STOP").write_text("1")
        p1.wait(timeout=15)
        self.assertEqual(p1.returncode, 0)

    def test_the_operator_session_is_locked_down(self):
        code = ("import sys, json; sys.path.insert(0, r'%s'); import operator_lane as L, fastlane as F\n"
                "print(json.dumps({'args': F.claude_args(L.DEFAULTS, 'sid', 'b', allow=L.OP_ALLOW, deny=L.OP_DENY), 'allow': L.OP_ALLOW, 'deny': L.OP_DENY}))"
                % LANE.parent)
        p = subprocess.run([sys.executable, "-c", code], env=self.env(), capture_output=True, text=True, encoding="utf-8", timeout=60, cwd=str(self.dir))
        self.assertEqual(p.returncode, 0, p.stdout + p.stderr)
        d = json.loads(p.stdout.strip().splitlines()[-1])
        a = d["args"]
        self.assertEqual(a[a.index("--permission-mode") + 1], "dontAsk")
        self.assertNotIn("--dangerously-skip-permissions", a)
        for allowed in d["allow"]:
            self.assertNotIn("--live", allowed)
            self.assertNotIn(allowed, ("Bash", "Bash(*)", "Edit", "Write", "PowerShell"))
        for needed in ("Read(./agent/.env)", "Edit(./agent/config.json)", "Edit(./agent/tools/**)", "Edit(./CLAUDE.md)",
                       "Bash(python agent/tools/send_email.py *--live*)", "Bash(python agent/tools/wa.py *--live*)", "Bash(cat *)"):
            self.assertIn(needed, d["deny"])


if __name__ == "__main__":
    unittest.main()
