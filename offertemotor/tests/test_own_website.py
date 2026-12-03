"""OfferteMotor on its own website: Netlify form webhook, scheduler, reply-to without email routing."""
import json
import os
import sys
import tempfile
import threading
import unittest
import urllib.error
import urllib.request
from datetime import datetime, timezone
from http.server import ThreadingHTTPServer
from pathlib import Path
from unittest import mock

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from offertemotor import channels, db, engine, server  # noqa: E402
from offertemotor.ai import FakeBrain, system_prompt  # noqa: E402
from offertemotor.channels import ConsoleSender  # noqa: E402
from offertemotor.models import ClientProfile  # noqa: E402

OWN = ClientProfile.model_validate(json.loads((ROOT / "examples" / "offertemotor.json").read_text()))

# Shape of a Netlify form notification (outgoing webhook); only "data" matters to us.
NETLIFY_PAYLOAD = {
    "number": 7, "form_name": "demo", "site_url": "https://offertemotor.com",
    "data": {"form-name": "demo", "naam": "Jan Peeters", "bedrijf": "Peeters Dakwerken",
             "telefoon": "+32 470 11 22 33", "email": "jan@peeters-dak.be", "vak": "Dakwerken",
             "website": "", "ip": "1.2.3.4", "user_agent": "x", "referrer": "https://offertemotor.com/"},
}


class FormMappingTest(unittest.TestCase):
    def test_netlify_payload_becomes_lead(self):
        lead = engine.lead_from_form(NETLIFY_PAYLOAD)
        self.assertEqual(lead["name"], "Jan Peeters")
        self.assertEqual(lead["email"], "jan@peeters-dak.be")
        self.assertEqual(lead["phone"], "+32 470 11 22 33")
        self.assertIn("bedrijf: Peeters Dakwerken", lead["message"])
        self.assertIn("vak: Dakwerken", lead["message"])
        self.assertNotIn("1.2.3.4", lead["message"])          # technical fields are dropped

    def test_own_profile_prompt_talks_about_a_demo(self):
        prompt = system_prompt(OWN)
        self.assertIn("demo van 15 minuten", prompt)
        self.assertNotIn("plaatsbezoek", prompt)


class FormWebhookTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.path = str(Path(tempfile.mkdtemp()) / "w.sqlite3")
        cls.token = engine.add_client(db.connect(cls.path), OWN)
        cls.sender = ConsoleSender()
        cls.httpd = ThreadingHTTPServer(("127.0.0.1", 0), server.make_handler(cls.path, FakeBrain(), cls.sender))
        threading.Thread(target=cls.httpd.serve_forever, daemon=True).start()
        cls.base = f"http://127.0.0.1:{cls.httpd.server_port}"

    @classmethod
    def tearDownClass(cls):
        cls.httpd.shutdown()

    def post(self, path):
        req = urllib.request.Request(self.base + path, data=json.dumps(NETLIFY_PAYLOAD).encode(), method="POST",
                                     headers={"Content-Type": "application/json"})
        opener = urllib.request.build_opener(urllib.request.ProxyHandler({}))
        try:
            with opener.open(req) as r:
                return r.status, json.loads(r.read())
        except urllib.error.HTTPError as e:
            return e.code, json.loads(e.read())

    def test_token_in_url(self):
        self.assertEqual(self.post("/webhook/form/offertemotor?token=wrong")[0], 401)
        code, body = self.post(f"/webhook/form/offertemotor?token={self.token}")
        self.assertEqual(code, 200)
        contact = db.get_contact(db.connect(self.path), body["contact_id"])
        self.assertEqual(contact["email"], "jan@peeters-dak.be")
        self.assertIn("jan@peeters-dak.be", [to for to, _ in self.sender.sent])      # instant reply


class SchedulerTest(unittest.TestCase):
    def setUp(self):
        self.path = str(Path(tempfile.mkdtemp()) / "s.sqlite3")
        self.conn = db.connect(self.path)
        engine.add_client(self.conn, OWN)
        self.sender = ConsoleSender()

    def test_tick_every_15_minutes_and_reports_once_a_month(self):
        qid = engine.register_quote(self.conn, OWN.id, {"name": "T", "email": "t@x.be", "value": 1})
        self.conn.execute("UPDATE contacts SET next_action_at='2020-01-01T00:00:00+00:00' WHERE id=?", (qid,))
        self.conn.commit()
        first_of_month = datetime(2027, 2, 1, 9, 0, tzinfo=timezone.utc)          # Monday 10:00 Brussels
        last = server.scheduler_step(self.path, FakeBrain(), self.sender, first_of_month, -10_000, 0)
        self.assertEqual(db.get_contact(db.connect(self.path), qid)["followup_step"], 1)
        reports = [b for _, b in self.sender.sent if b.startswith("Uw maandrapport")]
        self.assertEqual(len(reports), 1)
        # one minute later: no new tick (15-minute rhythm), no second report
        server.scheduler_step(self.path, FakeBrain(), self.sender, first_of_month, last, 60)
        self.assertEqual(len([b for _, b in self.sender.sent if b.startswith("Uw maandrapport")]), 1)


class ReplyToTest(unittest.TestCase):
    def test_reply_to_owner_without_email_routing(self):
        sent = []

        class FakeSMTP:
            def __init__(self, *a, **k): pass
            def __enter__(self): return self
            def __exit__(self, *a): return False
            def starttls(self): pass
            def login(self, u, p): pass
            def send_message(self, msg): sent.append(msg)

        env = {"SMTP_HOST": "h", "SMTP_PORT": "465", "SMTP_USER": "u", "SMTP_PASS": "p",
               "SMTP_FROM": "assistent@offertemotor.com"}
        with mock.patch.dict(os.environ, env, clear=False), \
                mock.patch.object(channels.smtplib, "SMTP_SSL", FakeSMTP):
            os.environ.pop("REPLY_DOMAIN", None)
            channels.LiveSender().send({"id": 1, "kind": "lead", "channel": "email", "email": "jan@x.be",
                                        "phone": None}, OWN, "Dag Jan")
        self.assertEqual(sent[0]["Reply-To"], OWN.owner_email)
        self.assertEqual(sent[0]["From"], "OfferteMotor <assistent@offertemotor.com>")


if __name__ == "__main__":
    unittest.main()
