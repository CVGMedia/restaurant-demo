import sys
import unittest
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "growth"))

import speedtest  # noqa: E402

T = lambda s: datetime.fromisoformat(s).replace(tzinfo=timezone.utc)  # noqa: E731


class SpeedTest(unittest.TestCase):
    def rows(self):
        return [
            {"company": "A", "email": "info@a-dak.be", "website": "https://www.a-dak.be",
             "test_submitted_at": "2027-01-05T19:00:00+00:00", "test_replied_at": ""},
            {"company": "B", "email": "", "website": "b-zon.nl",
             "test_submitted_at": "2027-01-05T19:00:00+00:00", "test_replied_at": ""},
            {"company": "C", "email": "info@c.be", "website": "",
             "test_submitted_at": "", "test_replied_at": ""},
        ]

    def test_match_uses_domain_and_ignores_earlier_mail(self):
        rows = self.rows()
        msgs = [("jan@a-dak.be", T("2027-01-04T10:00:00")),   # before submission: ignore
                ("jan@a-dak.be", T("2027-01-07T08:00:00")),
                ("info@a-dak.be", T("2027-01-06T09:00:00")),  # earliest after submission
                ("x@www.b-zon.nl", T("2027-01-05T19:30:00")),
                ("spam@other.com", T("2027-01-05T20:00:00"))]
        self.assertEqual(speedtest.match_replies(rows, msgs), 2)
        self.assertEqual(speedtest.hours(rows[0]), 14.0)
        self.assertEqual(speedtest.hours(rows[1]), 0.5)
        self.assertEqual(rows[2]["test_replied_at"], "")

    def test_summary(self):
        rows = self.rows()
        rows[0]["test_replied_at"] = "2027-01-08T19:00:00+00:00"   # 72h
        rows[1]["test_replied_at"] = "2027-01-05T19:30:00+00:00"   # 0.5h
        s = speedtest.summary(rows, now=T("2027-01-10T00:00:00"))
        self.assertEqual(s["tested"], 2)
        self.assertEqual(s["replied_within_1h_pct"], 50)
        self.assertEqual(s["no_reply_within_48h_pct"], 50)


if __name__ == "__main__":
    unittest.main()
