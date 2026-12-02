import json
import os
import sys
import unittest
from pathlib import Path
from unittest import mock

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from offertemotor import channels  # noqa: E402
from offertemotor.models import ClientProfile  # noqa: E402

PROFILE = ClientProfile.model_validate(json.loads((ROOT / "examples" / "client.json").read_text()))
ENV = {"SMTP_HOST": "smtp.example", "SMTP_PORT": "587", "SMTP_USER": "u", "SMTP_PASS": "p",
       "SMTP_FROM": "noreply@example.com", "REPLY_DOMAIN": "in.example.com"}


class LiveSenderTest(unittest.TestCase):
    def test_owner_email_carries_attachment(self):
        sent = []

        class FakeSMTP:
            def __init__(self, host, port, timeout=None): pass
            def __enter__(self): return self
            def __exit__(self, *a): return False
            def starttls(self): pass
            def login(self, u, p): pass
            def send_message(self, msg): sent.append(msg)

        with mock.patch.dict(os.environ, ENV), mock.patch.object(channels.smtplib, "SMTP", FakeSMTP):
            channels.LiveSender().notify_owner(PROFILE, "Bijlage van Tom", "Zie bijlage.",
                                               attachments=[("offerte.pdf", "application/pdf", b"%PDF-1.4 x")])
            channels.LiveSender().send({"id": 7, "kind": "lead", "channel": "email", "email": "tom@example.com", "phone": None},
                                       PROFILE, "Dag Tom")
        owner, customer = sent
        self.assertEqual(owner["To"], PROFILE.owner_email)
        files = list(owner.iter_attachments())
        self.assertEqual(files[0].get_filename(), "offerte.pdf")
        self.assertEqual(files[0].get_content(), b"%PDF-1.4 x")
        self.assertEqual(customer["Reply-To"], "reply+7@in.example.com")
        self.assertTrue(customer["Date"] and customer["Message-ID"])
        self.assertTrue(customer["Subject"].startswith("Uw aanvraag"))
        self.assertIn(PROFILE.company, customer["From"])


if __name__ == "__main__":
    unittest.main()
