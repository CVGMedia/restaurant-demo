import json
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

from offertemotor import db, engine  # noqa: E402
from offertemotor.ai import FakeBrain  # noqa: E402
from offertemotor.channels import ConsoleSender  # noqa: E402
from offertemotor.models import ClientProfile  # noqa: E402
from offertemotor.server import make_handler  # noqa: E402


class ServerTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.path = str(Path(tempfile.mkdtemp()) / "s.sqlite3")
        profile = ClientProfile.model_validate(json.loads((ROOT / "examples" / "client.json").read_text()))
        cls.cid = profile.id
        cls.token = engine.add_client(db.connect(cls.path), profile)
        cls.httpd = ThreadingHTTPServer(("127.0.0.1", 0), make_handler(cls.path, FakeBrain(), ConsoleSender()))
        threading.Thread(target=cls.httpd.serve_forever, daemon=True).start()
        cls.base = f"http://127.0.0.1:{cls.httpd.server_port}"

    @classmethod
    def tearDownClass(cls):
        cls.httpd.shutdown()

    def post(self, path, payload, token):
        req = urllib.request.Request(self.base + path, data=json.dumps(payload).encode(), method="POST",
                                     headers={"Content-Type": "application/json", "X-Api-Token": token})
        opener = urllib.request.build_opener(urllib.request.ProxyHandler({}))
        try:
            with opener.open(req) as r:
                return r.status, json.loads(r.read())
        except urllib.error.HTTPError as e:
            return e.code, json.loads(e.read())

    def test_inbound_email_requires_secret(self):
        import os
        os.environ["INBOUND_SECRET"] = "s3cret"
        req = urllib.request.Request(self.base + "/inbound/email", data=b"From: a@b\r\n\r\nhi", method="POST",
                                     headers={"X-Inbound-Secret": "wrong", "X-Envelope-To": "x@y"})
        opener = urllib.request.build_opener(urllib.request.ProxyHandler({}))
        with self.assertRaises(urllib.error.HTTPError) as ctx:
            opener.open(req)
        self.assertEqual(ctx.exception.code, 401)
        req.headers["X-inbound-secret"] = "s3cret"
        with opener.open(req) as r:
            self.assertEqual(json.loads(r.read())["status"], "ignored")

    def test_rejects_bad_token(self):
        self.assertEqual(self.post(f"/webhook/lead/{self.cid}", {"name": "x"}, "bad")[0], 401)

    def test_lead_quote_reply_outcome(self):
        code, body = self.post(f"/webhook/lead/{self.cid}", {"name": "A", "email": "a@x.be", "postcode": "2440"}, self.token)
        self.assertEqual(code, 200)
        code, body = self.post(f"/webhook/quote/{self.cid}", {"name": "B", "email": "b@x.be", "value": 9000}, self.token)
        self.assertEqual(code, 200)
        qid = body["contact_id"]
        self.assertEqual(self.post(f"/webhook/reply/{self.cid}", {"contact_id": qid, "body": "akkoord"}, self.token)[0], 200)
        self.assertEqual(self.post(f"/webhook/outcome/{self.cid}", {"contact_id": qid, "outcome": "won"}, self.token)[0], 200)
        self.assertEqual(self.post(f"/webhook/outcome/{self.cid}", {"contact_id": qid, "outcome": "maybe"}, self.token)[0], 400)


if __name__ == "__main__":
    unittest.main()
