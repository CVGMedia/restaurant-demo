import sys
import unittest
from pathlib import Path
from types import SimpleNamespace

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from offertemotor.onboarding import FaqItem, ProfileDraft, draft_profile  # noqa: E402


class OnboardingTest(unittest.TestCase):
    def test_draft_maps_to_valid_profile(self):
        captured = {}

        def parse(**kwargs):
            captured.update(kwargs)
            return SimpleNamespace(stop_reason="end_turn", parsed_output=ProfileDraft(
                company="Dak & Co", trade="dakwerken", region="", language="nl-BE", owner_name="",
                services=["platte daken"], price_guidance="", not_served=[],
                faq=[FaqItem(question="Gratis offerte?", answer="Ja.")], open_questions=["Prijsrange?"]))

        fake = SimpleNamespace(beta=SimpleNamespace(messages=SimpleNamespace(parse=parse)))
        profile, questions = draft_profile("dak-co", "info@dak.example", {"https://dak.example": "Wij doen daken."},
                                           client=fake)
        self.assertEqual(profile.id, "dak-co")
        self.assertEqual(profile.region, "TODO")
        self.assertEqual(profile.faq, {"Gratis offerte?": "Ja."})
        self.assertEqual(questions, ["Prijsrange?"])
        self.assertIs(captured["output_format"], ProfileDraft)
        self.assertIn("Wij doen daken.", captured["messages"][0]["content"])


if __name__ == "__main__":
    unittest.main()
