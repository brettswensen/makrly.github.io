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

    def test_human_centered_hero_and_problem_copy(self):
        required_copy = [
            "Built by real estate agents, for real estate agents.",
            "Want AI to help with your listings, but don’t know where to start?",
            "Maybe you’ve been meaning to try it. Maybe you have, but the caption still didn’t sound like your listing. The Listing Launch Kit walks you through six posts for one listing, with AI helping on captions and branded graphics.",
            "Step-by-step instructions included.",
            "Does this sound familiar?",
            "The caption is only one part of the job.",
            "First you try to get it to sound like you. Then there’s the graphic, the next post, and the details that change as the listing moves along. It can turn into one more thing on an already full plate.",
        ]
        for line in required_copy:
            self.assertIn(line, self.text)
        problem_copy = self.html.split('<section class="problem"', 1)[1].split("</section>", 1)[0]
        self.assertNotIn("six-post plan", problem_copy)
        self.assertNotIn("random prompt", problem_copy)

    def test_unverified_speed_claim_is_not_present(self):
        self.assertIn("Built by real estate agents, for real estate agents.", self.text)
        self.assertNotRegex(self.text, r"\b3\s*[-–]\s*5\s+minutes?\b")
        self.assertNotRegex(self.text, r"\bin minutes\b")
        self.assertNotIn("After initial setup, with your current listing details ready.", self.text)

    def test_beginner_reassurance_and_get_ahead_close_are_present(self):
        self.assertIn("Little to no AI experience needed.", self.text)
        self.assertIn(
            "We walk you through the setup step by step. Add the property details, follow the six-post plan, and use AI to prepare each caption and graphic.",
            self.text,
        )
        self.assertIn("Get ahead with AI. Start with your next listing.", self.text)
        self.assertIn(
            "You do not need to master every AI tool. You need one practical system built around work you already understand.",
            self.text,
        )

    def test_hero_visual_shows_the_simple_six_stage_plan(self):
        for line in [
            "Add details",
            "Follow the six-post plan",
            "AI helps with each caption and graphic",
            "Review and publish",
            "One listing. Six stages mapped out.",
        ]:
            self.assertIn(line, self.text)
        self.assertIn('class="launch-plan"', self.html)
        self.assertIn('aria-label="Add the core property details, follow the six-post plan as the listing moves forward, then review and publish"', self.html)
        self.assertNotIn('class="compare"', self.html)

    def test_hero_headline_uses_a_restrained_desktop_size(self):
        self.assertIn("font-size:clamp(44px,5vw,68px)", self.html)

    def test_short_desktop_hero_has_a_compact_layout(self):
        self.assertIn("@media(max-height:720px) and (min-width:981px)", self.html)
        self.assertIn(".hero{min-height:0;padding:105px 0 32px}", self.html)
        self.assertIn(".hero h1{font-size:clamp(42px,4.3vw,58px);margin-bottom:16px}", self.html)
        self.assertIn(".hero .hero-actions{margin:18px 0 10px}", self.html)

    def test_makrly_system_positioning_precedes_platform_details(self):
        required_copy = [
            "Makrly built the intake, brand setup, six-post plan, and review process.",
            "Your Makrly listing system",
            "This version runs in Claude. Makrly designed the system.",
        ]
        for line in required_copy:
            self.assertIn(line, self.text)
        self.assertGreater(self.html.index("Claude"), self.html.index('id="inside"'))

    def test_claude_is_explained_in_the_faq_without_becoming_the_offer(self):
        self.assertIn("What exactly am I buying?", self.text)
        self.assertIn("How does AI fit into it?", self.text)
        self.assertIn("What AI platform does the kit use?", self.text)
        self.assertIn("Claude is the workspace where this version runs.", self.text)
        self.assertNotIn("Does it work with ChatGPT?", self.text)

    def test_listing_intake_does_not_imply_future_details_are_known(self):
        self.assertIn("Start with the property details", self.text)
        self.assertIn("Add dates, status changes, and closing details as the listing moves forward.", self.text)
        for overpromise in [
            "Six posts from one intake",
            "AI prepares six posts",
            "Six posts ready for review",
            "Six posts ready for your review",
        ]:
            self.assertNotIn(overpromise, self.text)

    def test_review_ctas_match_the_interest_form(self):
        links = self.parser.links
        self.assertIn(("Start with the $99 kit", "#diy"), links)
        self.assertIn(("Have Makrly set it up — $499", "#done-for-you"), links)
        self.assertIn(("Have Makrly set it up — $499", "#order"), links)
        self.assertNotIn("Get the $499 setup", self.text)
        option_values = set(re.findall(r"<option(?:\s+value=\"([^\"]+)\")?>([^<]+)</option>", self.html))
        option_labels = {value or label for value, label in option_values}
        cta_plans = set(re.findall(r'class="btn [^"]*choose"[^>]+data-plan="([^"]+)"', self.html))
        self.assertEqual(cta_plans, {"DIY Kit — $99", "Done-for-you setup — $499"})
        self.assertTrue(cta_plans.issubset(option_labels))

    def test_cta_copy_is_clear_without_a_checkout_link(self):
        self.assertIn("Little to no AI experience needed.", self.text)
        self.assertIn("One listing. Six posts mapped out.", self.text)
        self.assertIn("Get ahead with AI. Start with your next listing.", self.text)

    def test_diy_refund_promise_is_clear(self):
        self.assertIn("14-day money-back guarantee", self.text)
        self.assertIn("What if the DIY kit is not right for me?", self.text)

    def test_all_six_listing_phases_are_named(self):
        phases = ["Coming Soon", "Just Listed", "Open House", "Sale Pending", "Sold", "Thank You and Referral"]
        for phase in phases:
            self.assertIn(phase, self.text)
        positions = [self.html.index(f"<h3>{phase}</h3>") for phase in phases]
        self.assertEqual(positions, sorted(positions))
        self.assertNotIn(">Under Contract<", self.html)

    def test_meta_description_covers_the_complete_listing_sequence(self):
        description = re.search(
            r'<meta name="description" content="([^"]+)">', self.html
        )
        if description is None:
            self.fail("Missing meta description")
        meta_content = description.group(1)
        self.assertIn("Coming Soon through client follow-up", meta_content)
        self.assertNotIn("Coming Soon to Sold", meta_content)

    def test_simplified_offer_and_pricing_copy_is_present(self):
        for line in [
            "Everything is already laid out for you.",
            "Choose how much setup you want.",
            "Set it up yourself",
            "Makrly sets it up",
            "Which option works for you?",
            "AI does the first pass. You make the final call.",
        ]:
            self.assertIn(line, self.text)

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
