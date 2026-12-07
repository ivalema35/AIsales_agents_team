# -*- coding: utf-8 -*-
"""Tests for the 'Since we messaged them' card on the Leads page (leads_view.prepare_engagement + route /leads).
Run from the repo root:  python -m unittest discover console/tests -v"""
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from test_console import ConsoleCase  # noqa: E402
import leads_view as lv  # noqa: E402

SLUG = "brij-sandalwood-5mbzd3"


def lead(name="Brij Group", slug=SLUG, **extra):
    data = {"name": name, "city": "Gandhinagar", "product": "AI automation", "campaign": "C", "campaign_key": "c", "grade": "B", "status": "contacted", "contacted": True,
            "page_url": "https://www.ivinfotech.com/campaign/%s" % slug}
    data.update(extra)
    return data


def engagement(**extra):
    data = {"level": "hot", "headline": "Finished the demo and said yes; opened the page 2 times.", "next": "They asked for a person: reply on WhatsApp now.",
            "updated": "2026-10-16T10:20:00Z",
            "signals": [{"at": "2026-10-16T09:39:35Z", "text": "Template message sent (video + page link + demo buttons)"},
                        {"at": "2026-10-16T09:50:00Z", "text": "They opened the message"},
                        {"at": "2026-10-16T09:52:00Z", "text": "Started the demo"}]}
    data.update(extra)
    return data


class TestHelpers(unittest.TestCase):
    def test_slug_comes_from_the_page_url_or_slug_field(self):
        self.assertEqual(lv.slug_of({"page_url": "https://www.ivinfotech.com/campaign/brij-sandalwood-5mbzd3"}), SLUG)
        self.assertEqual(lv.slug_of({"page_slug": SLUG}), SLUG)
        self.assertEqual(lv.slug_of({"page_url": "https://x.example/other/path"}), "")
        self.assertEqual(lv.slug_of({}), "")
        self.assertEqual(lv.slug_of({"page_url": "../../etc/passwd"}), "")

    def test_ist_label(self):
        self.assertEqual(lv.ist_label("2026-10-16T09:39:35Z"), "16 Oct, 3:09 PM")
        self.assertEqual(lv.ist_label("2026-10-16T18:30:00Z"), "17 Oct, 12:00 AM")
        self.assertEqual(lv.ist_label("not a date"), "")
        self.assertEqual(lv.ist_label(None), "")

    def test_levels_map_to_plain_labels_and_unknown_levels_show_nothing(self):
        for level, label in (("hot", "Hot signal"), ("read", "Read it"), ("delivered", "Delivered"), ("failed", "Not delivered"), ("stopped", "Asked to stop")):
            self.assertEqual(lv.engagement_chip({"data": {"level": level}})["label"], label)
        for bad in ({"data": {"level": "weird"}}, {"data": {}}, {"data": "x"}, None, {}):
            self.assertIsNone(lv.engagement_chip(bad))
        self.assertIsNone(lv.prepare_engagement({"data": {"level": "none"}}))

    def test_hostile_or_huge_values_are_clipped_and_safe(self):
        out = lv.prepare_engagement({"data": engagement(headline="<script>alert(1)</script>" + "x" * 900, signals=[{"at": "bad", "text": "y" * 900}, "not a dict", {"text": ""}] * 40)})
        self.assertLessEqual(len(out["headline"]), 223)                 # text() clips to the limit and adds "..."
        self.assertLessEqual(len(out["signals"]), 30)
        self.assertTrue(all(len(s["text"]) <= 203 for s in out["signals"]))


class TestPage(ConsoleCase):
    def test_the_card_shows_the_story_the_next_step_and_a_list_chip(self):
        self.add("lead", lead(), key="re-gj-brij-group")
        self.add("engagement", engagement(), key=SLUG)
        page = self.html("/leads")
        self.assertIn("Since we messaged them", page)
        self.assertIn("Finished the demo and said yes", page)
        self.assertIn("reply on WhatsApp now", page)
        self.assertIn("16 Oct, 3:09 PM", page)
        self.assertIn("Template message sent", page)
        self.assertIn('class="chip ok">Hot signal', page)                      # the chip in the list row and in the card

    def test_a_lead_without_an_engagement_entry_shows_no_card(self):
        self.add("lead", lead(), key="re-gj-brij-group")
        page = self.html("/leads")
        self.assertNotIn("Since we messaged them", page)
        self.assertNotIn("Hot signal", page)

    def test_another_leads_engagement_is_not_shown(self):
        self.add("lead", lead(), key="re-gj-brij-group")
        self.add("engagement", engagement(headline="SOMEONE ELSES STORY"), key="pride-aura-e6ph9g")
        self.assertNotIn("SOMEONE ELSES STORY", self.html("/leads"))

    def test_text_is_escaped(self):
        self.add("lead", lead(), key="re-gj-brij-group")
        self.add("engagement", engagement(headline="<script>alert(1)</script>", next="<img src=x onerror=alert(1)>"), key=SLUG)
        page = self.html("/leads")
        self.assertNotIn("<script>alert(1)</script>", page)
        self.assertNotIn("<img src=x", page)
        self.assertIn("&lt;script&gt;", page)

    def test_failed_and_stopped_leads_are_marked(self):
        self.add("lead", lead(), key="re-gj-brij-group")
        self.add("engagement", engagement(level="failed", headline="The message could not be delivered.", next="Try the email."), key=SLUG)
        page = self.html("/leads")
        self.assertIn("Not delivered", page)
        self.assertIn('class="chip bad">Not delivered', page)


if __name__ == "__main__":
    unittest.main()
