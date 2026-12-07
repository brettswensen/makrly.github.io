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

    def test_approved_hero_and_problem_copy(self):
        required_copy = [
            "Stop posting like every other agent.",
            "The post becomes one more job after the listing is live.",
            "The Listing Launch Kit gives you a repeatable way to handle the whole listing, not just today’s post.",
        ]
        for line in required_copy:
            self.assertIn(line, self.text)

    def test_exact_ctas_are_present_and_actionable(self):
        links = self.parser.links
        self.assertIn(("Get the $99 Kit", "#diy"), links)
        self.assertIn(("Get Set Up for $499", "#done-for-you"), links)

    def test_all_six_listing_phases_are_named(self):
        for phase in ["Coming Soon", "Just Listed", "Open House", "Under Contract", "Sold", "Referral Request"]:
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

    def test_unsupported_claims_are_not_present(self):
        self.assertNotIn("Setup takes 15 minutes", self.text)
        self.assertNotIn("within one business day", self.text)
        self.assertNotIn("language it gives every other agent", self.text)
        self.assertNotIn("graphic direction", self.text)
        self.assertNotIn("Branded graphic prompts", self.text)


if __name__ == "__main__":
    unittest.main()
