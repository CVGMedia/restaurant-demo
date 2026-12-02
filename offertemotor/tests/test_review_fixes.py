"""Regression tests for the bugs found in the full project review."""
import json
import subprocess
import sys
import tempfile
import unittest
from datetime import datetime, timedelta, timezone
from email.message import EmailMessage
from pathlib import Path
from zoneinfo import ZoneInfo

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from offertemotor import db, engine, inbound, report  # noqa: E402
from offertemotor.ai import FakeBrain  # noqa: E402
from offertemotor.channels import ConsoleSender  # noqa: E402
from offertemotor.models import ClientProfile, LeadReply  # noqa: E402

PROFILE = ClientProfile.model_validate(json.loads((ROOT / "examples" / "client.json").read_text()))
BXL = ZoneInfo("Europe/Brussels")


class Base(unittest.TestCase):
    def setUp(self):
        self.path = Path(tempfile.mkdtemp()) / "r.sqlite3"
        self.conn = db.connect(self.path)
        engine.add_client(self.conn, PROFILE)
        self.brain, self.sender = FakeBrain(), ConsoleSender()

    def fresh_conn(self):
        """A second connection sees only what was really committed."""
        return db.connect(self.path)


class TimezoneTest(Base):
    def test_due_check_is_not_fooled_by_utc_offsets(self):
        qid = engine.register_quote(self.conn, PROFILE.id, {"name": "T", "email": "t@x.be", "value": 1})
        # 09:00 Brussels = 08:00 UTC. At 08:30 UTC it is due, although "09:00" > "08:30" as text.
        self.conn.execute("UPDATE contacts SET next_action_at=? WHERE id=?",
                          ("2027-01-12T09:00:00+01:00", qid))
        now = datetime(2027, 1, 12, 8, 30, tzinfo=timezone.utc)
        self.assertEqual([r["id"] for r in engine.due_contacts(self.conn, now)], [qid])
        self.assertEqual(engine.due_contacts(self.conn, now - timedelta(hours=1)), [])

    def test_schedule_stores_utc(self):
        qid = engine.register_quote(self.conn, PROFILE.id, {"name": "T", "email": "t@x.be", "value": 1,
                                                            "sent_at": "2027-01-12T10:00:00+01:00"})
        stored = db.get_contact(self.conn, qid)["next_action_at"]
        self.assertTrue(stored.endswith("+00:00"), stored)


class StopTest(Base):
    def test_lead_saying_stop_gets_nothing_more(self):
        cid = engine.handle_new_lead(self.conn, self.brain, self.sender, PROFILE.id,
                                     {"name": "A", "email": "a@x.be", "postcode": "2440", "message": "warmtepomp"})
        before = len(self.sender.sent)
        engine.handle_inbound(self.conn, self.brain, self.sender, cid, "Gelieve mij uit te schrijven")
        c = db.get_contact(self.fresh_conn(), cid)
        self.assertEqual((c["status"], c["next_action_at"]), ("stopped", None))
        self.assertEqual([to for to, _ in self.sender.sent[before:]], [PROFILE.owner_email])

    def test_normal_messages_are_not_stops(self):
        for text in ("Ik wil stoppen met gas", "Wanneer kunnen jullie starten?", "Wij gaan akkoord"):
            self.assertFalse(engine.wants_stop(text), text)


class AlertOnceTest(Base):
    def test_warm_lead_alert_only_once(self):
        cid = engine.handle_new_lead(self.conn, self.brain, self.sender, PROFILE.id,
                                     {"name": "A", "email": "a@x.be", "postcode": "2440", "message": "warmtepomp"})
        engine.handle_inbound(self.conn, self.brain, self.sender, cid, "Liefst in maart.")
        warm = [b for to, b in self.sender.sent if to == PROFILE.owner_email and b.startswith("Warme lead")]
        self.assertEqual(len(warm), 1)


class LostQuoteTest(Base):
    def test_reply_on_lost_quote_goes_to_owner_only(self):
        qid = engine.register_quote(self.conn, PROFILE.id, {"name": "T", "email": "t@x.be", "value": 1})
        engine.mark_outcome(self.conn, qid, "lost")
        before = len(self.sender.sent)
        engine.handle_inbound(self.conn, self.brain, self.sender, qid, "Toch nog een vraag")
        self.assertEqual([to for to, _ in self.sender.sent[before:]], [PROFILE.owner_email])


class AmountTest(unittest.TestCase):
    def test_belgian_notation(self):
        cases = {"14.800": 14800, "14.800,50": 14800.5, "€ 14 800": 14800, "14800.5": 14800.5,
                 "1.234.567": 1234567, 14800: 14800, None: 0, "": 0}
        for raw, expected in cases.items():
            self.assertEqual(engine.parse_amount(raw), expected, raw)


class AiFailureTest(Base):
    class Broken(FakeBrain):
        def lead_reply(self, *a):
            raise ConnectionError("API down")

        def analyze_inbound(self, *a):
            raise TimeoutError("slow")

        def followup(self, *a):
            raise ConnectionError("API down")

    def test_lead_is_kept_and_owner_alerted_when_ai_fails(self):
        cid = engine.handle_new_lead(self.conn, self.Broken(), self.sender, PROFILE.id,
                                     {"name": "A", "email": "a@x.be", "message": "hallo"})
        c = db.get_contact(self.fresh_conn(), cid)
        self.assertEqual(c["status"], "handoff")
        self.assertIn(PROFILE.owner_email, [to for to, _ in self.sender.sent])

    def test_followup_failure_keeps_schedule_for_retry(self):
        qid = engine.register_quote(self.conn, PROFILE.id, {"name": "T", "email": "t@x.be", "value": 1})
        self.conn.execute("UPDATE contacts SET next_action_at='2020-01-01T00:00:00+00:00' WHERE id=?", (qid,))
        now = datetime(2027, 1, 12, 9, tzinfo=timezone.utc)
        self.assertEqual(engine.tick(self.conn, self.Broken(), self.sender, now=now), 0)
        c = db.get_contact(self.conn, qid)
        self.assertEqual((c["status"], c["followup_step"]), ("open", 0))
        self.assertIsNotNone(c["next_action_at"])

    def test_reply_kept_when_ai_fails(self):
        qid = engine.register_quote(self.conn, PROFILE.id, {"name": "T", "email": "t@x.be", "value": 1})
        engine.handle_inbound(self.conn, self.Broken(), self.sender, qid, "Is er korting mogelijk?")
        conn2 = self.fresh_conn()
        self.assertEqual(db.get_contact(conn2, qid)["status"], "handoff")
        self.assertIn("korting", db.history(conn2, qid)[1]["body"])


def mail(frm, to, subject, body, html=None, auth=None):
    m = EmailMessage()
    m["From"], m["To"], m["Subject"] = frm, to, subject
    if auth:
        m["Authentication-Results"] = auth
    m.set_content(body)
    if html:
        m.add_alternative(html, subtype="html")
    return m.as_bytes()


class InboundReviewTest(Base):
    def test_quote_logged_alert_is_committed(self):
        raw = mail(PROFILE.owner_email, "tom@example.com", "Offerte OFF-1", "Offerte van EUR 9.000,00")
        inbound.handle_raw_email(self.conn, self.brain, self.sender, raw, f"offerte+{PROFILE.id}@in.example.com")
        subjects = [r[0] for r in self.fresh_conn().execute("SELECT subject FROM alerts")]
        self.assertTrue(any(s.startswith("Offerte gelogd") for s in subjects), subjects)

    def test_forged_sender_is_rejected(self):
        raw = mail(PROFILE.owner_email, "victim@example.com", "Offerte", "EUR 1",
                   auth="mx.example; spf=fail smtp.mailfrom=evil.example; dkim=none; dmarc=fail")
        r = inbound.handle_raw_email(self.conn, self.brain, self.sender, raw, f"offerte+{PROFILE.id}@in.example.com")
        self.assertEqual(r["status"], "rejected")

    def test_verified_sender_is_accepted(self):
        raw = mail(PROFILE.owner_email, "tom@example.com", "Offerte OFF-2", "Offerte EUR 100",
                   auth="mx.example; spf=pass; dkim=pass; dmarc=pass")
        r = inbound.handle_raw_email(self.conn, self.brain, self.sender, raw, f"offerte+{PROFILE.id}@in.example.com")
        self.assertEqual(r["status"], "quote_logged")

    def test_html_entities_are_decoded(self):
        qid = engine.register_quote(self.conn, PROFILE.id, {"name": "T", "email": "t@example.com", "value": 1})
        raw = mail("t@example.com", "x", "Re", "plain", html="<p>Prijs&nbsp;&amp;&nbsp;planning?</p>")
        # prefer html part for this check
        msg = inbound.BytesParser(policy=inbound.policy.default).parsebytes(raw)
        self.assertEqual(inbound._body_text(msg).strip(), "plain")
        html_only = EmailMessage()
        html_only["From"] = "t@example.com"
        html_only.set_content("<p>Prijs&nbsp;&amp;&nbsp;planning?</p>", subtype="html")
        self.assertEqual(inbound._body_text(html_only).strip(), "Prijs & planning?")
        self.assertIsNotNone(qid)

    def test_paused_client_does_not_crash(self):
        qid = engine.register_quote(self.conn, PROFILE.id, {"name": "T", "email": "t@example.com", "value": 1})
        self.conn.execute("UPDATE clients SET active=0")
        self.conn.commit()
        raw = mail("t@example.com", "x", "Re", "hallo")
        r = inbound.handle_raw_email(self.conn, self.brain, self.sender, raw, f"reply+{qid}@in.example.com")
        self.assertEqual(r["status"], "ignored")


class ReportPeriodTest(Base):
    def test_win_counts_in_month_it_was_won(self):
        qid = engine.register_quote(self.conn, PROFILE.id, {"name": "T", "email": "t@x.be", "value": "14.800"})
        old = (datetime.now(timezone.utc) - timedelta(days=45)).isoformat(timespec="seconds")
        self.conn.execute("UPDATE contacts SET created_at=?, followup_step=2 WHERE id=?", (old, qid))
        engine.mark_outcome(self.conn, qid, "won")
        r = report.build(self.conn, PROFILE.id, 30)
        self.assertEqual(r["revenue_won_after_followup_eur"], 14800)
        self.assertIn("€ 14.800", report.render_text(r))

    def test_old_database_gets_new_column(self):
        import sqlite3
        path = Path(tempfile.mkdtemp()) / "old.sqlite3"
        raw = sqlite3.connect(path)
        raw.executescript(db.SCHEMA)          # the original schema, without closed_at
        raw.commit()
        raw.close()
        cols = {r["name"] for r in db.connect(path).execute("PRAGMA table_info(contacts)")}
        self.assertIn("closed_at", cols)


class ReportCommitTest(Base):
    def test_send_all_saves_alerts(self):
        report.send_all(self.conn, self.sender)
        self.assertEqual(self.fresh_conn().execute("SELECT COUNT(*) FROM alerts").fetchone()[0], 1)


class LiveSafetyTest(unittest.TestCase):
    def test_live_mode_refuses_without_key(self):
        import os
        empty = tempfile.mkdtemp()      # no .env here, so a key on the developer's PC is not picked up
        env = {k: v for k, v in os.environ.items() if not k.startswith("ANTHROPIC_")}
        env.update(PYTHONPATH=str(ROOT), OFFERTEMOTOR_DB=str(Path(empty) / "x.sqlite3"))
        r = subprocess.run([sys.executable, "-m", "offertemotor", "serve", "--live", "--port", "0"],
                           cwd=empty, env=env, capture_output=True, text=True, timeout=30)
        self.assertNotEqual(r.returncode, 0)
        self.assertIn("API key", r.stderr)


class FakeLeadReplyClamp(unittest.TestCase):
    def test_model_fields(self):
        LeadReply(message="x", job_type="x", postcode="", timeline="", budget_signal="", lead_score=3,
                  next_action="ask_question", reason="")


if __name__ == "__main__":
    unittest.main()
