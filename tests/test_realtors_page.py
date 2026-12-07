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
            "Your listing is ready. Your posts should be too.",
            "The listing is live. Now you still have six posts to make.",
            "The Listing Launch Kit gives you one process for the entire listing instead.",
        ]
        for line in required_copy:
            self.assertIn(line, self.text)

    def test_review_ctas_match_the_interest_form(self):
        links = self.parser.links
        self.assertIn(("Start with the $99 kit", "#diy"), links)
        self.assertIn(("Ask about the $499 setup", "#done-for-you"), links)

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
