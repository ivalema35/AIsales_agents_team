# -*- coding: utf-8 -*-
"""Tests for heartbeat_check.py (the cheap no-model look that decides whether the desktop heartbeat has any work).
Run: python -m unittest discover agent/tests -v   (offline; same fake CRM as test_gate.py)"""
import json
import threading
import time
import unittest
from datetime import datetime, timedelta, timezone
from http.server import ThreadingHTTPServer

import test_gate as G

IST = timezone(timedelta(hours=5, minutes=30))


def setUpModule():
    G.ROOT_TMP.mkdir(parents=True, exist_ok=True)
    G.SERVER = ThreadingHTTPServer(("127.0.0.1", 0), G.Handler)
    G.BASE = "http://127.0.0.1:%d" % G.SERVER.server_address[1]
    threading.Thread(target=G.SERVER.serve_forever, daemon=True).start()


def tearDownModule():
    G.SERVER.shutdown()
    G.SERVER.server_close()


class HeartbeatCheckCase(G.GateCase):
    def check(self, *args, crm="up"):
        rc, out = self.run_tool("heartbeat_check.py", *args, crm=crm)
        self.assertEqual(rc, 0, out)
        return out

    def fastlane_alive(self, fresh=True):
        d = self.state / "fastlane"
        d.mkdir(parents=True, exist_ok=True)
        (d / "alive.json").write_text(json.dumps({"claude_ready": True, "ts": time.time() - (0 if fresh else 600)}), encoding="utf-8")

    def todo(self, *lines):
        self.state.mkdir(parents=True, exist_ok=True)
        (self.state / "heartbeat_todo.md").write_text("# notes\n\n(none)\n" + "\n".join(lines) + "\n", encoding="utf-8")

    def owner_msg(self, hours_ago):
        G.WORLD.owner_inbox.append({"id": 1, "wamid": "wamid.A", "received_at": G.iso(hours_ago), "kind": "text", "text": "hi"})


class TestHeartbeatCheck(HeartbeatCheckCase):
    def test_nothing_to_do_is_idle(self):
        self.fastlane_alive()
        self.todo("DONE 2026-10-15 something finished", "- [2026-10-15] CANCELLED by owner: do not run")
        self.assertIn("IDLE", self.check())

    def test_idle_runs_write_at_most_one_log_line_per_half_hour(self):
        self.fastlane_alive()
        for _ in range(3):
            self.assertIn("IDLE", self.check())
        log = (self.state / "heartbeat.log").read_text(encoding="utf-8").splitlines()
        self.assertEqual(len(log), 1)
        self.assertIn("idle", log[0])

    def test_an_open_todo_line_is_work_and_done_or_cancelled_lines_are_not(self):
        self.fastlane_alive()
        self.todo("- [2026-10-15] request: build the page for Acme", "DONE 2026-10-14 old job")
        out = self.check()
        self.assertIn("WORK: to-do: - [2026-10-15] request: build the page for Acme", out)
        self.assertNotIn("old job", out)
        self.assertNotIn("IDLE", out)

    def test_with_the_fast_lane_alive_a_fresh_owner_message_is_left_to_it_but_a_stuck_one_is_work(self):
        self.fastlane_alive()
        self.owner_msg(hours_ago=0.0)
        self.assertIn("IDLE", self.check())
        G.WORLD.owner_inbox.clear()
        self.owner_msg(hours_ago=0.1)                      # 6 minutes old: the fast lane failed on it
        self.assertIn("WORK: owner message #1 is unhandled", self.check())

    def test_with_the_fast_lane_down_every_owner_message_is_work(self):
        self.owner_msg(hours_ago=0.0)
        out = self.check()
        self.assertIn("WORK: owner message #1 is unhandled (fast lane down", out)
        self.assertIn("NOTICE: the WhatsApp fast lane is NOT running", out)

    def test_a_stale_alive_file_means_the_fast_lane_is_down(self):
        self.fastlane_alive(fresh=False)
        self.assertIn("NOTICE: the WhatsApp fast lane is NOT running", self.check())

    def test_a_new_lead_reply_is_work(self):
        self.fastlane_alive()
        (self.state).mkdir(parents=True, exist_ok=True)
        (self.state / "heartbeat.json").write_text(json.dumps({"last_inbound_id": 2}), encoding="utf-8")
        G.WORLD.inbound = [{"id": 2, "phone": "<PHONE>"}]
        self.assertIn("IDLE", self.check())
        G.WORLD.inbound.append({"id": 3, "phone": "<PHONE>"})
        self.assertIn("WORK: a lead replied", self.check())

    def test_an_approved_but_unused_code_is_work_and_a_consumed_one_is_not(self):
        self.fastlane_alive()
        code = G.WORLD.add_approval("a" * 64, status="approved")
        now = datetime.now(IST).isoformat(timespec="seconds")
        self.state.mkdir(parents=True, exist_ok=True)
        (self.state / "events.jsonl").write_text(json.dumps({"ts": now, "kind": "proposal_created", "code": code}) + "\n", encoding="utf-8")
        self.assertIn("approval %s was granted" % code, self.check("--desktop"))
        self.assertIn("IDLE", self.check(), "the operator lane cannot do live sends: an approved code is the desktop's work")
        G.WORLD.approvals[code]["status"] = "consumed"
        self.assertIn("IDLE", self.check("--desktop"))

    def test_lines_tagged_needs_desktop_belong_to_the_desktop_only(self):
        self.fastlane_alive()
        self.todo("- [2026-10-15] request: scrape leads with Apify [needs-desktop]", "- [2026-10-15] request: draft an email")
        op = self.check()
        self.assertIn("draft an email", op)
        self.assertNotIn("Apify", op)
        desk = self.check("--desktop")
        self.assertIn("scrape leads with Apify", desk)
        self.assertNotIn("draft an email", desk)

    def test_the_desktop_mode_ignores_owner_messages_and_lead_replies(self):
        self.owner_msg(hours_ago=0.2)
        G.WORLD.inbound = [{"id": 9, "phone": "<PHONE>"}]
        self.assertIn("IDLE", self.check("--desktop"))

    def test_an_unreachable_crm_is_reported_as_attention(self):
        self.assertIn("ATTENTION: CRM unreachable", self.check(crm="down"))


if __name__ == "__main__":
    unittest.main()
