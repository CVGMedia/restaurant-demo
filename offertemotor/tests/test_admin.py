import base64
import os
import sys
import tempfile
import threading
import unittest
import urllib.error
import urllib.parse
import urllib.request
from http.server import ThreadingHTTPServer
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from offertemotor import admin, db  # noqa: E402
from offertemotor.ai import FakeBrain  # noqa: E402
from offertemotor.channels import ConsoleSender  # noqa: E402
from offertemotor.server import make_handler  # noqa: E402


class NoRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, *a, **k):
        return None


OPENER = urllib.request.build_opener(urllib.request.ProxyHandler({}), NoRedirect)


class AdminTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        os.environ.pop("ADMIN_PASSWORD", None)
        cls.path = str(Path(tempfile.mkdtemp()) / "a.sqlite3")
        db.connect(cls.path)
        cls.sender = ConsoleSender()
        cls.httpd = ThreadingHTTPServer(("127.0.0.1", 0), make_handler(cls.path, FakeBrain(), cls.sender,
                                                                       {"live": False, "claude": False}))
        threading.Thread(target=cls.httpd.serve_forever, daemon=True).start()
        cls.base = f"http://127.0.0.1:{cls.httpd.server_port}"

    @classmethod
    def tearDownClass(cls):
        cls.httpd.shutdown()

    def req(self, path, data=None, headers=None, csrf=True):
        if data is not None and csrf:
            data = {**data, "csrf": admin.CSRF}
        body = urllib.parse.urlencode(data).encode() if data is not None else None
        r = urllib.request.Request(self.base + path, data=body, headers=headers or {}, method="POST" if body else "GET")
        try:
            with OPENER.open(r) as resp:
                return resp.status, resp.read().decode(), resp.headers
        except urllib.error.HTTPError as e:
            return e.code, e.read().decode(), e.headers

    def test_full_flow(self):
        # empty state + add example client from the test lab
        code, page, _ = self.req("/admin/test")
        self.assertEqual(code, 200)
        self.assertIn("Add the example client", page)
        code, _, h = self.req("/admin/test/example-client", {})
        self.assertEqual(code, 303)

        # test lead -> redirected to the conversation, which shows the reply
        code, _, h = self.req("/admin/test/lead", {"client": "voorbeeld-warmtepompen", "name": "Sofie",
                                                    "postcode": "2440", "message": "warmtepomp graag"})
        self.assertEqual(code, 303)
        convo = h["Location"].split("?")[0]
        code, page, _ = self.req(convo)
        self.assertEqual(code, 200)
        self.assertIn("plaatsbezoek", page)
        self.assertIn("Warme lead", page)                 # alert visible in the app

        # quote -> follow-up now -> customer says yes -> needs owner -> mark won
        code, _, h = self.req("/admin/test/quote", {"client": "voorbeeld-warmtepompen", "name": "Tom",
                                                     "description": "WP", "value": "14800", "days_ago": "3"})
        q = h["Location"].split("?")[0]
        self.assertEqual(self.req(q + "/followup", {})[0], 303)
        self.assertIn("Opvolging 1", self.req(q)[1])
        self.req(q + "/reply", {"body": "Wij gaan akkoord"})
        self.assertIn("Needs owner", self.req(q)[1])
        self.req(q + "/outcome?o=won", {})
        self.assertIn("Won", self.req(q)[1])

        # overview + lists render
        for path in ("/admin", "/admin/conversations", "/admin/conversations?status=won", "/admin/clients",
                     "/admin/clients/new", "/admin/clients/voorbeeld-warmtepompen"):
            self.assertEqual(self.req(path)[0], 200, path)
        self.assertIn("€ 14.800", self.req("/admin")[1])

    def test_add_client_form_and_validation(self):
        data = {"id": "dak-peeters", "company": "Dakwerken Peeters", "trade": "dakwerken", "region": "Limburg",
                "language": "nl-BE", "owner_name": "Piet", "owner_email": "piet@example.com", "booking_url": "",
                "services": "platte daken\nhellende daken", "price_guidance": "", "not_served": "",
                "faq": "Gratis offerte? | Ja\nfout zonder scheiding"}
        code, _, h = self.req("/admin/clients/new", data)
        self.assertEqual(code, 303)
        page = self.req("/admin/clients/dak-peeters")[1]
        self.assertIn("offerte+dak-peeters@", page)
        self.assertIn("Gratis offerte?", page)
        # duplicate id and bad id are rejected with a message, not a crash
        self.assertIn("already exists", self.req("/admin/clients/new", data)[1])
        self.assertIn("letters, digits", self.req("/admin/clients/new", {**data, "id": "met spatie"})[1])
        # broken JSON in profile editor is refused
        code, _, h = self.req("/admin/clients/dak-peeters", {"profile": "{not json"})
        self.assertIn("err=", h["Location"])

    def test_paused_client_can_be_reactivated(self):
        self.req("/admin/test/example-client", {})
        self.req("/admin/clients/voorbeeld-warmtepompen/active", {})          # pause
        code, page, _ = self.req("/admin/clients/voorbeeld-warmtepompen")
        self.assertEqual(code, 200)
        self.assertIn("Activate client", page)
        self.req("/admin/clients/voorbeeld-warmtepompen/active", {})          # reactivate
        self.assertIn("Pause client", self.req("/admin/clients/voorbeeld-warmtepompen")[1])

    def test_import_profile_json(self):
        own = (ROOT / "examples" / "offertemotor.json").read_text()
        code, _, h = self.req("/admin/clients/import", {"profile": own})
        self.assertEqual(code, 303)
        self.assertIn("/admin/clients/offertemotor", h["Location"])
        page = self.req("/admin/clients/offertemotor")[1]
        self.assertIn("webhook/lead/offertemotor", page)
        code, _, h = self.req("/admin/clients/import", {"profile": "{broken"})
        self.assertIn("err=", h["Location"])

    def test_links_use_https_behind_proxy(self):
        os.environ["ADMIN_PASSWORD"] = "pw"
        try:
            self.req("/admin/test/example-client", {}, headers=self.auth())
            page = self.req("/admin/clients/voorbeeld-warmtepompen",
                            headers={**self.auth(), "X-Forwarded-Proto": "https", "X-Forwarded-For": "1.2.3.4",
                                     "Host": "offertemotor-app.onrender.com"})[1]
            self.assertIn("https://offertemotor-app.onrender.com/webhook/form/voorbeeld-warmtepompen?token=", page)
        finally:
            os.environ.pop("ADMIN_PASSWORD")

    def auth(self):
        return {"Authorization": "Basic " + base64.b64encode(b"x:pw").decode()}

    def test_rotate_token(self):
        self.req("/admin/test/example-client", {})
        conn = db.connect(self.path)
        old = conn.execute("SELECT api_token FROM clients WHERE id='voorbeeld-warmtepompen'").fetchone()[0]
        self.req("/admin/clients/voorbeeld-warmtepompen/token", {})
        new = db.connect(self.path).execute("SELECT api_token FROM clients WHERE id='voorbeeld-warmtepompen'").fetchone()[0]
        self.assertNotEqual(old, new)
        self.assertIn(new, self.req("/admin/clients/voorbeeld-warmtepompen")[1])

    def test_csrf_required(self):
        code, _, h = self.req("/admin/test/example-client", {"csrf": "wrong"}, csrf=False)
        self.assertEqual(code, 303)
        self.assertIn("err=", h["Location"])

    def test_proxy_requests_refused_without_password(self):
        self.assertEqual(self.req("/admin", headers={"X-Forwarded-For": "8.8.8.8"})[0], 403)

    def test_password_mode(self):
        os.environ["ADMIN_PASSWORD"] = "geheim"
        try:
            self.assertEqual(self.req("/admin")[0], 401)
            good = base64.b64encode(b"x:geheim").decode()
            bad = base64.b64encode(b"x:nope").decode()
            self.assertEqual(self.req("/admin", headers={"Authorization": f"Basic {bad}"})[0], 401)
            self.assertEqual(self.req("/admin", headers={"Authorization": f"Basic {good}"})[0], 200)
        finally:
            os.environ.pop("ADMIN_PASSWORD")

    def test_html_is_escaped(self):
        self.req("/admin/test/example-client", {})
        code, _, h = self.req("/admin/test/lead", {"client": "voorbeeld-warmtepompen", "name": "<script>x</script>",
                                                    "postcode": "", "message": "hi"})
        page = self.req(h["Location"].split("?")[0])[1]
        self.assertNotIn("<script>x</script>", page)
        self.assertIn("&lt;script&gt;", page)


if __name__ == "__main__":
    unittest.main()
