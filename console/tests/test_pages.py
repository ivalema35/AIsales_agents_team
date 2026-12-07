# -*- coding: utf-8 -*-
"""Tests for the PUBLIC lead pages (/p/<slug>) of the Agent Console. Run from the repo root:  python -m unittest discover console/tests -v"""
import json
import os
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from test_console import ConsoleCase, KEY  # noqa: E402

SLUG = "demo-page-abc123"
DESKTOP = {"User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 Chrome/120 Safari/537.36"}
PHONE = {"User-Agent": "Mozilla/5.0 (Linux; Android 13; Pixel 7) AppleWebKit/537.36 Chrome/120 Mobile Safari/537.36"}
BOT = {"User-Agent": "WhatsApp/2.23.20.0 A"}


class PagesCase(ConsoleCase):
    def setUp(self):
        os.environ["CONSOLE_PAGES_ENABLED"] = "1"                 # the public pages are off by default; these tests need them on
        self.addCleanup(os.environ.pop, "CONSOLE_PAGES_ENABLED", None)
        super().setUp()
        d = self.dir / "pages" / SLUG
        (d / "fonts").mkdir(parents=True)
        (d / "index.html").write_text("<!doctype html><title>Demo for Pride Aura</title><p>hello</p>", encoding="utf-8")
        (d / "page.css").write_text("body{color:#000}", encoding="utf-8")
        (d / "video.mp4").write_bytes(bytes(range(256)) * 8)
        (d / "fonts" / "inter.woff2").write_bytes(b"wOF2" + b"0" * 60)
        (self.dir / "pages" / "secret.txt").write_text("not for the public", encoding="utf-8")
        (d / ".env").write_text("SECRET=1", encoding="utf-8")


class TestPagesOffByDefault(ConsoleCase):
    def test_the_public_pages_do_not_exist_unless_enabled(self):
        d = self.dir / "pages" / SLUG
        d.mkdir(parents=True)
        (d / "index.html").write_text("<p>hello</p>", encoding="utf-8")
        for path in ("/p/" + SLUG, "/p/%s/page.css" % SLUG):
            self.assertEqual(self.client.get(path).status_code, 404, path)


class TestPublicPages(PagesCase):
    def test_page_opens_without_login_with_the_right_headers(self):
        r = self.client.get("/p/" + SLUG, headers=DESKTOP)
        self.assertEqual(r.status_code, 200)
        self.assertIn("Demo for Pride Aura", r.get_data(as_text=True))
        h = r.headers
        self.assertIn("noindex", h["X-Robots-Tag"])
        self.assertEqual(h["Cache-Control"], "no-cache")
        self.assertIn("media-src 'self'", h["Content-Security-Policy"])
        self.assertIn("script-src 'self'", h["Content-Security-Policy"])
        self.assertNotIn("unsafe-inline", h["Content-Security-Policy"])
        self.assertEqual(h["Referrer-Policy"], "no-referrer")
        self.assertEqual(self.client.get("/").status_code, 302)                       # the dashboard itself is still behind the login

    def test_files_are_served_cached_and_the_video_supports_range(self):
        for name, kind in (("page.css", "text/css"), ("fonts/inter.woff2", ""), ("video.mp4", "video/mp4")):
            r = self.client.get("/p/%s/%s" % (SLUG, name))
            self.assertEqual(r.status_code, 200, name)
            self.assertIn("max-age=3600", r.headers["Cache-Control"])
            if kind:
                self.assertIn(kind, r.headers["Content-Type"])
        r = self.client.get("/p/%s/video.mp4" % SLUG, headers={"Range": "bytes=0-99"})
        self.assertEqual(r.status_code, 206)
        self.assertEqual(len(r.get_data()), 100)
        self.assertTrue(r.headers["Content-Range"].startswith("bytes 0-99/"))

    def test_unknown_malformed_and_hostile_paths_are_404(self):
        for path in ("/p/nope-nope-123456", "/p/Demo-Page-ABC123", "/p/ab", "/p/-demo-page-abc", "/p/demo_page_abc123", "/p/%2e%2e%2f%2e%2e", "/p/" + SLUG + "x",
                     "/p/%s/../secret.txt" % SLUG, "/p/%s/%%2e%%2e/secret.txt" % SLUG, "/p/%s/..%%2fsecret.txt" % SLUG, "/p/%s/.env" % SLUG, "/p/%s/fonts/../../secret.txt" % SLUG,
                     "/p/%s/a/b/c.txt" % SLUG, "/p/%s/fonts/nope.woff2" % SLUG, "/p/%s/page.css/" % SLUG, "/p/%s/%%00" % SLUG, "/p/%s/index.html%%00.png" % SLUG):
            r = self.client.get(path)
            self.assertIn(r.status_code, (404, 308, 301), path)
            self.assertNotIn(b"not for the public", r.get_data(), path)
            self.assertNotIn(b"SECRET=1", r.get_data(), path)

    def test_only_get_is_allowed(self):
        for method in ("post", "put", "delete", "patch"):
            self.assertEqual(getattr(self.client, method)("/p/" + SLUG).status_code, 405, method)

    def test_views_count_people_not_bots(self):
        self.client.get("/p/" + SLUG, headers=DESKTOP)
        self.client.get("/p/" + SLUG, headers=PHONE)
        self.client.get("/p/" + SLUG, headers=BOT)
        self.client.get("/p/%s/video.mp4" % SLUG, headers=DESKTOP)                    # a file is not a view
        r = self.api("get", "/v1/pageviews").get_json()["items"]
        self.assertEqual(r[SLUG]["views"], 2)
        self.assertEqual(r[SLUG]["mobile"], 1)
        self.assertTrue(r[SLUG]["last"])
        self.assertEqual(self.client.get("/v1/pageviews").status_code, 401)           # the numbers are for the agent only

    def test_leads_page_shows_whether_the_page_was_opened(self):
        self.add("lead", {"name": "Pride Group - Pride Aura", "grade": "B", "status": "researched", "page_slug": SLUG})
        self.assertIn("Page not opened yet", self.html("/leads"))
        self.client.get("/p/" + SLUG, headers=PHONE)
        self.client.get("/p/" + SLUG, headers=DESKTOP)
        page = self.html("/leads")
        self.assertIn("Opened 2 times", page)
        self.assertIn('href="/p/%s"' % SLUG, page)

    def test_a_bad_page_slug_on_a_lead_is_ignored(self):
        self.add("lead", {"name": "Odd Co", "grade": "B", "page_slug": "../../etc/passwd"})
        page = self.html("/leads")
        self.assertNotIn("passwd", page)
        self.assertNotIn("View their page", page)


if __name__ == "__main__":
    unittest.main()
