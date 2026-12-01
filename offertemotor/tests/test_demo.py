import json
import os
import sys
import tempfile
import threading
import unittest
import urllib.error
import urllib.request
from http.server import ThreadingHTTPServer
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from offertemotor import db, demo, engine  # noqa: E402
from offertemotor.ai import FakeBrain  # noqa: E402
from offertemotor.channels import ConsoleSender  # noqa: E402
from offertemotor.models import ClientProfile  # noqa: E402
from offertemotor.server import make_handler  # noqa: E402

OPENER = urllib.request.build_opener(urllib.request.ProxyHandler({}))


class DemoTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        os.environ["DEMO_ENABLED"] = "1"
        cls.path = str(Path(tempfile.mkdtemp()) / "d.sqlite3")
        data = json.loads((ROOT / "examples" / "client.json").read_text())
        conn = db.connect(cls.path)
        engine.add_client(conn, ClientProfile.model_validate({**data, "id": "demo-test"}))
        engine.add_client(conn, ClientProfile.model_validate(data))  # a real (non-demo) client
        cls.sender = ConsoleSender()
        cls.httpd = ThreadingHTTPServer(("127.0.0.1", 0), make_handler(cls.path, FakeBrain(), cls.sender))
        threading.Thread(target=cls.httpd.serve_forever, daemon=True).start()
        cls.base = f"http://127.0.0.1:{cls.httpd.server_port}"

    @classmethod
    def tearDownClass(cls):
        cls.httpd.shutdown()

    def post(self, path, payload):
        req = urllib.request.Request(self.base + path, data=json.dumps(payload).encode(), method="POST",
                                     headers={"Content-Type": "application/json"})
        try:
            with OPENER.open(req) as r:
                return r.status, json.loads(r.read())
        except urllib.error.HTTPError as e:
            return e.code, json.loads(e.read())

    def test_page_and_lead(self):
        with OPENER.open(self.base + "/demo/demo-test") as r:
            self.assertIn("Voorbeeld Warmtepompen BV", r.read().decode())
        code, d = self.post("/demo/demo-test/lead", {"name": "Sofie", "postcode": "2440", "message": "warmtepomp"})
        self.assertEqual(code, 200)
        self.assertIn("plaatsbezoek", d["reply"])
        self.assertEqual(self.sender.sent, [])          # nothing really sent
        conn = db.connect(self.path)
        row = conn.execute("SELECT status, next_action_at FROM contacts ORDER BY id DESC").fetchone()
        self.assertEqual((row["status"], row["next_action_at"]), ("stopped", None))

    def test_real_clients_not_exposed(self):
        code, _ = self.post("/demo/voorbeeld-warmtepompen/lead", {"name": "x"})
        self.assertEqual(code, 404)

    def test_rate_limiter(self):
        rl = demo.RateLimiter(per_ip_per_hour=2, per_day=3)
        self.assertTrue(rl.allow("a", 0)); self.assertTrue(rl.allow("a", 1)); self.assertFalse(rl.allow("a", 2))
        self.assertTrue(rl.allow("b", 3)); self.assertFalse(rl.allow("c", 4))     # daily cap
        self.assertFalse(rl.allow("a", 3700))       # hourly window cleared, but the daily cap (3) still holds
        self.assertTrue(rl.allow("a", 86500))       # next day


if __name__ == "__main__":
    unittest.main()
