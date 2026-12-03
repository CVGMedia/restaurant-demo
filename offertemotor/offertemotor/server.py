"""Tiny HTTP API (stdlib only). Put it behind Caddy/nginx for HTTPS.

POST /webhook/lead/<client_id>     JSON form fields: name, email, phone, postcode, message, whatsapp_optin
POST /webhook/form/<client_id>?token=...   any website-form payload (e.g. Netlify outgoing webhook);
                                   Dutch or English field names, extra fields go into the message
POST /webhook/quote/<client_id>    JSON: name, email, phone, reference, value, description, sent_at, channel
POST /webhook/reply/<client_id>    JSON: contact_id, body        (from inbound-email parser / WhatsApp relay)
POST /webhook/outcome/<client_id>  JSON: contact_id, outcome ('won'|'lost')
GET  /report/<client_id>?days=30
All requests above need header  X-Api-Token: <client token>

GET  /demo/demo-<id>  + POST /demo/demo-<id>/lead   live sales demo (DEMO_ENABLED=1), see demo.py
POST /inbound/email   raw MIME body; headers X-Inbound-Secret (= env INBOUND_SECRET) and
                      X-Envelope-To (the real recipient). Sent by the Cloudflare Email Worker in
                      deploy/email-worker.js. Handles BCC'd quotes and customer replies.
"""
from __future__ import annotations

import json
import os
import re
import secrets
import threading
import time
import traceback
from contextlib import closing
from datetime import datetime, timezone
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from urllib.parse import parse_qs, urlparse

from . import admin, db, demo, engine, inbound, report

_lock = threading.Lock()   # SQLite + simple handlers: serialise writes
MAX_JSON = 1_000_000       # bytes; webhook payloads are small


def make_handler(db_path: str, brain, sender, info: dict | None = None):
    info = info or {"live": False, "claude": False}
    limiter = demo.RateLimiter()

    class Handler(BaseHTTPRequestHandler):
        def _reply(self, code: int, payload: dict) -> None:
            data = json.dumps(payload, ensure_ascii=False).encode()
            self.send_response(code)
            self.send_header("Content-Type", "application/json; charset=utf-8")
            self.send_header("Content-Length", str(len(data)))
            self.end_headers()
            self.wfile.write(data)

        def _route(self):
            parts = urlparse(self.path).path.strip("/").split("/")
            return parts

        def _authorised(self, conn, client_id: str, token: str = "") -> bool:
            return engine.check_token(conn, client_id, self.headers.get("X-Api-Token", "") or token)

        def _admin(self, method: str):
            with _lock, closing(db.connect(db_path)) as conn:
                admin.handle(self, method, conn, brain, sender, info)

        def _read_json(self, limit: int = MAX_JSON):
            length = int(self.headers.get("Content-Length", "0") or 0)
            if length > limit:
                raise ValueError("payload too large")
            return json.loads(self.rfile.read(length) or b"{}")

        def do_GET(self):
            parts = self._route()
            if parts == [""]:
                self.send_response(302); self.send_header("Location", "/admin")
                self.send_header("Content-Length", "0"); self.end_headers()
                return
            if parts[0] == "admin":
                return self._admin("GET")
            if parts == ["health"]:
                return self._reply(200, {"ok": True})
            if len(parts) == 2 and parts[0] == "demo" and demo.enabled() and demo.is_demo_client(parts[1]):
                try:
                    with closing(db.connect(db_path)) as conn:
                        company = engine.load_client(conn, parts[1]).company
                except KeyError:
                    return self._reply(404, {"error": "not found"})
                data = demo.page(company).encode()
                self.send_response(200)
                self.send_header("Content-Type", "text/html; charset=utf-8")
                self.send_header("Content-Length", str(len(data)))
                self.end_headers()
                return self.wfile.write(data)
            if len(parts) == 2 and parts[0] == "report":
                with closing(db.connect(db_path)) as conn:
                    if not self._authorised(conn, parts[1]):
                        return self._reply(401, {"error": "unauthorised"})
                    try:
                        days = max(1, min(int(parse_qs(urlparse(self.path).query).get("days", ["30"])[0]), 3660))
                        return self._reply(200, report.build(conn, parts[1], days))
                    except (ValueError, KeyError) as e:
                        return self._reply(400, {"error": str(e)})
            self._reply(404, {"error": "not found"})

        def do_POST(self):
            parts = self._route()
            if parts[0] == "admin":
                return self._admin("POST")
            if parts == ["inbound", "email"]:
                return self._inbound_email()
            if len(parts) == 3 and parts[0] == "demo" and parts[2] == "lead":
                return self._demo_lead(parts[1])
            if len(parts) != 3 or parts[0] != "webhook":
                return self._reply(404, {"error": "not found"})
            kind, client_id = parts[1], parts[2]
            # Form services (e.g. Netlify outgoing webhooks) cannot set headers: token may come in the URL.
            token_in_url = parse_qs(urlparse(self.path).query).get("token", [""])[0]
            try:
                body = self._read_json()
                if not isinstance(body, dict):
                    raise ValueError("expected a JSON object")
            except (ValueError, json.JSONDecodeError) as e:
                return self._reply(400, {"error": f"invalid json: {e}"})
            with _lock, closing(db.connect(db_path)) as conn:
                if not self._authorised(conn, client_id, token_in_url):
                    return self._reply(401, {"error": "unauthorised"})
                try:
                    if kind == "lead":
                        cid = engine.handle_new_lead(conn, brain, sender, client_id, body)
                    elif kind == "form":       # any website form, e.g. Netlify form notification
                        cid = engine.handle_new_lead(conn, brain, sender, client_id, engine.lead_from_form(body))
                    elif kind == "quote":
                        cid = engine.register_quote(conn, client_id, body)
                    elif kind in ("reply", "outcome"):
                        cid = int(body["contact_id"])
                        if db.get_contact(conn, cid)["client_id"] != client_id:
                            return self._reply(403, {"error": "contact belongs to another client"})
                        if kind == "reply":
                            engine.handle_inbound(conn, brain, sender, cid, str(body["body"]))
                        else:
                            engine.mark_outcome(conn, cid, body["outcome"])
                    else:
                        return self._reply(404, {"error": "unknown webhook"})
                except (KeyError, ValueError, TypeError) as e:
                    return self._reply(400, {"error": str(e)})
                except Exception as e:  # e.g. mail server down: the lead itself is already saved
                    traceback.print_exc()
                    return self._reply(500, {"error": f"{type(e).__name__}: {e}"})
            self._reply(200, {"ok": True, "contact_id": cid})

        def _demo_lead(self, client_id: str):
            if not (demo.enabled() and demo.is_demo_client(client_id)):
                return self._reply(404, {"error": "not found"})
            # Last entry = the address Caddy saw; earlier entries can be forged by the client.
            ip = self.headers.get("X-Forwarded-For", self.client_address[0]).split(",")[-1].strip()
            if not limiter.allow(ip):
                return self._reply(429, {"error": "te veel aanvragen, probeer later opnieuw"})
            try:
                form = self._read_json(20_000)
                if not isinstance(form, dict):
                    raise ValueError("expected a JSON object")
            except (ValueError, json.JSONDecodeError):
                return self._reply(400, {"error": "invalid json"})
            with _lock, closing(db.connect(db_path)) as conn:
                try:
                    return self._reply(200, demo.run(conn, brain, client_id, form))
                except KeyError:
                    return self._reply(404, {"error": "not found"})
                except Exception as e:
                    traceback.print_exc()
                    return self._reply(500, {"error": f"{type(e).__name__}"})

        def _inbound_email(self):
            secret = os.environ.get("INBOUND_SECRET", "")
            if not secret or not secrets.compare_digest(self.headers.get("X-Inbound-Secret", ""), secret):
                return self._reply(401, {"error": "unauthorised"})
            length = int(self.headers.get("Content-Length", "0") or 0)
            if length > 25_000_000:
                return self._reply(413, {"error": "too large"})
            raw = self.rfile.read(length)
            with _lock, closing(db.connect(db_path)) as conn:
                try:
                    result = inbound.handle_raw_email(conn, brain, sender, raw, self.headers.get("X-Envelope-To", ""))
                except Exception as e:  # 500 makes the email worker retry later
                    traceback.print_exc()
                    return self._reply(500, {"error": f"{type(e).__name__}"})
            self._reply(200, result)

        def log_message(self, fmt, *args):  # quieter logs; skip health checks; never log tokens
            if self.path != "/health":
                print("[http]", re.sub(r"token=[^&\s\"]+", "token=***", fmt % args), flush=True)

    return Handler


TICK_SECONDS = 15 * 60


def scheduler_step(db_path: str, brain, sender, now: datetime, last_tick: float, monotonic_now: float) -> float:
    """One scheduler pass. Returns the (possibly updated) time of the last tick.

    - every 15 minutes: send due follow-ups (engine.tick applies the Mon-Sat 08-20 sending hours)
    - on the 1st of the month from 08:00 Brussels time: send the monthly reports, once
    """
    with _lock, closing(db.connect(db_path)) as conn:
        if monotonic_now - last_tick >= TICK_SECONDS:
            sent = engine.tick(conn, brain, sender, now=now)
            if sent:
                print(f"[scheduler] sent {sent} follow-up(s)", flush=True)
            last_tick = monotonic_now
        local = now.astimezone(engine.LOCAL_TZ)
        key = f"reports-{local:%Y-%m}"
        if local.day == 1 and local.hour >= 8 and not conn.execute("SELECT 1 FROM meta WHERE key=?", (key,)).fetchone():
            n = report.send_all(conn, sender)
            conn.execute("INSERT INTO meta (key, value) VALUES (?, ?)", (key, now.isoformat(timespec="seconds")))
            conn.commit()
            print(f"[scheduler] sent {n} monthly report(s)", flush=True)
    return last_tick


def _run_scheduler(db_path: str, brain, sender, stop: threading.Event) -> None:
    last_tick = -TICK_SECONDS
    while not stop.wait(60):
        try:
            last_tick = scheduler_step(db_path, brain, sender, datetime.now(timezone.utc), last_tick, time.monotonic())
        except Exception:  # never let the scheduler die; try again next minute
            traceback.print_exc()


def serve(db_path: str, brain, sender, host: str = "127.0.0.1", port: int = 8080, info: dict | None = None,
          open_browser: bool = False, scheduler: bool = False) -> None:
    httpd = ThreadingHTTPServer((host, port), make_handler(db_path, brain, sender, info))
    if scheduler:
        threading.Thread(target=_run_scheduler, args=(db_path, brain, sender, threading.Event()),
                         daemon=True, name="scheduler").start()
        print("Scheduler on: follow-ups every 15 minutes, monthly reports on the 1st.")
    url = f"http://{'127.0.0.1' if host in ('0.0.0.0', '') else host}:{port}/admin"
    print(f"OfferteMotor is running. Dashboard: {url}")
    print("Keep this window open. Press Ctrl+C to stop.")
    if open_browser:
        import webbrowser
        threading.Timer(1.0, webbrowser.open, (url,)).start()
    httpd.serve_forever()
