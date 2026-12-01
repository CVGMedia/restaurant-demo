import json
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from offertemotor.engine import finalize  # noqa: E402
from offertemotor.models import ClientProfile  # noqa: E402

P = ClientProfile.model_validate(json.loads((ROOT / "examples" / "client.json").read_text()))
SIG = "\n\nDigitale assistent van Voorbeeld Warmtepompen BV"


class FinalizeTest(unittest.TestCase):
    def check(self, raw, expected_text):
        self.assertEqual(finalize(P, raw), expected_text + SIG)

    def test_signature_glued_to_last_sentence(self):
        self.check("Beste Sofie, kies via https://cal.com/x. Met vriendelijke groeten, digitale assistent van "
                   "Voorbeeld Warmtepompen BV", "Beste Sofie, kies via https://cal.com/x.")

    def test_signature_on_own_line(self):
        self.check("Beste Sofie, het spijt me.\n\nDigitale assistent van Voorbeeld Warmtepompen BV",
                   "Beste Sofie, het spijt me.")

    def test_closing_and_signature_lines(self):
        self.check("Dag Sofie, tot snel.\n\nMet vriendelijke groeten,\nDigitale assistent van Voorbeeld Warmtepompen BV\n",
                   "Dag Sofie, tot snel.")

    def test_no_signature_keeps_text(self):
        self.check("Dag Sofie, wanneer past het?", "Dag Sofie, wanneer past het?")

    def test_company_name_inside_text_is_kept(self):
        self.check("Bedankt voor uw aanvraag bij Voorbeeld Warmtepompen BV. Wanneer past het?",
                   "Bedankt voor uw aanvraag bij Voorbeeld Warmtepompen BV. Wanneer past het?")


if __name__ == "__main__":
    unittest.main()
