import json
import sys
import tempfile
import unittest
from email.message import EmailMessage
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from offertemotor import db, engine, inbound  # noqa: E402
from offertemotor.ai import FakeBrain  # noqa: E402
from offertemotor.channels import ConsoleSender  # noqa: E402
from offertemotor.models import ClientProfile  # noqa: E402

PROFILE = ClientProfile.model_validate(json.loads((ROOT / "examples" / "client.json").read_text()))


def mail(frm, to, subject, body, pdf=None):
    m = EmailMessage()
    m["From"], m["To"], m["Subject"] = frm, to, subject
    m["Date"] = "Tue, 12 Jan 2027 10:00:00 +0100"
    m.set_content(body)
    if pdf:
        m.add_attachment(pdf, maintype="application", subtype="pdf", filename="offerte.pdf")
    return m.as_bytes()


class InboundTest(unittest.TestCase):
    def setUp(self):
        self.conn = db.connect(Path(tempfile.mkdtemp()) / "i.sqlite3")
        engine.add_client(self.conn, PROFILE)
        self.brain, self.sender = FakeBrain(), ConsoleSender()
        self.quote_addr = f"offerte+{PROFILE.id}@in.example.com"

    def run_mail(self, raw, to):
        return inbound.handle_raw_email(self.conn, self.brain, self.sender, raw, to)

    def test_bcc_quote_is_logged_with_customer_from_to_header(self):
        raw = mail(PROFILE.owner_email, "Tom Wouters <tom@example.com>",
                   "Offerte OFF-2027-007 warmtepomp", "Beste Tom, in bijlage de offerte van EUR 14.800,00.",
                   pdf=b"%PDF-1.4 fake")
        r = self.run_mail(raw, self.quote_addr)
        self.assertEqual(r["status"], "quote_logged")
        c = db.get_contact(self.conn, r["contact_id"])
        self.assertEqual(c["email"], "tom@example.com")
        self.assertEqual(c["quote_value"], 14800.0)
        self.assertIsNotNone(c["next_action_at"])

    def test_stranger_cannot_log_quotes(self):
        raw = mail("attacker@evil.example", "victim@example.com", "Offerte", "EUR 1")
        self.assertEqual(self.run_mail(raw, self.quote_addr)["status"], "rejected")
        self.assertEqual(self.conn.execute("SELECT COUNT(*) FROM contacts").fetchone()[0], 0)

    def test_non_quote_mail_is_ignored(self):
        raw = mail(PROFILE.owner_email, "tom@example.com", "Planning volgende week", "Tot dinsdag!")
        self.assertEqual(self.run_mail(raw, self.quote_addr)["status"], "ignored")

    def test_customer_reply_stripped_and_handled(self):
        qid = engine.register_quote(self.conn, PROFILE.id, {"name": "Tom", "email": "tom@example.com", "value": 9000})
        body = "Wij gaan akkoord!\n\nOp di 12 jan. 2027 schreef Voorbeeld:\n> Heeft u nog vragen?"
        r = self.run_mail(mail("Tom <tom@example.com>", f"reply+{qid}@in.example.com", "Re: offerte", body),
                          f"reply+{qid}@in.example.com")
        self.assertEqual(r["status"], "reply_handled")
        msgs = db.history(self.conn, qid)
        self.assertEqual([m["body"] for m in msgs if m["direction"] == "in"], ["Wij gaan akkoord!"])
        self.assertEqual(db.get_contact(self.conn, qid)["status"], "handoff")

    def test_reply_from_other_address_goes_to_owner(self):
        qid = engine.register_quote(self.conn, PROFILE.id, {"name": "Tom", "email": "tom@example.com", "value": 9000})
        r = self.run_mail(mail("someone@else.example", "x", "Re", "hallo"), f"reply+{qid}@in.example.com")
        self.assertEqual(r["status"], "forwarded_to_owner")
        self.assertEqual(db.get_contact(self.conn, qid)["status"], "open")

    def test_owner_marks_outcome_by_mail(self):
        qid = engine.register_quote(self.conn, PROFILE.id, {"name": "Tom", "email": "tom@example.com", "value": 9000})
        r = self.run_mail(mail("someone@else.example", "x", "gewonnen", ""), f"won+{qid}@in.example.com")
        self.assertEqual(r["status"], "rejected")
        r = self.run_mail(mail(PROFILE.owner_email, "x", "gewonnen", ""), f"won+{qid}@in.example.com")
        self.assertEqual(r["status"], "marked_won")
        self.assertEqual(db.get_contact(self.conn, qid)["status"], "won")

    def test_reply_attachments_are_forwarded_to_owner(self):
        captured = []

        class Spy(ConsoleSender):
            def notify_owner(self, profile, subject, body, attachments=None):
                captured.append((subject, attachments))

        qid = engine.register_quote(self.conn, PROFILE.id, {"name": "Tom", "email": "tom@example.com", "value": 9000})
        raw = mail("Tom <tom@example.com>", f"reply+{qid}@in.example.com", "Re: offerte",
                   "Hier is de andere offerte.", pdf=b"%PDF-1.4 concurrent")
        inbound.handle_raw_email(self.conn, self.brain, Spy(), raw, f"reply+{qid}@in.example.com")
        with_files = [(s, a) for s, a in captured if a]
        self.assertEqual(len(with_files), 1)
        self.assertEqual(with_files[0][1][0][0], "offerte.pdf")
        self.assertEqual(with_files[0][1][0][2], b"%PDF-1.4 concurrent")
        stored = self.conn.execute("SELECT body FROM alerts WHERE subject LIKE 'Bijlage%'").fetchone()[0]
        self.assertIn("offerte.pdf", stored)

    def test_strip_quoted_variants(self):
        self.assertEqual(inbound.strip_quoted("Ja graag\nOn Tue, Jan 12, 2027 at 10:00 Bob wrote:\n> x"), "Ja graag")
        self.assertEqual(inbound.strip_quoted("Ok\n-----Original Message-----\nblah"), "Ok")
        self.assertEqual(inbound.strip_quoted("Prima\nVan: info@x.be\nVerzonden: ..."), "Prima")


if __name__ == "__main__":
    unittest.main()
