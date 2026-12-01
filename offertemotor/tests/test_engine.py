import json
import sys
import tempfile
import unittest
from datetime import datetime, timedelta, timezone
from pathlib import Path
from types import SimpleNamespace

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from offertemotor import db, engine, report  # noqa: E402
from offertemotor.ai import ClaudeBrain, FakeBrain, RefusedError  # noqa: E402
from offertemotor.channels import ConsoleSender  # noqa: E402
from offertemotor.models import ClientProfile, LeadReply  # noqa: E402

PROFILE = ClientProfile.model_validate(json.loads((ROOT / "examples" / "client.json").read_text()))
WEEKDAY_MORNING = datetime(2027, 1, 12, 9, 0, tzinfo=timezone.utc)   # Tue 10:00 Brussels
SUNDAY = datetime(2027, 1, 10, 11, 0, tzinfo=timezone.utc)


class EngineTest(unittest.TestCase):
    def setUp(self):
        self.conn = db.connect(Path(tempfile.mkdtemp()) / "t.sqlite3")
        self.token = engine.add_client(self.conn, PROFILE)
        self.brain, self.sender = FakeBrain(), ConsoleSender()

    def test_send_all_reports(self):
        self.assertEqual(report.send_all(self.conn, self.sender), 1)
        self.assertEqual(self.sender.sent[-1][0], PROFILE.owner_email)

    def test_token_check(self):
        self.assertTrue(engine.check_token(self.conn, PROFILE.id, self.token))
        self.assertFalse(engine.check_token(self.conn, PROFILE.id, "wrong"))
        self.assertFalse(engine.check_token(self.conn, "nope", self.token))

    def test_lead_gets_instant_reply_and_followup_scheduled(self):
        cid = engine.handle_new_lead(self.conn, self.brain, self.sender, PROFILE.id,
                                     {"name": "A", "email": "a@x.be", "postcode": "2440", "message": "warmtepomp"})
        c = db.get_contact(self.conn, cid)
        self.assertIsNotNone(c["first_response_at"])
        self.assertIsNotNone(c["next_action_at"])
        self.assertEqual(self.sender.sent[0][0], "a@x.be")
        self.assertTrue(any(to == PROFILE.owner_email for to, _ in self.sender.sent))  # hot-lead alert

    def _quote(self, days_ago=3):
        sent = (datetime.now(timezone.utc) - timedelta(days=days_ago)).isoformat()
        return engine.register_quote(self.conn, PROFILE.id, {"name": "B", "email": "b@x.be", "reference": "Q1",
                                                             "value": 12000, "sent_at": sent})

    def test_quote_cadence_runs_and_ends(self):
        qid = self._quote()
        now = WEEKDAY_MORNING
        self.conn.execute("UPDATE contacts SET next_action_at=? WHERE id=?", (now.isoformat(), qid))
        for _ in range(len(PROFILE.followup_days)):
            self.assertEqual(engine.tick(self.conn, self.brain, self.sender, now=now), 1)
            now += timedelta(days=31)
            # keep it in sending hours on a weekday
            while not engine.within_sending_hours(now):
                now += timedelta(days=1)
        c = db.get_contact(self.conn, qid)
        self.assertEqual(c["followup_step"], len(PROFILE.followup_days))
        self.assertIsNone(c["next_action_at"])
        self.assertEqual(engine.tick(self.conn, self.brain, self.sender, now=now), 0)

    def test_no_followups_on_sunday(self):
        qid = self._quote()
        self.conn.execute("UPDATE contacts SET next_action_at=? WHERE id=?", ("2020-01-01T00:00:00+00:00", qid))
        self.assertEqual(engine.tick(self.conn, self.brain, self.sender, now=SUNDAY), 0)

    def test_accept_escalates_and_stops_cadence(self):
        qid = self._quote()
        engine.handle_inbound(self.conn, self.brain, self.sender, qid, "Wij gaan akkoord")
        c = db.get_contact(self.conn, qid)
        self.assertEqual(c["status"], "handoff")
        self.assertIsNone(c["next_action_at"])

    def test_unsubscribe_stops_everything_and_tells_only_the_owner(self):
        qid = self._quote()
        before = len(self.sender.sent)
        engine.handle_inbound(self.conn, self.brain, self.sender, qid, "stop alstublieft")
        self.assertEqual(db.get_contact(self.conn, qid)["status"], "stopped")
        new = self.sender.sent[before:]
        self.assertEqual([to for to, _ in new], [PROFILE.owner_email])          # customer gets nothing
        self.assertIn("wil geen berichten meer", new[0][1])

    def test_disqualified_lead_is_not_a_lost_sale(self):
        class Unfit(FakeBrain):
            def lead_reply(self, client, lead, history):
                r = super().lead_reply(client, lead, history)
                r.next_action = "disqualify"
                return r
        cid = engine.handle_new_lead(self.conn, Unfit(), self.sender, PROFILE.id, {"name": "G", "email": "g@x.be"})
        self.assertEqual(db.get_contact(self.conn, cid)["status"], "unfit")

    def test_quote_note_uses_euro_notation(self):
        qid = self._quote()
        self.assertIn("€ 12.000", db.history(self.conn, qid)[0]["body"])

    def test_actual_send_time_respects_sending_hours(self):
        from zoneinfo import ZoneInfo
        bxl = ZoneInfo("Europe/Brussels")
        night = datetime(2027, 1, 12, 23, 30, tzinfo=bxl)              # Tuesday 23:30
        self.assertEqual(engine.actual_send_time(night).astimezone(bxl), datetime(2027, 1, 13, 8, 0, tzinfo=bxl))
        sat_eve = datetime(2027, 1, 16, 21, 0, tzinfo=bxl)            # Saturday 21:00 -> Monday 08:00
        self.assertEqual(engine.actual_send_time(sat_eve).astimezone(bxl), datetime(2027, 1, 18, 8, 0, tzinfo=bxl))
        day = datetime(2027, 1, 12, 10, 15, tzinfo=bxl)
        self.assertEqual(engine.actual_send_time(day), day)

    def test_refusal_hands_off_to_owner(self):
        class Refusing(FakeBrain):
            def lead_reply(self, *a):
                raise RefusedError("refusal")
        cid = engine.handle_new_lead(self.conn, Refusing(), self.sender, PROFILE.id, {"name": "C", "email": "c@x.be"})
        self.assertEqual(db.get_contact(self.conn, cid)["status"], "handoff")

    def test_report_counts_revenue_after_followup(self):
        qid = self._quote()
        self.conn.execute("UPDATE contacts SET next_action_at=? WHERE id=?", (WEEKDAY_MORNING.isoformat(), qid))
        engine.tick(self.conn, self.brain, self.sender, now=WEEKDAY_MORNING)
        engine.mark_outcome(self.conn, qid, "won")
        r = report.build(self.conn, PROFILE.id)
        self.assertEqual(r["revenue_won_after_followup_eur"], 12000)


class ClaudeRequestShapeTest(unittest.TestCase):
    """Checks the exact request we send, without calling the API."""

    def test_request_parameters(self):
        captured = {}

        def parse(**kwargs):
            captured.update(kwargs)
            out = LeadReply(message="Dag!", job_type="warmtepomp", postcode="2440", timeline="voorjaar",
                            budget_signal="onbekend", lead_score=9, next_action="book_visit", reason="ok")
            return SimpleNamespace(stop_reason="end_turn", parsed_output=out)

        fake_client = SimpleNamespace(beta=SimpleNamespace(messages=SimpleNamespace(parse=parse)))
        reply = ClaudeBrain(client=fake_client).lead_reply(PROFILE, {"name": "A"}, [])
        self.assertEqual(captured["model"], "claude-opus-5-5")
        self.assertEqual(captured["fallbacks"], "default")
        self.assertIn("server-side-fallback-2026-07-01", captured["betas"])
        self.assertIs(captured["output_format"], LeadReply)
        self.assertEqual(captured["system"][0]["cache_control"], {"type": "ephemeral"})
        self.assertNotIn("thinking", captured)          # thinking cannot be disabled on this model
        self.assertEqual(reply.lead_score, 5)            # clamped

    def test_extract_quote_sends_pdf_as_document(self):
        from offertemotor.models import QuoteExtract
        captured = {}

        def parse(**kwargs):
            captured.update(kwargs)
            return SimpleNamespace(stop_reason="end_turn", parsed_output=QuoteExtract(
                is_quote=True, customer_name="Tom", customer_phone="", reference="Q1", value_eur=1.0, description="x"))

        fake_client = SimpleNamespace(beta=SimpleNamespace(messages=SimpleNamespace(parse=parse)))
        ClaudeBrain(client=fake_client).extract_quote(PROFILE, "Offerte", "tekst", [b"%PDF-1.4"])
        content = captured["messages"][0]["content"]
        self.assertEqual(content[0]["type"], "document")
        self.assertEqual(content[0]["source"]["media_type"], "application/pdf")
        self.assertEqual(content[-1]["type"], "text")

    def test_refusal_raises(self):
        fake_client = SimpleNamespace(beta=SimpleNamespace(messages=SimpleNamespace(
            parse=lambda **k: SimpleNamespace(stop_reason="refusal", parsed_output=None))))
        with self.assertRaises(RefusedError):
            ClaudeBrain(client=fake_client).lead_reply(PROFILE, {}, [])


if __name__ == "__main__":
    unittest.main()
