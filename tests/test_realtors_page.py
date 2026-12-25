from html.parser import HTMLParser
from pathlib import Path
import hashlib
import re
import unittest

ROOT = Path(__file__).resolve().parents[1]
PAGE = ROOT / "realtors" / "index.html"
ASSETS = PAGE.parent / "assets"


class PageParser(HTMLParser):
    def __init__(self):
        super().__init__()
        self.text = []
        self.ids = set()
        self.links = []
        self.images = []
        self._href = None

    def handle_starttag(self, tag, attrs):
        data = dict(attrs)
        if data.get("id"):
            self.ids.add(data["id"])
        if tag == "a":
            self._href = data.get("href")
        if tag == "img":
            self.images.append(data)

    def handle_endtag(self, tag):
        if tag == "a":
            self._href = None

    def handle_data(self, data):
        clean = " ".join(data.split())
        if clean:
            self.text.append(clean)
            if self._href:
                self.links.append((clean, self._href))


class RealtorsPageTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.html = PAGE.read_text(encoding="utf-8")
        cls.parser = PageParser()
        cls.parser.feed(cls.html)
        cls.text = " ".join(cls.parser.text)

    def section(self, section_id):
        return self.html.split(f'id="{section_id}"', 1)[1].split("</section>", 1)[0]

    def test_webinar_countdown_and_signup(self):
        webinar = self.section("webinar")
        self.assertIn("Next live workshop", webinar)
        self.assertIn("Join us live and get the kit for $197 — the webinar-only price.", webinar)
        self.assertIn("January 5, 2027 at 1:00 PM MST", webinar)
        self.assertIn('id="webinar-countdown"', webinar)
        for unit in ('days', 'hours', 'minutes', 'seconds'):
            self.assertRegex(webinar, rf'id="webinar-{unit}">\d+</strong><abbr title="{unit}">')
        self.assertIn('data-target="2027-01-05T13:00:00-07:00"', webinar)
        self.assertIn('role="timer"', webinar)
        self.assertIn('action="https://formspree.io/f/xeenbzke" method="POST"', webinar)
        self.assertIn('type="email" name="email"', webinar)
        self.assertIn('name="source" value="realtors-webinar"', webinar)
        self.assertIn('name="_subject" value="Makrly Realtor Webinar Signup"', webinar)
        self.assertIn('<h3>Save my spot</h3>', webinar)
        self.assertIn('Spots are limited. Enter your email and we’ll send you the webinar link.', webinar)
        self.assertIn("Save my spot", webinar)
        self.assertLess(webinar.index('id="webinar-countdown"'), webinar.index('<form'))
        self.assertRegex(self.html, r'id="webinar"[\s\S]*?</section>\s*<section class="pricing" id="pricing"')

    def test_webinar_banner_links_to_signup(self):
        banner = self.html.split('<div class="webinar-banner">', 1)
        self.assertEqual(len(banner), 2, 'Missing webinar banner')
        content = banner[1].split('</div>', 1)[0]
        self.assertIn('Next live workshop: January 5 at 1 PM MST', content)
        self.assertNotIn('Get the kit', content)
        self.assertNotIn('$197', content)
        self.assertIn(('Reserve my spot', '#webinar'), self.parser.links)
        self.assertLess(self.html.index('<header><div class="webinar-banner">'), self.html.index('<nav'))

    def test_required_sections_and_approved_hero_copy(self):
        required = {"top", "problem", "walkthrough", "listing-sequence", "how-it-works", "inside", "pricing", "faq"}
        self.assertTrue(required.issubset(self.parser.ids), required - self.parser.ids)
        hero = self.section("top")
        parser = PageParser()
        parser.feed(hero)
        self.assertRegex(hero, r'‘Just Listed’ reel</strong>\. Set up your voice and brand once, then use the same system for every listing\.</p>')
        text = " ".join(parser.text)
        lines = [
            "Built by real estate agents, for real estate agents.",
            "The Social Media AI Listing Kit that doesn’t sound like AI.",
            "Turn one listing into six ready-to-share social posts.",
            "Plus, a cinematic ‘Just Listed’ reel",
            "Set up your voice and brand once, then use the same system for every listing.",
            "Get the $297 kit",
            "Kit + AI setup help $497",
            "Watch the sample reel",
            "See how listing photos become a cinematic Just Listed reel. Included in the $297 kit.",
            "$297 one time. No monthly fee.",
        ]
        positions = [text.index(line) for line in lines]
        self.assertEqual(positions, sorted(positions))
        self.assertNotIn("You review every post.", text)
        self.assertIn('<strong class="accent">Plus, a cinematic ‘Just Listed’ reel</strong>', hero)
        reel = "assets/hero-v2/just-listed-preview.mp4"
        self.assertIn(f'id="watch-sample-reel" href="{reel}" aria-haspopup="dialog"', hero)
        self.assertIn('<dialog class="sample-reel-dialog" id="sample-reel"', self.html)
        self.assertIn('Full sample reel · 38 seconds · no audio', self.html)
        self.assertIn(f'<video controls playsinline preload="none" width="1080" height="1920" poster="assets/hero-v2/just-listed-preview.jpg" src="{reel}"', self.html)
        self.assertRegex(self.html, r'<div class="sample-reel-frame"><video[^>]*></video><form method="dialog"><button class="reel-close" aria-label="Close reel" autofocus>')
        self.assertTrue((PAGE.parent / reel).is_file())
        self.assertTrue((PAGE.parent / "assets/hero-v2/just-listed-preview.jpg").is_file())
        self.assertIn(("Get the $297 kit", "#diy"), parser.links)
        self.assertIn(("Kit + AI setup help $497", "#done-for-you"), parser.links)
        self.assertNotIn("Get setup help for $497", self.text)

    def test_realtor_hero_uses_new_tablet_loop_and_poster(self):
        hero = self.section("top")
        video_match = re.search(r'<video class="hero-video"[^>]*>', hero)
        assert video_match is not None, "Hero video is missing"
        video = video_match.group()
        poster = "assets/hero-v2/makrly-hero-poster@2x.jpg"
        for path, mime in [
            ("assets/hero-v2/makrly-hero@2x.webm", "video/webm"),
            ("assets/hero-v2/makrly-hero@2x.mp4", "video/mp4"),
        ]:
            self.assertIn(f'<source src="{path}" type="{mime}">', hero)
            self.assertTrue((PAGE.parent / path).is_file(), path)
        self.assertIn(f'poster="{poster}"', video)
        self.assertIn(f'class="hero-video-still" src="{poster}"', hero)
        self.assertTrue((PAGE.parent / poster).is_file())
        self.assertIn('width="520" height="630"', video)
        self.assertNotIn(" autoplay", video)
        self.assertNotIn('src="assets/makrly-hero.mp4"', hero)
        self.assertIn('aria-label="Animation showing how listing photos and details become captions, branded graphics, and a Just Listed reel."', hero)

    def test_problem_copy_and_walkthrough_placement(self):
        problem = self.section("problem")
        self.assertIn("Your seller trusted you with more than a yard sign.", problem)
        self.assertIn("They’re watching what happens after the listing hits the MLS.", problem)
        self.assertIn("This kit keeps you showing up, so they never wonder if their home got forgotten.", problem)
        self.assertNotIn("Your listings deserve more than one post.", problem)
        self.assertNotIn("One listing has a whole story", problem)
        self.assertNotIn("This kit gives you a reason to show up at every stage.", problem)
        self.assertLess(self.html.index('id="problem"'), self.html.index('id="walkthrough"'))
        self.assertLess(self.html.index('id="walkthrough"'), self.html.index('id="listing-sequence"'))
        walkthrough = self.section("walkthrough")
        for line in [
            "From listing details to a ready-to-post campaign",
            "Step 1",
            "Set up your voice and brand once",
            "Step 2",
            "Add the listing details and photos",
            "Step 3",
            "Get six posts and a Just Listed reel",
            "Six captions, six branded graphics, and a cinematic Just Listed reel, all in your colors and voice.",
            "Step 4",
            "Make them yours and share when ready",
        ]:
            self.assertIn(line, walkthrough)
        self.assertNotIn("4 steps to results", walkthrough)
        self.assertNotRegex(walkthrough, r"STEP 0[1-4]")
        self.assertNotIn("a cinematic reel that carries the listing from Coming Soon through Sold", walkthrough)

    def test_walkthrough_media_is_accessible_responsive_and_present(self):
        walkthrough = self.section("walkthrough")
        static_stems = ["step-01-brand", "step-02-listing", "step-04-share"]
        for stem in static_stems:
            for suffix in ("png", "webp", "@2x.webp"):
                filename = f"{stem}{suffix}" if suffix.startswith("@") else f"{stem}.{suffix}"
                self.assertIn(f"assets/walkthrough/{filename}", walkthrough)
                self.assertTrue((ASSETS / "walkthrough" / filename).is_file())
        for filename in [
            "step-03-campaign.webp",
            "step-03-campaign.mp4",
            "step-03-campaign.webm",
        ]:
            self.assertIn(f"assets/walkthrough/{filename}", walkthrough)
            self.assertTrue((ASSETS / "walkthrough" / filename).is_file())
        self.assertEqual(walkthrough.count('width="1120" height="800"'), 5)
        self.assertNotIn("01-brand-setup.svg", walkthrough)
        self.assertNotIn("02-listing-intake.svg", walkthrough)
        self.assertNotIn("03-campaign-output.svg", walkthrough)
        self.assertNotIn("04-edit-share.svg", walkthrough)
        self.assertIn('class="walk-video" muted loop playsinline preload="none"', walkthrough)
        self.assertNotIn('class="walk-video" autoplay', walkthrough)
        self.assertIn('class="walk-video-still"', walkthrough)
        self.assertIn('aria-label="The six finished social media posts and the Just Listed reel playing on a phone"', walkthrough)
        self.assertIn("prefers-reduced-motion: reduce", self.html)
        self.assertIn("walkVideo.play()", self.html)

    def test_under_contract_media_matches_supplied_delivery(self):
        expected = {
            "walkthrough/step-03-campaign.webp": "e194f27a2439f599a69fc0f24909b21669e6f26a7c20f6b25d93f02a412ee5ed",
            "walkthrough/step-03-campaign.mp4": "ab50d8cfddf058c4f546dc4daf48ec0056824b27c5046dbc3a179df10e324f73",
            "walkthrough/step-03-campaign.webm": "d1692ffb06d1f73de68bef716a81a984daa7a448dc3704883e36741ccc67bfdf",
            "kit-campaign/kit-campaign.webp": "be21687a06180c05386bd6c06de4e2ead1275c426b4b75ba10f3c6877db12da0",
            "kit-campaign/kit-campaign@2x.webp": "06afcdd7eb0c01a99f70b0376dd0f6f09302cdd2d906bd3b1a5d0ba5c6b4a791",
            "kit-campaign/kit-campaign.png": "ea434ee7ab0cecfc0869c8998421ee2faa7b36f0073d7ff76188022b29a045ff",
            "kit-campaign/kit-campaign@2x.png": "d548697c27c519be77d5c01becc6ccaba9bed165e179095f71925f24f370bbbe",
            "hero-v2/makrly-hero-poster@2x.jpg": "cbd897482f77551e4459e9a89143dbe817214f09c7f05e4811d2d399aa099924",
            "hero-v2/makrly-hero@2x.mp4": "c1bfa5daacb6160e702e13fe9e3b7b2a6264722632996035186af5b05b36212c",
            "hero-v2/makrly-hero@2x.webm": "9ee38203279b9f9c6df541b8e736f586a0ef0953dc1a45fade651a0266024b25",
            "phases/phase-04-under-contract.jpg": "d2306431d6a9b078d715e540e11c55b8a8abd8c0a862ce33e1fb8cea374a1d59",
            "phases/phase-04-under-contract.webp": "ad652b2f2d15a35be7e021fbd7219e4132364da66c368fccf1c38ad25f64ef29",
        }
        for name, digest in expected.items():
            path = ASSETS / name
            self.assertTrue(path.is_file(), name)
            self.assertEqual(hashlib.sha256(path.read_bytes()).hexdigest(), digest, name)

        for name in ("phase-04-sale-pending.jpg", "phase-04-sale-pending.webp"):
            self.assertFalse((ASSETS / "phases" / name).exists(), name)
        self.assertFalse((ASSETS / "walkthrough" / "03-campaign-output.svg").exists())

    def test_walkthrough_copy_matches_supplied_media(self):
        walkthrough = self.section("walkthrough")
        self.assertIn("brokerage details so every post feels like you.", walkthrough)
        self.assertNotIn("brokerage rules so every post feels like you.", walkthrough)
        self.assertIn("Six captions, six branded graphics, and a cinematic Just Listed reel, all in your colors and voice.", walkthrough)

    def test_six_phase_cards_use_anonymized_responsive_assets(self):
        phases = [
            ("phase-01-coming-soon", "Coming Soon"),
            ("phase-02-just-listed", "Just Listed"),
            ("phase-03-open-house", "Open House"),
            ("phase-04-under-contract", "Under Contract"),
            ("phase-05-sold", "Sold"),
            ("phase-06-thank-you-referral", "Thank You and Referral"),
        ]
        sequence = self.section("listing-sequence")
        self.assertIn("<h2>The campaign your seller expects.</h2>", sequence)
        self.assertIn('<p class="section-lede">Six posts from Coming Soon through Sold, all built around your voice and brand. Just Listed also includes a cinematic reel.</p>', sequence)
        self.assertNotIn("One listing. Six posts and one reel.", sequence)
        self.assertNotIn("Every stage includes a caption draft and a branded graphic output.", sequence)
        self.assertNotIn("Clear deliverables, ready for your review", sequence)
        self.assertNotIn("The product outputs are six static 9:16 posts", sequence)
        for stem, title in phases:
            self.assertIn(f'assets/phases/{stem}.webp', sequence)
            self.assertIn(f'assets/phases/{stem}.jpg', sequence)
            self.assertIn(f"<h3>{title}</h3>", sequence)
            for suffix in ("jpg", "webp"):
                self.assertTrue((ASSETS / "phases" / f"{stem}.{suffix}").is_file())
        self.assertEqual(sequence.count('width="720" height="900"'), 6)
        self.assertNotIn("Sale Pending", self.html)
        self.assertNotIn("phase-04-sale-pending", self.html)

    def test_product_outputs_are_clear(self):
        for line in [
            "six ready-to-share social posts",
            "Six captions, six branded graphics",
            "cinematic Just Listed reel",
            "six 9:16 posts and one cinematic Just Listed reel",
        ]:
            self.assertIn(line, self.text)
        self.assertIn("Sound like the agent you already are.", self.text)
        self.assertIn("Most AI can describe a house. The problem is, it sounds like everyone else. Makrly starts with your own words, your style, and the way you talk to clients, so the finished posts actually sound like you.", self.text)
        self.assertNotIn("Generic AI can describe a house.", self.text)
        self.assertNotIn("—", self.text.replace("Join us live and get the kit for $197 — the webinar-only price.", "", 1))
        self.assertIn("You set up your voice once, add each listing’s details, and review before anything goes live.", self.text)
        self.assertNotIn("Built around your voice", self.text)
        self.assertNotIn("generic AI slop", self.text)

    def test_everything_you_need_uses_supplied_campaign_graphic(self):
        inside = self.section("inside")
        for asset in [
            "assets/kit-campaign/kit-campaign.webp",
            "assets/kit-campaign/kit-campaign@2x.webp",
            "assets/kit-campaign/kit-campaign.png",
            "assets/kit-campaign/kit-campaign@2x.png",
        ]:
            self.assertIn(asset, inside)
            self.assertTrue((PAGE.parent / asset).is_file())
        self.assertIn('width="800" height="1050"', inside)
        self.assertIn('class="kit-campaign"', inside)
        self.assertIn("You add your listing, Makrly builds the campaign, and you get six branded social media posts and a Just Listed reel", inside)
        self.assertNotIn('class="kit-box"', inside)
        self.assertNotIn('class="files"', inside)

    def test_kit_and_pricing_match_approved_offer(self):
        for line in [
            "Everything you need to launch your next listing.",
            "Set it up once. Use it for every listing. No subscription.",
            "Everything in the kit",
            "DIY Kit",
            "Done-with-you Setup",
            "$297",
            "$497",
            "One-time purchase. Set up once, use it for every listing.",
            "One-time screen share. We walk you through the setup using your own brand and one real listing.",
            "14-day money-back guarantee.",
        ]:
            self.assertIn(line, self.text)
        self.assertNotRegex(self.text, r"\$99\b|\$499\b")
        self.assertNotIn("$97", self.text)
        self.assertNotIn("monthly fee", self.text.lower().replace("no monthly fee", ""))

    def test_faq_uses_approved_answers(self):
        for line in [
            "A complete social-media system for marketing a listing from the first announcement through the final thank-you. You get six 9:16 posts and one cinematic Just Listed reel, all built around your voice and brand.",
            "AI uses your Voice Guideline and property facts to help draft captions and graphic outputs. The kit provides the system; you review and decide what to share.",
            "What does Makrly do in the $497 setup?",
            "The $297 DIY kit includes a 14-day money-back guarantee.",
        ]:
            self.assertIn(line, self.text)

    def test_stale_and_removed_treatments_are_absent(self):
        for stale in [
            "graphic directions",
            "graphic instructions",
            "AI-assisted caption guidance",
            "Put your name on content that feels like you.",
            "Which option works for you?",
            "Nothing posts automatically",
            "Less time on posts. More time on properties.",
        ]:
            self.assertNotIn(stale, self.text)
        self.assertNotIn('class="output"', self.html)
        self.assertNotIn('class="launch-plan"', self.html)
        self.assertEqual(self.html.count("The Listing Launch Kit"), 1)

    def test_final_cta_wraps_the_page_with_approved_copy(self):
        final = re.search(r'<section class="final">(.*?)</section>', self.html, re.S)
        if final is None:
            self.fail("Missing final CTA section")
        markup = final.group(1)
        self.assertIn("<h2>Stop starting over with every listing.</h2>", markup)
        self.assertIn("Set up your voice and brand once. Then use the same system for six branded posts and a cinematic Just Listed reel on every listing. No subscription.", markup)
        self.assertIn('>Get the $297 kit</a>', markup)
        self.assertIn('>Kit + setup help</a>', markup)
        self.assertNotIn("Your next listing deserves more than one post.", markup)

    def test_accessibility_and_no_placeholder_links(self):
        self.assertIn('aria-label="Main navigation"', self.html)
        self.assertIn('aria-label="Open menu"', self.html)
        self.assertIn('@media (prefers-reduced-motion: reduce)', self.html)
        self.assertNotIn('href="#"', self.html)
        for image in self.parser.images:
            self.assertIn("alt", image)

    def test_meta_description_matches_product(self):
        match = re.search(r'<meta name="description" content="([^"]+)">', self.html)
        if match is None:
            self.fail("Missing meta description")
        description = match.group(1)
        self.assertIn("six social posts", description)
        self.assertIn("Just Listed reel", description)
        self.assertNotIn("MLS", description)


if __name__ == "__main__":
    unittest.main()
