# -*- coding: utf-8 -*-
"""Tests for the Telegram lane (agent/fastlane/telegram_lane.py) and the Telegram side of notify_owner.py / send_owner_file.py.
Run: python -m unittest discover agent/tests -v   (100% offline: a fake Telegram server on localhost + the fake Claude)"""
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
import threading
import time
import unittest
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

HERE = Path(__file__).resolve().parent
LANE = HERE.parents[0] / "fastlane" / "telegram_lane.py"
TOOLS = HERE.parents[0] / "tools"
FAKE = HERE / "fake_claude.py"
TOKEN = "123456:FAKE_telegram_token_abcdef"
OWNER = 777001
MP4 = b"\x00\x00\x00\x18ftypmp42\x00\x00\x00\x00mp42isom" + b"video-bytes" * 40


class FakeTelegram:
    def reset(self):
        self.updates, self.sent, self.actions, self.files = [], [], [], []
        self.fail_send = False
        self.offsets_seen = []


TG = FakeTelegram()
TG.reset()
SERVER, BASE = None, ""


class Handler(BaseHTTPRequestHandler):
    protocol_version = "HTTP/1.0"

    def log_message(self, *a):
        pass

    def reply(self, obj, code=200):
        raw = json.dumps(obj).encode("utf-8")
        self.send_response(code)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(raw)))
        self.end_headers()
        self.wfile.write(raw)

    def do_POST(self):
        n = int(self.headers.get("Content-Length") or 0)
        raw = self.rfile.read(n) if n else b""
        m = re.fullmatch(r"/bot(.+?)/(\w+)", self.path)
        if not m or m.group(1) != TOKEN:
            return self.reply({"ok": False, "description": "Unauthorized"}, 401)
        method = m.group(2)
        ctype = self.headers.get("Content-Type", "")
        body = json.loads(raw) if raw and ctype.startswith("application/json") else {}
        if method == "getUpdates":
            off = int(body.get("offset") or 0)
            TG.offsets_seen.append(off)
            TG.updates = [u for u in TG.updates if u["update_id"] >= off]      # Telegram forgets what the offset confirmed
            if not TG.updates:
                time.sleep(0.15)
            return self.reply({"ok": True, "result": list(TG.updates)})
        if method == "sendMessage":
            if TG.fail_send:
                return self.reply({"ok": False, "description": "Bad Request: chat not found"}, 400)
            TG.sent.append(body)
            return self.reply({"ok": True, "result": {"message_id": len(TG.sent)}})
        if method == "sendChatAction":
            TG.actions.append(body)
            return self.reply({"ok": True, "result": True})
        if method in ("sendVideo", "sendPhoto", "sendDocument"):
            TG.files.append({"method": method, "content_type": ctype, "raw": raw})
            return self.reply({"ok": True, "result": {"message_id": 5}})
        return self.reply({"ok": False, "description": "unknown method"}, 404)


def setUpModule():
    global SERVER, BASE
    SERVER = ThreadingHTTPServer(("127.0.0.1", 0), Handler)
    BASE = "http://127.0.0.1:%d" % SERVER.server_address[1]
    threading.Thread(target=SERVER.serve_forever, daemon=True).start()


def tearDownModule():
    SERVER.shutdown()
    SERVER.server_close()


def update(uid, text=None, sender=OWNER, chat_type="private", **fields):
    msg = {"message_id": uid, "from": {"id": sender}, "chat": {"id": sender, "type": chat_type}, "date": int(time.time())}
    if text is not None:
        msg["text"] = text
    msg.update(fields)
    return {"update_id": uid, "message": msg}


class TgCase(unittest.TestCase):
    def setUp(self):
        TG.reset()
        self.dir = Path(tempfile.mkdtemp(prefix="tg_"))
        self.state = self.dir / "state"
        self.fl = self.state / "fastlane"
        self.fake_dir = self.dir / "fake"
        self.fake_dir.mkdir()
        (self.dir / "e.env").write_text("TELEGRAM_BOT_TOKEN=%s\nTELEGRAM_OWNER_ID=%d\nOWNER_CHANNEL=telegram\n" % (TOKEN, OWNER), encoding="utf-8")
        (self.dir / "c.json").write_text(json.dumps({
            "daily_caps": {"owner_notify": 500},
            "fastlane": {"stall_seconds": 6, "turn_timeout_seconds": 60, "respawn_seconds": 0.3, "tg_long_poll_seconds": 1}}), encoding="utf-8")
        self.procs = []

    def tearDown(self):
        for p in self.procs:
            self.stop(p)
        shutil.rmtree(self.dir, ignore_errors=True)

    def env(self, **extra):
        env = os.environ.copy()
        for k in ("TELEGRAM_BOT_TOKEN", "TELEGRAM_OWNER_ID", "OWNER_CHANNEL", "AGENT_CRM_URL", "AGENT_API_KEY", "FASTLANE_NO_SPAWN"):
            env.pop(k, None)
        env.update(AGENT_STATE_DIR=str(self.state), AGENT_ENV_FILE=str(self.dir / "e.env"), AGENT_CONFIG_FILE=str(self.dir / "c.json"),
                   PYTHONIOENCODING="utf-8", AGENT_TEST_MODE="1", TELEGRAM_API_BASE=BASE,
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
            self.fl.mkdir(parents=True, exist_ok=True)
            (self.fl / "STOP").write_text("1")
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
        log = self.fl / "fastlane.log"
        self.fail("timed out waiting for %s. log:\n%s" % (what, log.read_text(encoding="utf-8", errors="replace")[-2500:] if log.exists() else "(none)"))

    def wait_ready(self):
        def ready():
            try:
                return json.loads((self.fl / "alive.json").read_text(encoding="utf-8")).get("claude_ready")
            except Exception:
                return False
        self.wait_for(ready, what="Claude to be ready")

    def texts(self):
        return [m["text"] for m in TG.sent]

    def received(self):
        p = self.fake_dir / "received.log"
        return [json.loads(x)["text"] for x in p.read_text(encoding="utf-8").splitlines()] if p.exists() else []

    def ledger(self):
        p = self.fl / "ledger.jsonl"
        return [json.loads(x) for x in p.read_text(encoding="utf-8").splitlines()] if p.exists() else []


class TestTelegramLane(TgCase):
    def test_owner_message_is_answered_on_telegram_with_typing(self):
        self.start()
        self.wait_ready()
        TG.updates.append(update(1, "hello there"))
        self.wait_for(self.texts, what="the answer")
        self.assertEqual(self.texts(), ["Reply to: 1"])
        self.assertEqual(TG.sent[0]["chat_id"], OWNER)
        self.assertTrue(TG.actions and TG.actions[0]["action"] == "typing", "no 'typing...' was shown")
        self.assertEqual([t for t in self.received() if "[TG#" in t], ["[TG#1 text] hello there"])
        self.wait_for(lambda: any(e.get("how") == "answered" for e in self.ledger()), what="the ledger to show it answered")

    def test_only_the_owner_in_a_private_chat_is_listened_to(self):
        self.start()
        self.wait_ready()
        TG.updates += [update(1, "let me in", sender=999), update(2, "group talk", chat_type="supergroup")]
        self.wait_for(lambda: TG.offsets_seen and max(TG.offsets_seen) >= 3, what="both strangers' updates to be passed over")
        time.sleep(0.5)
        self.assertEqual(TG.sent, [])
        self.assertEqual([t for t in self.received() if "[TG#" in t], [])
        self.assertEqual(self.ledger(), [])

    def test_the_offset_moves_only_after_the_ledger_and_a_restart_does_not_repeat_a_message(self):
        p = self.start()
        self.wait_ready()
        TG.updates.append(update(5, "first"))
        self.wait_for(self.texts)
        self.stop(p)
        self.assertEqual(json.loads((self.fl / "tg_offset.json").read_text(encoding="utf-8"))["offset"], 6)
        TG.updates.append(update(5, "first"))             # Telegram re-sends it (our offset was not confirmed in time)
        self.start()
        self.wait_for(lambda: TG.offsets_seen and TG.offsets_seen[-1] >= 6, what="the restarted lane to poll")
        time.sleep(1)
        self.assertEqual(len([t for t in self.received() if "[TG#5" in t]), 1, "the same message was handled twice")

    def test_unfinished_message_in_the_ledger_is_answered_after_a_restart(self):
        self.fl.mkdir(parents=True, exist_ok=True)
        (self.fl / "ledger.jsonl").write_text(json.dumps({"ev": "recv", "wamid": "tg:9", "id": 9, "kind": "text", "text": "left over",
                                                          "received_at": "2026-10-15T05:00:00+00:00", "seen": time.time()}) + "\n", encoding="utf-8")
        self.start()
        self.wait_for(self.texts, what="the answer to the recovered message")
        self.assertEqual(self.texts(), ["Reply to: 9"])

    def test_status_and_start_work_without_claude(self):
        self.start(FASTLANE_NO_SPAWN="1")
        TG.updates.append(update(1, "/start"))
        self.wait_for(self.texts)
        self.assertIn("AI sales assistant", self.texts()[0])
        TG.updates.append(update(2, "/status@some_bot"))
        self.wait_for(lambda: len(self.texts()) >= 2)
        self.assertTrue(self.texts()[1].startswith("Status"))

    def test_stop_creates_the_paused_file_and_resume_removes_it(self):
        self.start(FASTLANE_NO_SPAWN="1")
        TG.updates.append(update(1, "/stop"))
        self.wait_for(self.texts)
        self.assertIn("Sab rok diya", self.texts()[0])
        self.assertTrue((self.state / "PAUSED").exists())
        TG.updates.append(update(2, "RESUME"))
        self.wait_for(lambda: len(self.texts()) >= 2)
        self.assertIn("Resume ho gaya", self.texts()[1])
        self.assertFalse((self.state / "PAUSED").exists())

    def test_a_photo_reaches_claude_as_a_tagged_placeholder(self):
        self.start()
        self.wait_ready()
        TG.updates.append(update(3, None, photo=[{"file_id": "x"}], caption="the site"))
        self.wait_for(self.texts)
        self.assertEqual([t for t in self.received() if "[TG#" in t], ["[TG#3 image] [photo] the site"])

    def test_a_failing_send_is_retried_and_then_recorded(self):
        self.start()
        self.wait_ready()
        TG.fail_send = True
        TG.updates.append(update(1, "hello"))
        self.wait_for(lambda: any(e.get("how") == "send_failed" for e in self.ledger()), timeout=30, what="the failed send to be recorded")

    def test_without_a_token_nothing_starts(self):
        (self.dir / "e.env").write_text("OWNER_CHANNEL=telegram\n", encoding="utf-8")
        p = subprocess.run([sys.executable, str(LANE), "run"], env=self.env(), capture_output=True, text=True, encoding="utf-8", timeout=30, cwd=str(self.dir))
        self.assertEqual(p.returncode, 2)
        self.assertIn("TELEGRAM_BOT_TOKEN", p.stdout)


class TestOwnerToolsOnTelegram(TgCase):
    def run_tool(self, tool, *args):
        p = subprocess.run([sys.executable, str(TOOLS / tool), *map(str, args)], env=self.env(), capture_output=True, text=True,
                           encoding="utf-8", timeout=60, cwd=str(self.dir))
        self.assertNotIn(TOKEN, p.stdout + p.stderr, "the bot token was printed")
        return p.returncode, p.stdout + p.stderr

    def test_notify_owner_uses_telegram_without_any_24h_window(self):
        rc, out = self.run_tool("notify_owner.py", "--text", "Video ready hai")
        self.assertEqual(rc, 0, out)
        self.assertIn("telegram", out)
        self.assertEqual([(m["chat_id"], m["text"]) for m in TG.sent], [(OWNER, "Video ready hai")])
        row = json.loads((self.state / "owner_outbox.jsonl").read_text(encoding="utf-8").splitlines()[0])
        self.assertEqual(row["channel"], "telegram")

    def test_send_owner_file_sends_a_video_on_telegram(self):
        clip = self.state / "assets" / "demo" / "clip.mp4"
        clip.parent.mkdir(parents=True)
        clip.write_bytes(MP4)
        rc, out = self.run_tool("send_owner_file.py", "--file", clip, "--caption", "Demo video")
        self.assertEqual(rc, 0, out)
        f = TG.files[0]
        self.assertEqual(f["method"], "sendVideo")
        for needle in (b'name="chat_id"', str(OWNER).encode(), b'name="caption"', b"Demo video", b'name="video"; filename="clip.mp4"', MP4):
            self.assertIn(needle, f["raw"])

    def test_a_telegram_failure_is_reported_and_does_not_crash(self):
        TG.fail_send = True
        rc, out = self.run_tool("notify_owner.py", "--text", "will not arrive")
        self.assertEqual(rc, 1, out)
        self.assertNotIn("Traceback", out)


if __name__ == "__main__":
    unittest.main()
