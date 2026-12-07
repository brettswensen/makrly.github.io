from html.parser import HTMLParser
from pathlib import Path
import re
import unittest

PAGE = Path(__file__).resolve().parents[1] / "realtors" / "index.html"


class TextCollector(HTMLParser):
    def __init__(self):
        super().__init__()
        self.text = []
        self.ids = set()
        self.links = []
        self.current_href = None

    def handle_starttag(self, tag, attrs):
        data = dict(attrs)
        if "id" in data:
            self.ids.add(data["id"])
        if tag == "a":
            self.current_href = data.get("href")

    def handle_endtag(self, tag):
        if tag == "a":
            self.current_href = None

    def handle_data(self, data):
        clean = " ".join(data.split())
        if clean:
            self.text.append(clean)
            if self.current_href:
                self.links.append((clean, self.current_href))


class RealtorsPageTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.html = PAGE.read_text(encoding="utf-8")
        cls.parser = TextCollector()
        cls.parser.feed(cls.html)
        cls.text = " ".join(cls.parser.text)

    def test_required_sections_exist(self):
        required = {"top", "problem", "listing-sequence", "how-it-works", "pricing", "faq"}
        self.assertTrue(required.issubset(self.parser.ids), required - self.parser.ids)

    def test_humanized_hero_and_problem_copy(self):
        required_copy = [
            "You have the listing. You shouldn’t have to plan every post too.",
            "Enter the core property details once. The kit prepares each caption and branded graphic, so you spend less time writing, designing, and remembering what comes next.",
            "Less time writing and designing. More time closing deals.",
            "You know this part.",
            "Getting the listing ready is only the beginning.",
            "The quick AI caption isn’t really quick.",
            "Every change creates another post to remember.",
            "The Listing Launch Kit lays out what to create at each stage and helps you prepare the caption and branded graphic when you need it.",
        ]
        for line in required_copy:
            self.assertIn(line, self.text)

    def test_hero_visual_shows_the_simple_six_stage_plan(self):
        for line in [
            "Add details",
            "Get six planned posts",
            "Review and publish",
            "One listing. Six planned posts. Nothing forgotten.",
        ]:
            self.assertIn(line, self.text)
        self.assertIn('class="launch-plan"', self.html)
        self.assertNotIn('class="compare"', self.html)

    def test_hero_headline_uses_a_restrained_desktop_size(self):
        self.assertIn("font-size:clamp(44px,5vw,68px)", self.html)

    def test_makrly_system_positioning_precedes_platform_details(self):
        required_copy = [
            "Makrly designed the system around the full life of a listing.",
            "Your listing-marketing system",
            "This version is configured for Claude because its Projects and Skills make the setup easier to organize and reuse.",
        ]
        for line in required_copy:
            self.assertIn(line, self.text)
        self.assertGreater(self.html.index("Claude"), self.html.index('id="inside"'))

    def test_claude_is_explained_in_the_faq_without_becoming_the_offer(self):
        self.assertIn("What AI platform does the kit use?", self.text)
        self.assertIn("Is this just a collection of AI prompts?", self.text)
        self.assertIn("Does it work with ChatGPT?", self.text)
        self.assertIn("Claude is the workspace where this version runs.", self.text)
        self.assertEqual(self.text.count("ChatGPT"), 1)

    def test_listing_intake_does_not_imply_future_details_are_known(self):
        self.assertIn("Start with the core property information", self.text)
        self.assertIn("update the few details that change", self.text)
        self.assertNotIn("Six posts from one intake", self.text)

    def test_review_ctas_match_the_interest_form(self):
        links = self.parser.links
        self.assertIn(("Start with the $99 kit", "#diy"), links)
        self.assertIn(("Choose the $499 setup", "#done-for-you"), links)
        self.assertIn(("Choose the $499 setup", "#order"), links)
        self.assertNotIn("Get the $499 setup", self.text)

    def test_cta_copy_is_clear_without_a_checkout_link(self):
        self.assertIn("Use it from listing to closing.", self.text)
        self.assertIn("Six posts carry your listing from launch to close.", self.text)
        self.assertIn("Your next listing is coming. Be ready for it.", self.text)

    def test_diy_refund_promise_is_clear(self):
        self.assertIn("14-day money-back guarantee", self.text)
        self.assertIn("What if the DIY kit is not right for me?", self.text)

    def test_all_six_listing_phases_are_named(self):
        for phase in ["Coming Soon", "Just Listed", "Open House", "Under Contract", "Sold", "Thank You and Referral"]:
            self.assertIn(phase, self.text)

    def test_prices_and_product_are_clear(self):
        self.assertIn("The Listing Launch Kit", self.text)
        self.assertRegex(self.text, r"\$99\b")
        self.assertRegex(self.text, r"\$499\b")

    def test_no_placeholder_links_or_copy(self):
        self.assertNotIn('href="#"', self.html)
        self.assertNotRegex(self.text, re.compile(r"\b(?:lorem ipsum|coming soon page|todo)\b", re.I))

    def test_accessibility_basics(self):
        self.assertIn('aria-label="Main navigation"', self.html)
        self.assertIn('aria-label="Open menu"', self.html)
        self.assertIn('aria-controls="navlinks"', self.html)
        self.assertIn("menu.setAttribute('aria-label',open?'Close menu':'Open menu')", self.html)
        self.assertIn('aria-live="polite"', self.html)
        self.assertIn('@media (prefers-reduced-motion: reduce)', self.html)
        self.assertIn('scroll-margin-top:96px', self.html)

    def test_ai_sounding_copy_is_removed(self):
        for phrase in [
            "repeatable workflow",
            "same core system",
            "More than a folder of prompts.",
            "Every update is already part of the plan.",
            "Same listing. Better launch.",
        ]:
            self.assertNotIn(phrase, self.text)

    def test_unsupported_claims_are_not_present(self):
        self.assertNotIn("Setup takes 15 minutes", self.text)
        self.assertNotIn("within one business day", self.text)
        self.assertNotIn("language it gives every other agent", self.text)
        self.assertNotIn("graphic direction", self.text)
        self.assertNotIn("Branded graphic prompts", self.text)


if __name__ == "__main__":
    unittest.main()
