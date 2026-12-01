"""Command line.

python -m offertemotor add-client examples/client.json     -> prints the client's API token
python -m offertemotor serve [--live]                       -> webhook server
python -m offertemotor tick  [--live]                       -> send due follow-ups (cron, every 15 min)
python -m offertemotor report <client_id> [--days 30]
python -m offertemotor demo                                 -> full offline walkthrough, no API key needed

--live uses Claude + real email/WhatsApp. Without it: Claude is still used if ANTHROPIC credentials
exist, but messages are printed instead of sent. --fake uses the offline FakeBrain.
"""
from __future__ import annotations

import argparse
import json
import os
import tempfile
from datetime import datetime, timedelta, timezone

from . import db, engine, report
from .ai import ClaudeBrain, FakeBrain
from .channels import ConsoleSender, LiveSender
from .models import ClientProfile

DB_PATH = os.environ.get("OFFERTEMOTOR_DB", "offertemotor.sqlite3")


def _brain(args):
    return FakeBrain() if getattr(args, "fake", False) else ClaudeBrain()


def _sender(args):
    return LiveSender() if getattr(args, "live", False) else ConsoleSender()


def demo() -> None:
    """Simulates one contractor: a lead, a quote, the follow-up cadence, a reply, the report."""
    path = os.path.join(tempfile.mkdtemp(), "demo.sqlite3")
    conn = db.connect(path)
    here = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    with open(os.path.join(here, "examples", "client.json"), encoding="utf-8") as f:
        profile = ClientProfile.model_validate(json.load(f))
    engine.add_client(conn, profile)
    brain, sender = FakeBrain(), ConsoleSender()

    print("=== 1. Lead arrives via website form at 22:14 ===")
    engine.handle_new_lead(conn, brain, sender, profile.id, {
        "name": "Sofie Peeters", "email": "sofie@example.com", "postcode": "2440",
        "message": "Wij willen onze gasketel vervangen door een warmtepomp. Rijwoning uit 1975.",
    })

    print("=== 2. Contractor logs a quote of EUR 14.800 ===")
    sent = datetime.now(timezone.utc) - timedelta(days=3)
    qid = engine.register_quote(conn, profile.id, {
        "name": "Tom Wouters", "email": "tom@example.com", "reference": "OFF-2026-118",
        "value": 14800, "description": "Lucht-water warmtepomp 8 kW + buffervat", "sent_at": sent.isoformat(),
    })

    print("=== 3. Cron tick on a weekday morning: due follow-ups are sent ===")
    tuesday_10am = datetime(2027, 1, 12, 9, 0, tzinfo=timezone.utc)
    conn.execute("UPDATE contacts SET next_action_at=? WHERE id=?", (sent.isoformat(), qid))
    print("sent:", engine.tick(conn, brain, sender, now=tuesday_10am))

    print("=== 4. Customer replies 'akkoord' -> owner is alerted ===")
    engine.handle_inbound(conn, brain, sender, qid, "Ok, wij gaan akkoord. Wanneer kunnen jullie starten?")
    engine.mark_outcome(conn, qid, "won")

    print("=== 5. Monthly report ===")
    print(report.render_text(report.build(conn, profile.id)))


def main() -> None:
    p = argparse.ArgumentParser(prog="offertemotor")
    sub = p.add_subparsers(dest="cmd", required=True)
    a = sub.add_parser("add-client"); a.add_argument("profile")
    s = sub.add_parser("serve"); s.add_argument("--host", default="127.0.0.1"); s.add_argument("--port", type=int, default=8080)
    t = sub.add_parser("tick")
    r = sub.add_parser("report"); r.add_argument("client_id"); r.add_argument("--days", type=int, default=30)
    sr = sub.add_parser("send-reports", help="email the ROI report to every active client (cron, 1st of month)")
    sr.add_argument("--days", type=int, default=30); sr.add_argument("--live", action="store_true")
    sub.add_parser("demo")
    d = sub.add_parser("draft-profile", help="draft a client profile JSON from their website")
    d.add_argument("client_id"); d.add_argument("owner_email"); d.add_argument("urls", nargs="+")
    for sp in (s, t):
        sp.add_argument("--live", action="store_true"); sp.add_argument("--fake", action="store_true")
    args = p.parse_args()

    if args.cmd == "demo":
        return demo()
    if args.cmd == "draft-profile":
        import sys
        from .onboarding import draft_profile, fetch_text
        pages = {u: fetch_text(u) for u in args.urls}
        profile, questions = draft_profile(args.client_id, args.owner_email, pages)
        print(profile.model_dump_json(indent=2))
        print("\nAsk on the onboarding call:\n- " + "\n- ".join(questions or ["(none)"]), file=sys.stderr)
        return
    conn = db.connect(DB_PATH)
    if args.cmd == "add-client":
        with open(args.profile, encoding="utf-8") as f:
            token = engine.add_client(conn, ClientProfile.model_validate(json.load(f)))
        print(f"Client added. API token (store it in the client's form integration): {token}")
    elif args.cmd == "serve":
        from .server import serve
        serve(DB_PATH, _brain(args), _sender(args), args.host, args.port)
    elif args.cmd == "tick":
        print(f"sent {engine.tick(conn, _brain(args), _sender(args))} follow-ups")
    elif args.cmd == "report":
        print(report.render_text(report.build(conn, args.client_id, args.days)))
    elif args.cmd == "send-reports":
        print(f"sent {report.send_all(conn, _sender(args), args.days)} reports")


if __name__ == "__main__":
    main()
