# -*- coding: utf-8 -*-
"""Tests for agent/tools/email_theme.py (the designed first-touch email) and its use in send_email.build_bodies.
Run:  python -m unittest agent/tests/test_email_theme.py -v    (offline; nothing is sent)"""
import re
import sys
import unittest
from pathlib import Path

TOOLS = Path(__file__).resolve().parents[1] / "tools"
sys.path.insert(0, str(TOOLS))
import email_theme as ET  # noqa: E402  (pure: does not import common.py)


def send_email_module():
    """send_email.py imports common.py, which reads the state folder at import time. Import it only when a test needs it (after every
    test module has set its environment), exactly like test_gate.py does, so this file cannot change the state folder of the others."""
    import send_email
    return send_email

PAGE = "https://www.ivinfotech.com/campaign/brij-sandalwood-5mbzd3"
WA = "https://wa.me/15559597730?text=Yes%2C%20send%20the%20demo"

BODY = """[theme: launch]

Hello Brij Group team,

We made a short 40-second video and a page for BRIJ Sandalwood. It shows how enquiries get an instant reply, even at night.

[image] https://www.ivinfotech.com/assets/campaign/brij-sandalwood-5mbzd3/email_banner.jpg | %s | BRIJ Sandalwood - watch the video

[button] Watch the video | %s

[button] Chat with us on WhatsApp | %s

Regards,
IV Infotech""" % (PAGE, PAGE, WA)


class TestParse(unittest.TestCase):
    def test_markup_is_detected_only_when_a_markup_line_exists(self):
        self.assertTrue(ET.has_markup(BODY))
        self.assertFalse(ET.has_markup("Hello,\n\nplain text with [brackets] inside a line.\n"))
        self.assertFalse(ET.has_markup(""))
        self.assertFalse(ET.has_markup(None))

    def test_blocks_come_out_in_order(self):
        theme, blocks = ET.parse(BODY)
        self.assertEqual(theme, "launch")
        self.assertEqual([b[0] for b in blocks], ["p", "p", "image", "button", "button", "p"])
        self.assertEqual(blocks[3], ("button", "Watch the video", PAGE))

    def test_default_theme_is_corporate(self):
        theme, _ = ET.parse("[button] Open | https://example.com/x\n")
        self.assertEqual(theme, "corporate")

    def test_bad_markup_is_refused_not_guessed(self):
        for bad in ("[theme: pink]\n\nhi",
                    "[button] Click | http://insecure.example/x",          # https only
                    "[button] Click | javascript:alert(1)",
                    "[button] Click",                                      # no link
                    "[image] https://a.example/i.jpg | http://b.example/ | alt",
                    "[image] https://a.example/i.jpg | https://b.example/",
                    "[unknown] something",
                    "[button] " + "x" * 80 + " | https://example.com/"):
            with self.assertRaises(ValueError, msg=bad):
                ET.parse(bad)

    def test_a_link_with_quotes_or_spaces_is_refused(self):
        for bad in ('[button] Go | https://example.com/a"onmouseover="x', "[button] Go | https://example.com/a b", "[button] Go | https://example.com/<b>"):
            with self.assertRaises(ValueError, msg=bad):
                ET.parse(bad)


class TestRender(unittest.TestCase):
    def setUp(self):
        self.theme, self.blocks = ET.parse(BODY)
        self.lines = ["IV Infotech, Ahmedabad", 'If you would rather not hear from us, just reply "stop" and we will not write again.']
        self.html = ET.render_html(self.blocks, self.theme, self.lines)
        self.text = ET.render_text(self.blocks)

    def test_text_copy_has_every_word_and_every_link_of_the_approved_text(self):
        for needle in ("Hello Brij Group team,", "instant reply, even at night", PAGE, WA, "Watch the video", "BRIJ Sandalwood - watch the video"):
            self.assertIn(needle, self.text)
        self.assertNotIn("[button]", self.text)
        self.assertNotIn("[image]", self.text)
        self.assertNotIn("[theme", self.text)

    def test_html_has_buttons_with_the_right_links_and_the_footer(self):
        self.assertIn('href="%s"' % PAGE, self.html)
        self.assertIn('href="%s"' % WA.replace("&", "&amp;"), self.html)
        self.assertIn("Watch the video</a>", self.html)
        self.assertIn("just reply &quot;stop&quot;", self.html)
        self.assertIn('alt="BRIJ Sandalwood - watch the video"', self.html)

    def test_html_links_are_only_the_ones_in_the_approved_text(self):
        allowed = set(re.findall(r"https://[^\s|]+", BODY))
        found = {h.replace("&amp;", "&") for h in re.findall(r'(?:href|src)="([^"]+)"', self.html)}
        self.assertTrue(found <= allowed | {"https://www.ivinfotech.com/assets/campaign/brij-sandalwood-5mbzd3/logo.png"}, found - allowed)

    def test_everything_is_escaped(self):
        theme, blocks = ET.parse('[theme: volume]\n\nHi <script>alert(1)</script> & "friends"\n\n[button] A&B <i> | https://example.com/?a=1&b=2')
        out = ET.render_html(blocks, theme, ["<b>footer</b>"])
        self.assertNotIn("<script>", out)
        self.assertNotIn("<i>", out)
        self.assertNotIn("<b>footer", out)
        self.assertIn("&lt;script&gt;", out)
        self.assertIn("https://example.com/?a=1&amp;b=2", out)

    def test_the_whatsapp_button_gets_the_whatsapp_colour(self):
        t = ET.THEMES["launch"]
        self.assertIn("background:%s" % t["wa"], self.html)
        self.assertIn("background:%s" % t["btn"], self.html)

    def test_email_safe_shape(self):
        self.assertNotIn("<script", self.html.lower())
        # the 2026-10-23 redesign has ONE small head <style> block that holds only @media rules (phones + dark mode): no remote CSS, no url(), no @import
        self.assertEqual(self.html.lower().count("<style"), 1)
        css = self.html.split("<style>", 1)[1].split("</style>", 1)[0]
        self.assertNotIn("url(", css)
        self.assertTrue(css.startswith("@media"))
        self.assertNotIn("@import", self.html)
        self.assertIn('width="600"', self.html)
        self.assertIn("IV Infotech", self.html)

    def test_every_theme_renders(self):
        for name in ET.THEMES:
            out = ET.render_html(self.blocks, name, self.lines)
            self.assertIn(ET.THEMES[name]["accent"], out)


class TestSendEmailUsesIt(unittest.TestCase):
    def test_markup_body_gets_html_and_text_with_the_opt_out_line(self):
        text, html_body = send_email_module().build_bodies(BODY, "IV Infotech", "IV Infotech, T-332, Ahmedabad")
        self.assertIn("--\n", text)
        self.assertIn('just reply "stop"', text)
        self.assertIn(PAGE, text)
        self.assertIn("<table", html_body)
        self.assertIn('just reply &quot;stop&quot;', html_body)
        self.assertNotIn("[button]", text + html_body)

    def test_a_plain_body_is_unchanged(self):
        plain = "Hello,\n\nA plain email with a link https://example.com/x\n"
        text, html_body = send_email_module().build_bodies(plain, "IV Infotech", "IV Infotech, T-332, Ahmedabad")
        self.assertIn("Hello,", text)
        self.assertIn('<a href="https://example.com/x">', html_body)
        self.assertNotIn("<table", html_body)


class TestReviewFixes(unittest.TestCase):
    """Findings of the 2026-10-16 independent review."""

    def test_a_utf8_bom_does_not_hide_the_theme_line(self):
        self.assertTrue(ET.has_markup("﻿" + BODY))
        theme, blocks = ET.parse("﻿" + BODY)
        self.assertEqual(theme, "launch")
        self.assertNotIn("[theme", ET.render_text(blocks))

    def test_a_markup_line_glued_to_a_paragraph_is_refused(self):
        for bad in ("Hello team,\n[button] Watch | https://example.com/x",
                    "[button] Watch | https://example.com/x\nRegards",
                    "Intro text\n[theme: launch]"):
            with self.assertRaises(ValueError, msg=bad):
                ET.parse(bad)

    def test_buttons_carry_colour_and_size_on_the_cell_for_outlook(self):
        theme, blocks = ET.parse(BODY)
        out = ET.render_html(blocks, theme, ["IV Infotech"])
        t = ET.THEMES["launch"]
        self.assertIn('bgcolor="%s"' % t["btn"], out)
        self.assertIn("mso-padding-alt:14px 26px", out)

    def test_asset_urls_are_the_banner_and_the_derived_logo_once_each(self):
        _theme, blocks = ET.parse(BODY)
        urls = ET.asset_urls(blocks)
        self.assertEqual(urls, ["https://www.ivinfotech.com/assets/campaign/brij-sandalwood-5mbzd3/email_banner.jpg",
                                "https://www.ivinfotech.com/assets/campaign/brij-sandalwood-5mbzd3/logo.png"])
        self.assertEqual(ET.asset_urls(ET.parse("[button] Go | https://example.com/x")[1]), [])

    def test_the_footer_does_not_repeat_the_brand(self):
        se = send_email_module()
        self.assertEqual(se.signature_line("IV Infotech", "IV Infotech, T-332, Ahmedabad"), "IV Infotech, T-332, Ahmedabad")
        self.assertEqual(se.signature_line("Ronak from IVinfotech", "IVinfotech, T-332, Ahmedabad"), "Ronak from IVinfotech, T-332, Ahmedabad")
        self.assertEqual(se.signature_line("", "T-332, Ahmedabad"), "Ivinfotech, T-332, Ahmedabad")


class TestPreheader(unittest.TestCase):
    def test_the_preview_line_is_the_first_real_sentence_not_the_greeting(self):
        theme, blocks = ET.parse(BODY)
        out = ET.render_html(blocks, theme, ["IV Infotech"])
        pre = out.split('opacity:0;">', 1)[1].split("</div>", 1)[0]
        self.assertTrue(pre.startswith("We made a short 40-second video"), pre)

    def test_a_body_with_only_short_paragraphs_still_gets_a_preview(self):
        theme, blocks = ET.parse("[theme: volume]\n\nHello team,\n\nBye.")
        out = ET.render_html(blocks, theme, ["x"])
        self.assertIn('opacity:0;">Hello team,</div>', out)


class TestAssetCheck(unittest.TestCase):
    """send_email.asset_problems: a live designed email is blocked when its hosted images are not really there."""

    class _Resp:
        def __init__(self, status, ctype):
            self.status = status
            self.headers = {"Content-Type": ctype}

        def __enter__(self):
            return self

        def __exit__(self, *a):
            return False

    def _opener(self, answers):
        class Opener:
            def open(_self, req, timeout=None):
                a = answers[req.full_url]
                if isinstance(a, Exception):
                    raise a
                return a
        return lambda url: Opener()

    def test_all_images_present_means_no_problem(self):
        se = send_email_module()
        ok = {u: self._Resp(200, "image/jpeg") for u in ET.asset_urls(ET.parse(BODY)[1])}
        with unittest_mock_patch(se.C, "opener_for", self._opener(ok)):
            self.assertEqual(se.asset_problems(BODY), [])

    def test_a_missing_or_wrong_image_blocks(self):
        se = send_email_module()
        urls = ET.asset_urls(ET.parse(BODY)[1])
        import urllib.error
        answers = {urls[0]: urllib.error.HTTPError(urls[0], 404, "Not Found", {}, None), urls[1]: self._Resp(200, "text/html")}
        with unittest_mock_patch(se.C, "opener_for", self._opener(answers)):
            problems = se.asset_problems(BODY)
        self.assertEqual(len(problems), 2)
        self.assertIn("deploy the pages package first", problems[0])
        self.assertIn("not served as an image", problems[1])

    def test_a_body_with_no_images_needs_no_network(self):
        se = send_email_module()
        with unittest_mock_patch(se.C, "opener_for", lambda url: (_ for _ in ()).throw(AssertionError("network used"))):
            self.assertEqual(se.asset_problems("[button] Go | https://example.com/x"), [])


def unittest_mock_patch(obj, name, value):
    from unittest import mock
    return mock.patch.object(obj, name, value)


RICH = """[theme: corporate]

[hero] Made for Brij | Every enquiry gets a first reply in about a minute. | We saw your ads with a Send WhatsApp message button.

Hello Brij Group team,

[image] https://www.ivinfotech.com/assets/campaign/brij-sandalwood-5mbzd3/email_banner.jpg | %s | BRIJ - watch the video

[facts] What we noticed
- Three live ads, all started 12 Oct 2026 | Meta Ad Library, checked 21 Oct 2026
- Two have a Send WhatsApp message button | Meta Ad Library

[steps] How it works
- A buyer asks | The buyer taps the button.
- First reply | An automatic reply goes out in about a minute.
- Your team | One list shows who is ready.

[button] Try the demo on WhatsApp | %s

[sign] IV Infotech | Mehsana, Gujarat""" % (PAGE, WA)


class TestRichBlocks(unittest.TestCase):
    def setUp(self):
        self.theme, self.blocks = ET.parse(RICH)
        self.html = ET.render_html(self.blocks, self.theme, ["IV Infotech, Mehsana"])
        self.text = ET.render_text(self.blocks)

    def test_the_new_blocks_parse_in_order(self):
        self.assertEqual([b[0] for b in self.blocks], ["hero", "p", "image", "facts", "steps", "button", "sign"])
        self.assertEqual(self.blocks[0][1:], ("Made for Brij", "Every enquiry gets a first reply in about a minute.", "We saw your ads with a Send WhatsApp message button."))
        self.assertEqual(self.blocks[3][2][1], ("Two have a Send WhatsApp message button", "Meta Ad Library"))
        self.assertEqual(len(self.blocks[4][2]), 3)

    def test_every_visible_word_comes_from_the_approved_text_and_the_footer(self):
        import html as _html
        body = re.sub(r"<style>.*?</style>", " ", self.html, flags=re.S)
        body = re.sub(r"<title>.*?</title>", " ", body, flags=re.S)
        words = re.findall(r"[A-Za-z0-9']+", _html.unescape(re.sub(r"<[^>]+>", " ", body)))
        allowed = set(re.findall(r"[A-Za-z0-9']+", RICH + " IV Infotech, Mehsana"))
        self.assertEqual({w for w in words if w not in allowed and not w.isdigit()}, set())      # the 1 / 2 / 3 on the number badges are the only extra characters

    def test_text_copy_carries_hero_facts_steps_and_sign(self):
        nl = chr(10)
        for needle in ("Made for Brij", "Every enquiry gets a first reply", "- Three live ads, all started 12 Oct 2026 (Meta Ad Library, checked 21 Oct 2026)",
                       "1. A buyer asks: The buyer taps the button.", "3. Your team: One list shows who is ready.", "IV Infotech" + nl + "Mehsana, Gujarat", PAGE, WA):
            self.assertIn(needle, self.text)
        self.assertNotIn("[hero]", self.text)
        self.assertNotIn("[facts]", self.text)

    def test_html_has_the_hero_cards_tiles_and_dark_mode_hooks(self):
        t = ET.THEMES["corporate"]
        self.assertIn('bgcolor="%s"' % t["hero"], self.html)
        self.assertIn("Every enquiry gets a first reply in about a minute.</h1>", self.html)
        self.assertIn("prefers-color-scheme:dark", self.html)
        self.assertEqual(len(re.findall(r'class="[^"]*tile', self.html)), 5)               # 2 fact cards + 3 step tiles

    def test_a_preheader_prefers_the_hero_subline_over_a_greeting(self):
        pre = self.html.split('opacity:0;">', 1)[1].split("</div>", 1)[0]
        self.assertTrue(pre.startswith("We saw your ads"), pre)

    def test_bad_new_markup_is_refused(self):
        nl = chr(10)
        bad_ones = ["[hero] | | ", "[hero] a | b | c | d", "[facts] Title" + nl + "no dash here", "[facts] Title" + nl + "- ",
                    "[steps] T" + nl + nl.join("- %d | x" % i for i in range(5)), "[facts] T" + nl + "- " + "x" * 201, "[sign] " + "n" * 61,
                    "[hero] Eyebrow | Headline" + nl + "glued text"]
        for bad in bad_ones:
            with self.assertRaises(ValueError, msg=bad):
                ET.parse("[theme: volume]" + nl + nl + bad)

    def test_a_new_markup_line_glued_to_a_paragraph_is_refused(self):
        nl = chr(10)
        with self.assertRaises(ValueError):
            ET.parse("Hello" + nl + "[facts] T" + nl + "- a | b")

    def test_new_text_is_escaped_too(self):
        nl = chr(10)
        theme, blocks = ET.parse("[hero] <b>x</b> | <script>1</script> | a & b" + nl + nl + "[facts] T <i>" + nl + "- f <u> | s & t" + nl + nl + "[sign] N <x> | R")
        out = ET.render_html(blocks, theme, ["f"])
        for raw in ("<script>", "<b>x", "<i>", "<u>", "<x>"):
            self.assertNotIn(raw, out)
        self.assertIn("&lt;script&gt;", out)
        self.assertIn("a &amp; b", out)


if __name__ == "__main__":
    unittest.main()
