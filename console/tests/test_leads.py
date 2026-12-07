# -*- coding: utf-8 -*-
"""Tests for the Leads page (console/leads_view.py + route /leads). Run from the repo root:  python -m unittest discover console/tests -v"""
import json
import re
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from test_console import ConsoleCase  # noqa: E402
import leads_view as lv  # noqa: E402


def lead(name, grade="B", **extra):
    data = {"name": name, "city": "Surat", "product": "AI automation", "campaign": "AI automation - Gujarat real estate", "campaign_key": "camp-1",
            "grade": grade, "status": "researched", "contacted": False}
    data.update(extra)
    return data


class TestHelpers(unittest.TestCase):
    def test_contact_links_are_safe(self):
        self.assertEqual(lv.contact_link("email", "Sales <sales@elenza.group>")[0], "mailto:sales@elenza.group")
        self.assertEqual(lv.contact_link("email", "javascript:alert(1)")[0], "")
        self.assertEqual(lv.contact_link("whatsapp", "+91 97144 42928")[0], "https://wa.me/<PHONE>")
        self.assertEqual(lv.contact_link("whatsapp", "97144 42928")[0], "https://wa.me/<PHONE>")        # 10 digits: India
        self.assertEqual(lv.contact_link("phone", "+91 97271 14477 and +91 90161 34880")[0], "tel:<PHONE>")  # first number only
        self.assertEqual(lv.contact_link("phone", "call us")[0], "")
        self.assertEqual(lv.contact_link("form", "https://www.lotusbaroda.com/contact.html")[0], "https://www.lotusbaroda.com/contact.html")
        for evil in ("javascript:alert(1)", "data:text/html,<b>", "vbscript:x", "//evil.com", "https://a.com/x y", 'https://a.com/"onmouseover="x'):
            self.assertEqual(lv.contact_link("url", evil)[0], "", evil)
            self.assertEqual(lv.safe_url(evil), "", evil)
        self.assertEqual(lv.contact_link("something odd", "https://a.com")[0], "")       # unknown kinds never become links

    def test_indian_phone_shapes(self):
        cases = {"0261 2345678": "tel:+912612345678", "(0261) 234 5678": "tel:+912612345678", "079-26421234": "tel:<PHONE>", "0<PHONE>": "tel:<PHONE>",
                 "00<PHONE>": "tel:<PHONE>", "<PHONE>": "tel:<PHONE>", "+1 650-213-7379": "tel:+1<PHONE>"}
        for raw, want in cases.items():
            self.assertEqual(lv.contact_link("phone", raw)[0], want, raw)
        self.assertEqual(lv.contact_link("whatsapp", "0<PHONE>")[0], "https://wa.me/<PHONE>")
        self.assertEqual(lv.contact_link("phone", "1800 123 4567")[0], "tel:1<PHONE>")        # toll-free: no +91
        self.assertEqual(lv.contact_link("whatsapp", "1800 123 4567")[0], "")                      # a toll-free number is not WhatsApp
        for odd in ("12345", "call after 5", "98765", "1234567890123456789"):
            self.assertEqual(lv.contact_link("phone", odd)[0], "", odd)                            # not recognised: plain text, never a wrong link

    def test_contact_labels_and_sources(self):
        v = lv.prepare({"id": 1, "data": {"contacts": [{"kind": "whatsapp", "value": "97144 42928", "source": "Header link", "source_url": "https://a.example/c"},
                                                       {"kind": "linkedin", "value": "https://www.linkedin.com/company/x"}, {"kind": "google_maps", "value": "x"}]}})
        self.assertEqual([c["kind"] for c in v["contacts"]], ["WhatsApp", "LinkedIn", "Google Maps"])
        self.assertEqual(v["contacts"][0]["source"], "https://a.example/c")                      # the label in `source` is skipped, the real URL is used

    def test_contacted_is_three_state(self):
        f = lambda **d: lv.prepare({"id": 1, "data": d})                                         # noqa: E731
        self.assertTrue(f(status="researched")["not_contacted"])
        self.assertFalse(f(status="demo_booked")["not_contacted"])                               # an unknown status: we do not claim anything
        self.assertIsNone(f(status="demo_booked")["contacted"])
        for yes in ("2026-10-12", "yes", "true", "1", True, 1):
            self.assertTrue(f(status="researched", contacted=yes)["contacted"], yes)
            self.assertFalse(f(status="researched", contacted=yes)["not_contacted"], yes)
        for no in ("false", "no", "0", False, 0):
            self.assertFalse(f(status="sent", contacted=no)["contacted"], no)
        self.assertTrue(f(status="replied")["contacted"])

    def test_hunger_fields_are_normalised(self):
        v = lv.prepare({"id": 1, "data": {"hunger_tier": "HUNGRY", "hunger_score": "8", "hunger_reasons": ["+3 ads", "", None, 5], "hunger_gaps": "one gap"}})
        self.assertEqual((v["tier"], v["tier_label"], v["tier_chip"], v["hunger_score"]), ("hungry", "Hungry", "ok", 8))
        self.assertEqual(v["hunger_reasons"], ["+3 ads", "5"])
        self.assertEqual(v["hunger_gaps"], ["one gap"])
        for bad in (None, "x", True, [], {}, float("nan"), float("inf")):
            self.assertIsNone(lv.score_of(bad), repr(bad))
        self.assertEqual(lv.score_of(99), 10)
        self.assertEqual(lv.score_of(-4), 0)
        self.assertEqual(lv.prepare({"id": 1, "data": {"hunger_tier": "spicy"}})["tier"], "")
        self.assertEqual(lv.prepare({"id": 1, "data": {"tier": "warm"}})["tier"], "warm")        # `tier` also accepted

    def test_sort_puts_hungry_first_then_score_then_grade(self):
        rows = [lv.prepare({"id": i, "data": d}) for i, d in enumerate((
            {"name": "unrated A", "grade": "A"}, {"name": "cold", "hunger_tier": "cold", "hunger_score": 4, "grade": "A"},
            {"name": "hungry 7 C", "hunger_tier": "hungry", "hunger_score": 7, "grade": "C"}, {"name": "hungry 8 B", "hunger_tier": "hungry", "hunger_score": 8, "grade": "B"},
            {"name": "warm", "hunger_tier": "warm", "hunger_score": 6, "grade": "A"}))]
        self.assertEqual([r["name"] for r in sorted(rows, key=lv.sort_key)], ["hungry 8 B", "hungry 7 C", "warm", "cold", "unrated A"])

    def test_text_list_does_not_work_on_a_huge_list(self):
        import time
        t = time.time()
        self.assertEqual(len(lv.text_list(list(range(200000)), 50, 5)), 5)
        self.assertLess(time.time() - t, 0.5)

    def test_normalising_bad_data(self):
        self.assertEqual(lv.text(None), "")
        self.assertEqual(lv.text({"a": 1}), "")
        self.assertEqual(lv.text(True), "")
        self.assertEqual(lv.text("  a \n b  "), "a b")
        self.assertTrue(lv.text("x" * 5000, 50).endswith("..."))
        self.assertEqual(lv.text_list("one"), ["one"])
        self.assertEqual(lv.text_list(["a", "", None, {"x": 1}, "b"]), ["a", "b"])
        self.assertEqual(lv.text_list(42), [])
        self.assertEqual(lv.grade_of({"grade": "b"}), "B")
        self.assertEqual(lv.grade_of({"grade": "reject"}), "X")
        self.assertEqual(lv.grade_of({"grade": "Z"}), "")
        self.assertEqual(lv.initials("Elenza Group - Gardens"), "EG")
        self.assertEqual(lv.initials("***"), "?")

    def test_prepare_survives_garbage(self):
        for data in (None, [], "text", {"contacts": "x", "observed_facts": 5, "hypotheses": {"a": 1}}, {"contacts": [None, 3, "s", {"kind": None, "value": None}]}):
            v = lv.prepare({"id": 1, "key": "k", "data": data})
            self.assertEqual(v["contacts"], [])
            self.assertEqual(v["facts"], [])
            self.assertEqual(v["name"], "k")
        v = lv.prepare({"id": 2, "key": "k", "data": {"contacts": [{"kind": "email", "value": "a@b.co", "source_url": "javascript:x"}]}})
        self.assertEqual(v["contacts"][0]["source"], "")
        self.assertEqual(v["contacts"][0]["href"], "mailto:a@b.co")

    def test_contacted_flag_and_next_step(self):
        self.assertFalse(lv.prepare({"id": 1, "data": {"status": "researched"}})["contacted"])
        self.assertTrue(lv.prepare({"id": 1, "data": {"status": "contacted"}})["contacted"])
        self.assertTrue(lv.prepare({"id": 1, "data": {"status": "researched", "contacted": True}})["contacted"])
        self.assertEqual(lv.prepare({"id": 1, "data": {"status": "researched"}})["next_step"], "Waiting for your review")
        self.assertEqual(lv.prepare({"id": 1, "data": {"next_step": "Call on Monday"}})["next_step"], "Call on Monday")


class TestLeadsPage(ConsoleCase):
    def test_needs_login(self):
        r = self.client.get("/leads")
        self.assertEqual(r.status_code, 302)
        self.assertIn("/login", r.headers["Location"])

    def test_empty_state(self):
        page = self.html("/leads")
        self.assertIn("No leads yet", page)
        self.assertNotIn("lead-row", page)

    @unittest.skip("old design, replaced 2026-11-30: see test_redesign.py")
    def test_list_sorted_by_grade_with_counts_and_first_selected(self):
        self.add("lead", lead("Zeta Builders", "C"))
        self.add("lead", lead("Alpha Homes", "B"))
        self.add("lead", lead("Mid Realty", "A"))
        page = self.html("/leads")
        names = re.findall(r'<span class="lead-main"><strong>([^<]+)</strong>', page)
        self.assertEqual(names, ["Mid Realty", "Alpha Homes", "Zeta Builders"])             # A, B, C
        self.assertRegex(page, r"Grade A <span class=\"count num\">1</span>")
        self.assertRegex(page, r"All <span class=\"count num\">3</span>")
        self.assertIn("<h2>Mid Realty</h2>", page)                                           # nothing chosen: the best lead is shown
        self.assertNotIn("show-detail", page)

    @unittest.skip("old design, replaced 2026-11-30: see test_redesign.py")
    def test_selecting_a_lead_shows_its_detail(self):
        self.add("lead", lead("Alpha Homes", "B", best_angle="Use their own ads.", observed_facts=["Ads started 29 Sep"], hypotheses=["Replies may be slow"],
                              case_for="Pays for ads.", case_against="Need is assumed.", decision_maker="A. Shah",
                              contacts=[{"kind": "email", "value": "info@alpha.example", "source_url": "https://alpha.example/contact", "note": "published"},
                                        {"kind": "whatsapp", "value": "+91 98765 43210"}]))
        other = self.add("lead", lead("Beta Homes", "C"))
        page = self.html("/leads?lead=%d" % other["id"])
        self.assertIn("show-detail", page)
        self.assertIn("<h2>Beta Homes</h2>", page)
        first = self.api("get", "/v1/entries?type=lead").get_json()["items"]
        alpha = next(i for i in first if i["data"]["name"] == "Alpha Homes")
        page = self.html("/leads?lead=%d" % alpha["id"])
        for needle in ("Use their own ads.", "Ads started 29 Sep", "Replies may be slow", "Pays for ads.", "Need is assumed.", "A. Shah", "Not contacted yet",
                       'href="mailto:info@alpha.example"', 'href="https://wa.me/<PHONE>"', 'href="https://alpha.example/contact"',
                       "Nothing is sent until you approve it"):
            self.assertIn(needle, page)
        self.assertIn('rel="noopener noreferrer"', page)

    def test_unknown_or_bad_lead_id_falls_back(self):
        self.add("lead", lead("Alpha Homes", "A"))
        for q in ("?lead=999999", "?lead=abc", "?lead=-1", "?lead="):
            page = self.html("/leads" + q)
            self.assertIn("<h2>Alpha Homes</h2>", page, q)
            self.assertNotIn("show-detail", page, q)

    @unittest.skip("old design, replaced 2026-11-30: see test_redesign.py")
    def test_filters(self):
        self.add("lead", lead("A1", "A"))
        self.add("lead", lead("B1", "B", campaign_key="camp-2", campaign="Second campaign", product="Websites"))
        self.add("lead", lead("B2", "B", status="contacted"))
        names = lambda p: re.findall(r'<span class="lead-main"><strong>([^<]+)</strong>', self.html(p))   # noqa: E731
        self.assertEqual(names("/leads?grade=A"), ["A1"])
        self.assertEqual(names("/leads?grade=b"), ["B1", "B2"])
        self.assertEqual(names("/leads?campaign=camp-2"), ["B1"])
        self.assertEqual(names("/leads?product=websites"), ["B1"])
        self.assertEqual(names("/leads?status=contacted"), ["B2"])
        self.assertEqual(names("/leads?grade=A&campaign=camp-2"), [])
        self.assertIn("No leads match these filters", self.html("/leads?grade=A&campaign=camp-2"))
        self.assertEqual(names("/leads?grade=nonsense"), ["A1", "B1", "B2"])                                  # unknown value = no filter
        page = self.html("/leads")
        self.assertIn("Filter by campaign", page)                                                             # two campaigns -> the chips appear
        self.assertIn("Filter by status", page)

    def test_no_filter_chips_when_there_is_nothing_to_choose(self):
        self.add("lead", lead("Only", "A"))
        page = self.html("/leads")
        self.assertNotIn("Filter by campaign", page)
        self.assertNotIn("Filter by status", page)

    def test_hostile_data_is_escaped_and_never_becomes_a_link(self):
        evil = "<script>alert(1)</script>"
        self.add("lead", lead(evil, "A", legal_name=evil, case_for=evil, best_angle=evil, observed_facts=[evil], decision_maker=evil, campaign=evil,
                              contacts=[{"kind": "url", "value": "javascript:alert(1)", "source_url": "javascript:alert(2)"},
                                        {"kind": "email", "value": '"><img src=x onerror=alert(3)>@a.com'},
                                        {"kind": evil, "value": evil, "note": evil}]))
        page = self.html("/leads")
        self.assertNotIn("<script>alert(1)", page)
        self.assertNotIn("<img src=x", page)
        self.assertNotRegex(page, r'<a [^>]*href="(javascript|data|vbscript):')                                 # (the favicon <link> is data: on purpose)
        self.assertIn("&lt;script&gt;", page)
        self.assertEqual(len(re.findall(r"<script", page)), 2)                                                # only theme.js + app.js from base.html

    def test_garbage_shaped_entries_do_not_crash(self):
        self.add("lead", {"name": ["not", "a", "string"], "grade": 7, "contacts": "nope", "observed_facts": {"x": 1}, "status": None, "city": {"a": 1}})
        self.add("lead", {})
        self.add("lead", lead("Fine", "A"))
        self.login()
        r = self.client.get("/leads")
        self.assertEqual(r.status_code, 200)
        self.assertIn("Fine", r.get_data(as_text=True))

    @unittest.skip("old design, replaced 2026-11-30: see test_redesign.py")
    def test_navigation_and_links_from_other_pages(self):
        self.add("campaign", {"name": "C", "product": "AI automation", "status": "active", "leads": 3}, key="camp-1")
        self.add("lead", lead("Alpha Homes", "B"))
        home = self.html("/")
        self.assertIn('href="/leads"', home)
        self.assertIn("View leads", home)
        self.assertIn("/leads?campaign=camp-1", self.html("/campaigns?view=list"))
        self.assertRegex(self.html("/products"), r'href="/leads\?product=AI(\+|%20)automation"')
        self.assertRegex(self.html("/leads"), r'<a href="/leads" aria-current="page">')

    @unittest.skip("old design, replaced 2026-11-30: see test_redesign.py")
    def test_grade_counts_follow_the_other_filters_and_all_leads_are_reachable(self):
        self.add("lead", lead("A1", "A", campaign_key="c1", campaign="One", status="researched"))
        self.add("lead", lead("B1", "B", campaign_key="c1", campaign="One", status="contacted"))
        self.add("lead", lead("B2", "B", campaign_key="c2", campaign="Two", status="contacted"))
        self.add("lead", lead("R1", "reject", campaign_key="c2", campaign="Two"))
        self.add("lead", lead("N1", "", campaign_key="c2", campaign="Two"))
        page = self.html("/leads?campaign=c2")
        self.assertRegex(page, r'Grade B <span class="count num">1</span>')                         # B1 is in campaign one: not counted here
        self.assertRegex(page, r'Grade A <span class="count num">0</span>')
        self.assertRegex(page, r'Rejected / not graded <span class="count num">2</span>')
        self.assertNotIn("Grade X", page)
        self.assertIn('aria-label="Rejected"', page)                                                # a rejected lead says Rejected, not "Grade X"
        self.assertIn('aria-label="Not graded"', page)
        names = lambda p: re.findall(r'<span class="lead-main"><strong>([^<]+)</strong>', self.html(p))   # noqa: E731
        self.assertEqual(sorted(names("/leads?grade=other")), ["N1", "R1"])
        # chip counts are faceted too: with status=contacted, campaign one has exactly 1 lead (B1), campaign two exactly 1 (B2)
        page = self.html("/leads?status=contacted")
        self.assertRegex(page, r'>One <span class="count num">1</span>')
        self.assertRegex(page, r'>Two <span class="count num">1</span>')

    def test_default_selection_follows_the_filters_and_is_not_marked_current(self):
        self.add("lead", lead("A1", "A"))
        self.add("lead", lead("B1", "B", status="contacted"))
        page = self.html("/leads?status=contacted")
        self.assertIn("<h2>B1</h2>", page)                                                          # the first lead that passes the filter, not the first overall
        self.assertNotRegex(page, r'class="lead-row[^"]*"\s+href="[^"]*"\s+aria-current="true"')       # nothing was opened: no row is "current" for screen readers
        self.assertIn("lead-row sel", page)                                                         # but the shown one is drawn as selected on wide screens
        first = self.api("get", "/v1/entries?type=lead").get_json()["items"][0]["id"]
        self.assertRegex(self.html("/leads?status=contacted&lead=%d" % first), r'class="lead-row[^"]*"\s+href="[^"]*"\s+aria-current="true"')

    @unittest.skip("old design, replaced 2026-11-30: see test_redesign.py")
    def test_campaign_key_and_name_are_one_campaign(self):
        self.add("campaign", {"name": "AI automation - Surat", "status": "active", "leads": 2}, key="ai-surat")
        self.add("lead", lead("By key", "A", campaign_key="ai-surat", campaign=""))
        self.add("lead", lead("By name", "B", campaign_key="", campaign="AI automation - Surat"))
        self.add("lead", lead("Elsewhere", "B", campaign_key="other", campaign="Other campaign"))
        names = lambda p: sorted(re.findall(r'<span class="lead-main"><strong>([^<]+)</strong>', self.html(p)))   # noqa: E731
        self.assertEqual(names("/leads?campaign=ai-surat"), ["By key", "By name"])                # the link from the Campaigns page (key) finds both
        self.assertEqual(names("/leads?campaign=AI%20automation%20-%20Surat"), ["By key", "By name"])
        page = self.html("/leads")
        self.assertEqual(len(re.findall(r'class="chip-link"[^>]*>AI automation - Surat ', page)), 1)   # one chip, not two
        self.assertIn("/leads?campaign=ai-surat", self.html("/campaigns?view=list"))

    def test_leads_without_city_or_product_and_unknown_status(self):
        self.add("lead", {"name": "Bare", "status": "demo_booked"})
        page = self.html("/leads")
        self.assertIn("<h2>Bare</h2>", page)
        self.assertNotIn("Not contacted yet", page)                                                 # unknown status: no false claim
        self.assertIn("Demo booked", page)

    def test_long_chip_text_is_allowed_to_wrap(self):
        css = (Path(__file__).resolve().parents[1] / "static" / "app.css").read_text(encoding="utf-8")
        self.assertRegex(css, r"\.head-meta \.chip \{[^}]*white-space: normal")
        self.assertRegex(css, r"\.chip-link \{[^}]*white-space: normal")

    @unittest.skip("old design, replaced 2026-11-30: see test_redesign.py")
    def test_hunger_groups_tabs_filter_and_card(self):
        self.add("lead", lead("Cold Co", "A", hunger_tier="cold", hunger_score=4, hunger_reasons=["+1 one ad"]))
        self.add("lead", lead("Warm Co", "B", hunger_tier="warm", hunger_score=6))
        self.add("lead", lead("Hot Co", "B", hunger_tier="hungry", hunger_score=8, proof_level="Public evidence only.",
                              hunger_reasons=["+3 Pays for ads", "-1 An agency may run it"], hunger_gaps=["Reply speed not measured"]))
        self.add("lead", lead("Unrated Co", "A"))
        page = self.html("/leads")
        names = re.findall(r'<span class="lead-main"><strong>([^<]+)</strong>', page)
        self.assertEqual(names, ["Hot Co", "Warm Co", "Cold Co", "Unrated Co"])                    # hungriest first, whatever the grade
        self.assertIn('aria-label="Filter by hunger"', page)
        self.assertRegex(page, r'Hungry <span class="count num">1</span>')
        self.assertRegex(page, r'Not rated <span class="count num">1</span>')
        self.assertIn("hungriest first", page)
        self.assertIn("<h2>Hot Co</h2>", page)                                                      # the default selection is the hungriest lead
        self.assertIn("Hunger check", page)
        self.assertIn('aria-label="Hunger score 8 out of 10"', page)
        self.assertIn("+3 Pays for ads", page)
        self.assertIn("Still unknown", page)
        self.assertIn("Public evidence only.", page)
        self.assertRegex(page, r'<span class="mark warn" aria-hidden="true"><svg[^>]*>(?:(?!</li>).)*An agency may run it')   # a minus line gets the warning mark
        self.assertIn("Hungry 8/10", page)
        names = lambda p: re.findall(r'<span class="lead-main"><strong>([^<]+)</strong>', self.html(p))   # noqa: E731
        self.assertEqual(names("/leads?tier=hungry"), ["Hot Co"])
        self.assertEqual(names("/leads?tier=none"), ["Unrated Co"])
        self.assertEqual(names("/leads?tier=warm&grade=A"), [])
        self.assertEqual(names("/leads?tier=bogus"), ["Hot Co", "Warm Co", "Cold Co", "Unrated Co"])   # unknown value = no filter
        self.assertNotIn('aria-label="Filter by grade"', page)                                      # tiers are the main filter now: no second row of tabs
        self.assertEqual(names("/leads?tier=cold&grade=A"), ["Cold Co"])                          # but the grade filter still works through the URL

    @unittest.skip("old design, replaced 2026-11-30: see test_redesign.py")
    def test_no_hunger_ui_when_nothing_is_rated(self):
        self.add("lead", lead("Plain", "A"))
        page = self.html("/leads")
        self.assertNotIn("Filter by hunger", page)
        self.assertNotIn("Hunger check", page)
        self.assertIn("best grade first", page)

    def test_hostile_hunger_text_is_escaped(self):
        evil = "<img src=x onerror=alert(1)>"
        self.add("lead", lead("Evil", "A", hunger_tier="hungry", hunger_score=9, hunger_reasons=["+3 " + evil, "-1 " + evil], hunger_gaps=[evil], proof_level=evil))
        page = self.html("/leads")
        self.assertNotIn("<img src=x", page)
        self.assertIn("&lt;img src=x", page)

    def test_list_is_light_and_full_text_only_for_the_opened_lead(self):
        marker_a, marker_b = "UNIQUE-LONG-EVIDENCE-AAAA", "UNIQUE-LONG-EVIDENCE-BBBB"
        a = self.add("lead", lead("Open Me", "A", hunger_tier="hungry", hunger_score=8, observed_facts=[marker_a], case_for=marker_a, contacts=[{"kind": "email", "value": "a@a.co"}]))
        self.add("lead", lead("Other One", "B", hunger_tier="warm", hunger_score=5, observed_facts=[marker_b], case_for=marker_b, best_angle=marker_b))
        page = self.html("/leads?lead=%d" % a["id"])
        self.assertIn(marker_a, page)
        self.assertNotIn(marker_b, page)                                                           # the other lead's long text is not even sent to the browser
        self.assertIn("Other One", page)                                                           # ...but it is still in the list
        # nothing is lost: the database keeps the full text
        stored = [i for i in self.api("get", "/v1/entries?type=lead").get_json()["items"] if i["data"]["name"] == "Other One"][0]
        self.assertEqual(stored["data"]["case_for"], marker_b)

    @unittest.skip("old design, replaced 2026-11-30: see test_redesign.py")
    def test_row_is_simple_and_says_the_stage_in_plain_words(self):
        self.add("lead", lead("Plain Co", "B", hunger_tier="hungry", hunger_score=8, status="researched"))
        self.add("lead", lead("Sent Co", "B", status="contacted", contacted=True))
        page = self.html("/leads")
        self.assertRegex(page, r"<strong>Plain Co</strong><small>Surat - Not contacted yet</small>")
        self.assertRegex(page, r"<strong>Sent Co</strong><small>Surat - Message sent, waiting for a reply</small>")
        row = page.split('class="lead-item"')[1].split("</li>")[0]
        self.assertNotIn("Waiting for your review", row)                                           # no extra jargon lines in a row
        self.assertNotIn('class="grade', row)                                                      # a rated lead shows Hungry 8/10, not a grade ring

    @unittest.skip("old design, replaced 2026-11-30: see test_redesign.py")
    def test_where_it_stands_shows_campaign_stage_next_step_and_history(self):
        self.add("lead", lead("History Co", "B", hunger_tier="hungry", hunger_score=7, next_step="Wave 1: soft first message by email after your OK",
                              history=[{"date": "2026-10-15", "text": "Found during the lead research"}, {"date": "2026-10-16", "text": "Hunger check: Hungry 7/10"},
                                       "an entry without a date", {"date": "2026-10-14", "text": "<b>x</b>"}, {"date": "bad", "text": ""}, 42]))
        page = self.html("/leads")
        self.assertIn("Where it stands", page)
        self.assertRegex(page, r"<dt>Campaign</dt><dd>AI automation - Gujarat real estate")
        self.assertIn("/campaigns?view=list", page)                                                 # the campaign is a link, not just text
        self.assertRegex(page, r"<dt>Stage</dt><dd>Not contacted yet</dd>")
        self.assertIn("Wave 1: soft first message by email after your OK", page)
        self.assertIn("What happened so far", page)
        dates = re.findall(r'<span class="when num"[^>]*>([^<]*)</span>', page)
        self.assertEqual(dates[:3], ["16 Oct", "15 Oct", "14 Oct"])                                 # newest first, short dates
        self.assertEqual((lv.short_date("2026-10-05"), lv.short_date("soon"), lv.short_date(""), lv.short_date("2026-13-01")), ("5 Oct", "soon", "", "2026-13-01"))
        self.assertIn("&lt;b&gt;x&lt;/b&gt;", page)                                                  # escaped
        self.assertNotIn("<b>x</b>", page)

    def test_empty_history_says_what_will_appear(self):
        self.add("lead", lead("No History", "B"))
        self.assertIn("The agent adds every step here", self.html("/leads"))

    def test_why_uses_the_short_points_or_falls_back_to_the_reasons(self):
        self.add("lead", lead("Short Why", "A", hunger_tier="hungry", hunger_score=8, why_hungry=["Runs 180 ads", "Big launch"]))
        self.add("lead", lead("Fallback", "B", hunger_tier="warm", hunger_score=6, hunger_reasons=["+3 Pays for ads now", "-1 Agency may run it", "+2 Fresh launch"]))
        page = self.html("/leads")
        self.assertRegex(page, r'<h3 class="tile-title" id="h-why">Why they may need us</h3>\s*<ul class="facts"><li>(?:(?!</ul>).)*Runs 180 ads')
        page = self.html("/leads?tier=warm")
        why = page.split('id="h-why"')[1].split("</section>")[0]
        self.assertIn("Pays for ads now", why)
        self.assertIn("Fresh launch", why)
        self.assertNotIn("Agency may run it", why)                                                  # only the positive points, signs removed
        self.assertNotIn("+3", why)

    def test_full_research_is_one_closed_box(self):
        self.add("lead", lead("Boxed", "A", hunger_tier="hungry", hunger_score=8, hunger_reasons=["+3 ads"], observed_facts=["A fact"], case_for="Fits", case_against="Risk"))
        page = self.html("/leads")
        box = re.search(r'<details class="tile glass full"(?P<attrs>[^>]*)>', page)
        self.assertIsNotNone(box)
        self.assertNotIn("open", box.group("attrs"))                                                # closed by default
        inner = page.split('<details class="tile glass full"')[1]
        for needle in ("Hunger check", "What the agent saw", "Fit and risks", "A fact", "Fits", "Risk"):
            self.assertIn(needle, inner)
        outside = page.split('<details class="tile glass full"')[0]
        self.assertNotIn("What the agent saw", outside)                                             # the main view stays short

    def test_no_blur_anywhere_in_the_stylesheet(self):
        # 28 Oct 2026: on a PC without a graphics driver (software rendering, the owner's PC) a backdrop blur or a blur filter dropped the Overview to ~6 frames a second
        # and the Leads page to ~17. Nothing in the stylesheet may blur again (a comment that explains the rule is fine, so comments are cut out first).
        css = (Path(__file__).resolve().parents[1] / "static" / "app.css").read_text(encoding="utf-8")
        code = re.sub(r"/\*.*?\*/", "", css, flags=re.S)
        self.assertNotRegex(code, r"backdrop-filter\s*:")
        self.assertNotRegex(code, r"filter\s*:\s*[^;}]*blur\(")

    def test_message_language_is_shown(self):
        self.add("lead", lead("Eng Co", "A", language="en", language_note="Ads and website are in English."))
        self.add("lead", lead("Guj Co", "B", language="GU"))
        self.add("lead", lead("Odd Co", "B", language="klingon", language_note="Not checked yet."))
        page = self.html("/leads")
        self.assertIn("English message", page)
        self.assertIn("Ads and website are in English.", page)
        self.assertNotIn("klingon", page)                                                           # an unknown code is ignored, never printed
        self.assertIn("Not decided: Not checked yet.", self.html("/leads?lead=%d" % self.api("get", "/v1/entries?type=lead").get_json()["items"][0]["id"]))
        self.assertEqual((lv.prepare_light({"id": 1, "data": {"language": "gu"}})["language_label"], lv.prepare_light({"id": 1, "data": {"language": "xx"}})["language"]), ("Gujarati", ""))

    def test_csp_still_forbids_inline_code(self):
        self.add("lead", lead("Alpha Homes", "B"))
        self.login()
        r = self.client.get("/leads")
        csp = r.headers["Content-Security-Policy"]
        self.assertIn("script-src 'self'", csp)
        self.assertNotIn("unsafe-inline", csp)
        page = r.get_data(as_text=True)
        self.assertNotRegex(page, r"<[^>]+\sstyle=")
        self.assertNotRegex(page, r"\son\w+=")


class TestLimitsAndRedirect(ConsoleCase):
    def test_login_redirect_is_an_allowlist(self):
        for nxt in ("/%09/evil.example/phish", "/%09/evil.example", "//evil.example", "/%0a/evil.example", "/%0d%0aX-Evil:1", "https://evil.example", "/%5Cevil.example",
                    "/products/../x", "javascript:alert(1)"):
            page = self.client.get("/login?next=" + nxt).get_data(as_text=True)
            token = re.search(r'name="csrf" value="([^"]+)"', page).group(1)
            r = self.client.post("/login?next=" + nxt, data={"password": "correct horse battery staple", "csrf": token})
            self.assertEqual(r.status_code, 302, nxt)
            self.assertEqual(r.headers["Location"], "/", nxt)
            self.client.post("/logout")
        page = self.client.get("/login?next=/leads").get_data(as_text=True)
        token = re.search(r'name="csrf" value="([^"]+)"', page).group(1)
        r = self.client.post("/login?next=/leads", data={"password": "correct horse battery staple", "csrf": token})
        self.assertEqual(r.headers["Location"], "/leads")                                          # the pages that send you to the login still work

    def test_entries_that_are_too_deep_or_too_wide_are_refused(self):
        deep = cur = {}
        for _ in range(9):
            cur["x"] = {}
            cur = cur["x"]
        for bad in (deep, {"observed_facts": [[]] * 5000}, {"observed_facts": list(range(301))}, {"a": {"b": {"c": {"d": {"e": {"f": {"g": {"h": 1}}}}}}}},
                    {str(i): [1] * 5 for i in range(700)}):
            r = self.api("post", "/v1/entries", {"type": "lead", "data": bad})
            self.assertEqual(r.status_code, 400, str(bad)[:60])
        ok = {"name": "fine", "observed_facts": ["a"] * 10, "contacts": [{"kind": "email", "value": "a@b.co", "note": "x"}] * 12}
        self.assertEqual(self.api("post", "/v1/entries", {"type": "lead", "data": ok}).status_code, 201)

    def test_patch_cannot_grow_an_entry_past_the_limit(self):
        e = self.add("lead", {"name": "grow"})
        status = 200
        for i in range(3):
            status = self.api("patch", "/v1/entries/%d" % e["id"], {"data": {"k%d" % i: "x" * 30000}}).status_code
        self.assertEqual(status, 400)                                                               # the 3rd patch would have made it > 64 KB
        row = self.api("get", "/v1/entries/%d" % e["id"]).get_json()
        self.assertLess(len(json.dumps(row["data"])), 65536)


if __name__ == "__main__":
    unittest.main()
