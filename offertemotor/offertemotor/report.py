"""Monthly ROI report per client. This is what keeps clients paying: it shows euros recovered."""
from __future__ import annotations

import statistics
from datetime import datetime, timedelta, timezone

from . import db
from . import engine
from .engine import load_client


def build(conn, client_id: str, days: int = 30) -> dict:
    since = (datetime.now(timezone.utc) - timedelta(days=days)).isoformat(timespec="seconds")
    rows = conn.execute("SELECT * FROM contacts WHERE client_id=? AND created_at>=?", (client_id, since)).fetchall()
    leads = [r for r in rows if r["kind"] == "lead"]
    quotes = [r for r in rows if r["kind"] == "quote"]
    response_secs = [
        (datetime.fromisoformat(r["first_response_at"]) - datetime.fromisoformat(r["created_at"])).total_seconds()
        for r in leads if r["first_response_at"]
    ]
    hot = [r for r in leads if db.loads(r["qualification_json"]).get("lead_score", 0) >= 4]
    # Wins count in the month they were won, whenever the quote was sent.
    won = conn.execute("SELECT * FROM contacts WHERE client_id=? AND kind='quote' AND status='won' "
                       "AND COALESCE(closed_at, created_at)>=?", (client_id, since)).fetchall()
    won_after_followup = [r for r in won if r["followup_step"] > 0]
    open_quotes = conn.execute("SELECT quote_value FROM contacts WHERE client_id=? AND kind='quote' AND status='open'",
                               (client_id,)).fetchall()
    return {
        "client": engine.load_profile(conn, client_id).company,
        "period_days": days,
        "leads": len(leads),
        "median_first_response_seconds": statistics.median(response_secs) if response_secs else None,
        "hot_leads": len(hot),
        "quotes_followed_up": len([q for q in quotes if q["followup_step"] > 0]),
        "quotes_won": len(won),
        "quotes_won_after_followup": len(won_after_followup),
        "revenue_won_after_followup_eur": round(sum(q["quote_value"] or 0 for q in won_after_followup), 2),
        "open_quote_value_eur": round(sum(q["quote_value"] or 0 for q in open_quotes), 2),
        "handoffs": len([r for r in rows if r["status"] == "handoff"]),
    }


def render_text(r: dict) -> str:
    resp = r["median_first_response_seconds"]
    resp_txt = "-" if resp is None else (f"{resp:.0f} seconden" if resp < 120 else f"{resp / 60:.0f} minuten")
    return (
        f"Rapport {r['client']} - laatste {r['period_days']} dagen\n"
        f"- Nieuwe aanvragen: {r['leads']} (warm: {r['hot_leads']})\n"
        f"- Mediane reactietijd: {resp_txt}\n"
        f"- Offertes opgevolgd: {r['quotes_followed_up']}\n"
        f"- Offertes gewonnen na opvolging: {r['quotes_won_after_followup']} "
        f"= {engine.eur(r['revenue_won_after_followup_eur'])}\n"
        f"- Openstaande offertewaarde: {engine.eur(r['open_quote_value_eur'])}\n"
        f"- Doorgegeven aan u: {r['handoffs']}\n"
    )


def send_all(conn, sender, days: int = 30) -> int:
    """Email every active client their report. Returns how many were sent."""
    sent = 0
    for row in conn.execute("SELECT id FROM clients WHERE active=1").fetchall():
        profile = load_client(conn, row["id"])
        r = build(conn, row["id"], days)
        engine.alert(conn, sender, profile, f"Uw maandrapport: {engine.eur(r['revenue_won_after_followup_eur'])} "
                                            "getekend na opvolging", render_text(r))
        sent += 1
    conn.commit()
    return sent
