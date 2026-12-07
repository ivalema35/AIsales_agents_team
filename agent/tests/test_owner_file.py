# -*- coding: utf-8 -*-
"""Tests for send_owner_file.py (a video / image / PDF to the OWNER on WhatsApp).   Run: python -m unittest discover agent/tests -v

100% offline, same fake CRM + fake WhatsApp provider as test_gate.py (which now also fakes the provider's /media upload).
"""
import json
import threading
import unittest
from http.server import ThreadingHTTPServer

import test_gate as G

MP4 = b"\x00\x00\x00\x18ftypmp42\x00\x00\x00\x00mp42isom" + b"video-bytes" * 50
PNG = b"\x89PNG\r\n\x1a\n" + b"image-bytes" * 20
PDF = b"%PDF-1.4\n" + b"pdf-bytes" * 20


def setUpModule():
    G.ROOT_TMP.mkdir(parents=True, exist_ok=True)
    G.SERVER = ThreadingHTTPServer(("127.0.0.1", 0), G.Handler)
    G.BASE = "http://127.0.0.1:%d" % G.SERVER.server_address[1]
    threading.Thread(target=G.SERVER.serve_forever, daemon=True).start()


def tearDownModule():
    G.SERVER.shutdown()
    G.SERVER.server_close()


class OwnerFileCase(G.GateCase):
    def asset(self, name="clip.mp4", data=MP4, folder="assets/riverview"):
        p = self.state / folder / name
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_bytes(data)
        return p

    def counters(self):
        p = self.state / "counters.json"
        return json.loads(p.read_text(encoding="utf-8")) if p.exists() else {}

    def events(self):
        p = self.state / "events.jsonl"
        return p.read_text(encoding="utf-8") if p.exists() else ""

    def assert_nothing_happened(self):
        self.assertEqual(G.WORLD.media_uploads, [], "a file was uploaded")
        self.assertEqual(G.WORLD.bsp_sends, [], "a message was sent")


class TestSending(OwnerFileCase):
    def test_video_is_uploaded_then_sent_to_the_owner_only(self):
        f = self.asset()
        rc, out = self.run_tool("send_owner_file.py", "--file", f, "--caption", "Riverview video")
        self.assertEqual(rc, 0, out)
        self.assertEqual(len(G.WORLD.media_uploads), 1)
        up = G.WORLD.media_uploads[0]
        self.assertTrue(up["content_type"].startswith("multipart/form-data; boundary="))
        for needle in (b'name="messaging_product"', b'name="file"; filename="clip.mp4"', b"Content-Type: video/mp4", MP4):
            self.assertIn(needle, up["raw"])
        self.assertEqual(G.WORLD.bsp_sends, [{"messaging_product": "whatsapp", "to": G.OWNER, "type": "video",
                                              "video": {"id": "media_1", "caption": "Riverview video"}}])
        self.assertEqual(self.counters()[next(iter(self.counters()))]["owner_notify"], 1)
        self.assertIn("owner_file_sent", self.events())
        self.assertNotIn(G.OWNER, out)                              # the number is only ever shown masked

    def test_pdf_is_sent_as_a_document_with_its_file_name(self):
        f = self.asset("offer.pdf", PDF, "drafts")
        rc, out = self.run_tool("send_owner_file.py", "--file", f)
        self.assertEqual(rc, 0, out)
        self.assertEqual(G.WORLD.bsp_sends[0]["type"], "document")
        self.assertEqual(G.WORLD.bsp_sends[0]["document"], {"id": "media_1", "filename": "offer.pdf"})

    def test_png_is_sent_as_an_image(self):
        rc, out = self.run_tool("send_owner_file.py", "--file", self.asset("shot.png", PNG), "--caption", "Page preview")
        self.assertEqual(rc, 0, out)
        self.assertEqual(G.WORLD.bsp_sends[0]["image"], {"id": "media_1", "caption": "Page preview"})

    def test_dry_run_checks_everything_and_touches_no_network(self):
        rc, out = self.run_tool("send_owner_file.py", "--file", self.asset(), "--dry-run", crm="none")
        self.assertEqual(rc, 0, out)
        self.assertIn("dry-run", out)
        self.assert_nothing_happened()
        self.assertEqual(G.WORLD.log, [])


class TestRefusals(OwnerFileCase):
    def refused(self, *args, **kw):
        rc, out = self.run_tool("send_owner_file.py", *args, **kw)
        self.assertEqual(rc, 2, out)
        self.assertIn("BLOCKED", out)
        self.assert_nothing_happened()
        return out

    def test_a_file_outside_the_allowed_folders_is_refused(self):
        outside = self.dir / "elsewhere.mp4"
        outside.write_bytes(MP4)
        self.refused("--file", outside)
        self.refused("--file", self.envfile)

    def test_dot_dot_tricks_are_refused(self):
        self.asset()
        self.refused("--file", str(self.state / "assets" / "riverview" / ".." / ".." / ".." / "fake.env"))

    def test_other_file_types_are_refused(self):
        for name, data in (("leads.csv", b"a,b\n1,2\n"), ("notes.txt", b"hello"), ("run.exe", b"MZ")):
            self.refused("--file", self.asset(name, data))

    def test_a_renamed_file_is_refused(self):
        self.refused("--file", self.asset("fake.mp4", b"this is just text, not a video"))
        self.refused("--file", self.asset("fake.pdf", MP4))

    def test_too_big_and_empty_and_missing_files_are_refused(self):
        self.refused("--file", self.asset("big.mp4", MP4 + b"\x00" * (16 * 1024 * 1024)))
        self.refused("--file", self.asset("empty.mp4", b""))
        self.refused("--file", self.state / "assets" / "nope.mp4")

    def test_a_caption_that_looks_like_an_approval_request_is_refused(self):
        self.refused("--file", self.asset(), "--caption", "Please reply OK K7M2Q to send")
        self.refused("--file", self.asset(), "--caption", "x" * 901)


class TestDelivery(OwnerFileCase):
    def test_closed_window_sends_nothing(self):
        G.WORLD.within_24h = False
        rc, out = self.run_tool("send_owner_file.py", "--file", self.asset())
        self.assertEqual(rc, 1, out)
        self.assertIn("window", out)
        self.assert_nothing_happened()

    def test_daily_limit_blocks_the_file(self):
        self.write_config(daily_caps={"owner_notify": 0})
        rc, out = self.run_tool("send_owner_file.py", "--file", self.asset())
        self.assertEqual(rc, 1, out)
        self.assertIn("daily limit", out)
        self.assert_nothing_happened()

    def test_provider_refusing_the_upload_means_nothing_was_sent(self):
        G.WORLD.media_fail = True
        rc, out = self.run_tool("send_owner_file.py", "--file", self.asset())
        self.assertEqual(rc, 1, out)
        self.assertIn("Nothing was sent", out)
        self.assertEqual(G.WORLD.bsp_sends, [])
        self.assertEqual(self.counters(), {})

    def test_provider_refusing_the_message_is_a_plain_failure(self):
        G.WORLD.bsp_fail = True
        rc, out = self.run_tool("send_owner_file.py", "--file", self.asset())
        self.assertEqual(rc, 1, out)
        self.assertIn("refused the message", out)
        self.assertIn("owner_file_failed", self.events())

    def test_a_send_with_no_answer_is_an_unknown_outcome_that_is_counted(self):
        G.WORLD.bsp_answer = "drop"                                 # the provider took the message, the answer never came back
        rc, out = self.run_tool("send_owner_file.py", "--file", self.asset(), extra_env={"AGENT_HTTP_TIMEOUT": "5"})
        self.assertEqual(rc, 3, out)
        self.assertIn("DO NOT retry", out)
        self.assertEqual(len(G.WORLD.bsp_sends), 1)
        self.assertEqual(self.counters()[next(iter(self.counters()))]["owner_notify"], 1)
        self.assertIn("owner_file_unknown", self.events())


class TestOwnerOutbox(OwnerFileCase):
    """Everything the owner is sent is copied to agent/state/owner_outbox.jsonl so the other worker (fast lane / desktop operator)
    can see it. Found 2026-10-15: the owner answered a message only one of the two workers had sent."""

    def outbox(self):
        p = self.state / "owner_outbox.jsonl"
        return [json.loads(x) for x in p.read_text(encoding="utf-8").splitlines()] if p.exists() else []

    def test_a_text_message_is_recorded_with_its_sender(self):
        rc, out = self.run_tool("notify_owner.py", "--text", "Video bhej diya, mil gaya ho to batana")
        self.assertEqual(rc, 0, out)
        rc, out = self.run_tool("notify_owner.py", "--text", "my interim update", extra_env={"AGENT_SOURCE": "fastlane-child"})
        self.assertEqual(rc, 0, out)
        rows = self.outbox()
        self.assertEqual([(r["source"], r["channel"], r["text"]) for r in rows],
                         [("operator", "whatsapp", "Video bhej diya, mil gaya ho to batana"), ("fastlane-child", "whatsapp", "my interim update")])

    def test_a_file_is_recorded_too(self):
        rc, out = self.run_tool("send_owner_file.py", "--file", self.asset(), "--caption", "Riverview video")
        self.assertEqual(rc, 0, out)
        row = self.outbox()[0]
        self.assertEqual((row["source"], row["channel"]), ("operator", "whatsapp-file"))
        self.assertEqual(row["text"], "[video file clip.mp4] Riverview video")

    def test_an_approval_request_is_not_copied_because_it_carries_a_code(self):
        rc, out = self.run_tool("propose.py", "email", "--to", G.LEAD_EMAIL, "--subject", "A note about your enquiries",
                                "--body-file", self.body_file(), "--lead", "Acme")
        self.assertEqual(rc, 0, out)
        rows = self.outbox()
        self.assertEqual(len(rows), 1)
        self.assertTrue(rows[0]["text"].startswith("[approval request sent"))
        self.assertNotIn(next(iter(G.WORLD.approvals)), json.dumps(rows))

    def test_a_dry_run_or_a_closed_window_records_nothing(self):
        self.run_tool("notify_owner.py", "--text", "preview only", "--dry-run", crm="none")
        G.WORLD.within_24h = False
        self.run_tool("send_owner_file.py", "--file", self.asset())
        self.assertEqual(self.outbox(), [])


if __name__ == "__main__":
    unittest.main()
