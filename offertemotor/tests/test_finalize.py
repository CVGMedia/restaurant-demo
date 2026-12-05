import json
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from offertemotor import emailfmt  # noqa: E402
from offertemotor.engine import finalize  # noqa: E402
from offertemotor.models import ClientProfile  # noqa: E402

P = ClientProfile.model_validate(json.loads((ROOT / "examples" / "client.json").read_text()))
OWN = ClientProfile.model_validate(json.loads((ROOT / "examples" / "offertemotor.json").read_text()))


class CleanBodyTest(unittest.TestCase):
    """The assistant's own sign-offs are removed; content never is."""

    def check(self, raw, expected):
        self.assertEqual(emailfmt.clean_body(P, raw), expected)

    def test_signature_glued_to_last_sentence(self):
        self.check("Beste Sofie, kies via https://cal.com/x. Met vriendelijke groeten, digitale assistent van "
                   "Voorbeeld Warmtepompen BV", "Beste Sofie, kies via https://cal.com/x.")

    def test_signature_on_own_line(self):
        self.check("Beste Sofie, het spijt me.\n\nDigitale assistent van Voorbeeld Warmtepompen BV",
                   "Beste Sofie, het spijt me.")

    def test_closing_and_signature_lines(self):
        self.check("Dag Sofie, tot snel.\n\nMet vriendelijke groeten,\nDe digitale assistent van Voorbeeld Warmtepompen BV\n",
                   "Dag Sofie, tot snel.")

    def test_no_signature_keeps_text(self):
        self.check("Dag Sofie, wanneer past het?", "Dag Sofie, wanneer past het?")

    def test_company_name_inside_text_is_kept(self):
        self.check("Bedankt voor uw aanvraag bij Voorbeeld Warmtepompen BV. Wanneer past het?",
                   "Bedankt voor uw aanvraag bij Voorbeeld Warmtepompen BV. Wanneer past het?")


class LayoutTest(unittest.TestCase):
    BODY = "Beste Jan,\n\nBedankt voor uw aanvraag.\n\nHoeveel offertes verstuurt u per maand?"

    def test_text_version(self):
        text = finalize(OWN, self.BODY + "\n\nMet vriendelijke groeten,\nDigitale assistent van OfferteMotor")
        self.assertTrue(text.startswith("Beste Jan,\n\nBedankt"))
        self.assertEqual(text.count("Met vriendelijke groeten"), 1)            # never twice
        self.assertIn("De digitale assistent van OfferteMotor", text)           # AI Act transparency
        self.assertIn("namens Cis", text)
        self.assertIn("Antwoord dan 'stop'", text)

    def test_html_version(self):
        text, page = emailfmt.render(OWN, self.BODY)
        self.assertIn("<p style=", page)
        self.assertEqual(page.count("<p "), 3)                                 # greeting + 2 paragraphs
        self.assertIn("De digitale assistent van OfferteMotor", page)
        self.assertIn("Antwoord dan &#x27;stop&#x27;", page)
        self.assertNotIn("Plan uw", page)                                       # no booking link, no button

    def test_booking_button_and_escaping(self):
        body = "Beste <Sofie>,\n\nKies hier: https://cal.com/voorbeeld/plaatsbezoek"
        text, page = emailfmt.render(P, body)
        self.assertIn("&lt;Sofie&gt;", page)                                   # customer text is escaped
        self.assertIn('href="https://cal.com/voorbeeld/plaatsbezoek"', page)     # links are clickable
        self.assertIn("Plan uw plaatsbezoek", page)                             # call-to-action button
        self.assertNotIn("Plan zelf een moment", text)                          # link already in the body

    def test_bad_brand_colour_falls_back(self):
        bad = P.model_copy(update={"brand_color": "red;background:url(x)"})
        self.assertIn("#111111", emailfmt.html_version(bad, "Beste Jan,\n\nTest."))


if __name__ == "__main__":
    unittest.main()
