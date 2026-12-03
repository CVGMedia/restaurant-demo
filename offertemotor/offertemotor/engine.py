"""Core business logic: new leads, logged quotes, customer replies, and timed follow-ups."""
from __future__ import annotations

import json
import os
import re
import secrets
import sqlite3
from datetime import datetime, timedelta, timezone
from zoneinfo import ZoneInfo

from . import db
from .ai import Brain, RefusedError
from .models import ClientProfile

LEAD_FOLLOWUP_DAYS = [1, 3]           # nudges when a new lead goes quiet
INTENT_NL = {  # alert subjects the contractor reads
    "accepts_quote": "gaat akkoord met de offerte", "question": "heeft een vraag over de offerte",
    "price_objection": "vindt de prijs te hoog", "wants_to_wait": "wil nog even wachten",
    "chose_competitor": "koos een andere firma", "not_interested": "is niet meer geïnteresseerd",
    "unsubscribe": "wil geen berichten meer", "other": "reageerde op de offerte",
}
LOCAL_TZ = ZoneInfo("Europe/Brussels")


# ---------- clients ----------

def add_client(conn: sqlite3.Connection, profile: ClientProfile) -> str:
    token = secrets.token_urlsafe(24)
    conn.execute(
        "INSERT INTO clients (id, profile_json, api_token, created_at) VALUES (?,?,?,?)",
        (profile.id, profile.model_dump_json(), token, db.now_iso()),
    )
    conn.commit()
    return token


def load_client(conn: sqlite3.Connection, client_id: str) -> ClientProfile:
    row = conn.execute("SELECT profile_json FROM clients WHERE id=? AND active=1", (client_id,)).fetchone()
    if row is None:
        raise KeyError(f"unknown or inactive client {client_id}")
    return ClientProfile.model_validate_json(row["profile_json"])


def load_profile(conn: sqlite3.Connection, client_id: str) -> ClientProfile:
    """Profile of any client, active or paused (for reports and the dashboard)."""
    row = conn.execute("SELECT profile_json FROM clients WHERE id=?", (client_id,)).fetchone()
    if row is None:
        raise KeyError(f"unknown client {client_id}")
    return ClientProfile.model_validate_json(row["profile_json"])


def rotate_token(conn: sqlite3.Connection, client_id: str) -> str:
    """Issue a new API token (the old one stops working immediately)."""
    token = secrets.token_urlsafe(24)
    if conn.execute("UPDATE clients SET api_token=? WHERE id=?", (token, client_id)).rowcount != 1:
        raise KeyError(f"unknown client {client_id}")
    conn.commit()
    return token


def check_token(conn: sqlite3.Connection, client_id: str, token: str) -> bool:
    row = conn.execute("SELECT api_token FROM clients WHERE id=?", (client_id,)).fetchone()
    return row is not None and secrets.compare_digest(row["api_token"], token or "")


# ---------- helpers ----------

def _parse(ts: str) -> datetime:
    d = datetime.fromisoformat(ts)
    return d if d.tzinfo else d.replace(tzinfo=LOCAL_TZ)


def _schedule(conn, contact_id: int, when: datetime | None) -> None:
    # Always store UTC, so timestamps compare correctly (also as text in SQL).
    conn.execute("UPDATE contacts SET next_action_at=? WHERE id=?",
                 (when.astimezone(timezone.utc).isoformat(timespec="seconds") if when else None, contact_id))


def due_contacts(conn, now: datetime) -> list:
    """Open contacts of active clients whose next follow-up is due at `now`.

    Compared as real datetimes (not text), so older rows stored with another UTC offset are handled too.
    """
    rows = conn.execute(
        "SELECT c.* FROM contacts c JOIN clients k ON k.id=c.client_id "
        "WHERE c.status='open' AND k.active=1 AND c.next_action_at IS NOT NULL").fetchall()
    return [r for r in rows if _parse(r["next_action_at"]) <= now]


_STOP_PHRASES = re.compile(
    r"geen (berichten|mails?|e-?mails?|opvolging|contact) meer|niet meer (contacteren|mailen|sturen)"
    r"|uit(te)?schrijven|uit te schrijven|schrijf (me|mij) uit|afmelden|af te melden|meld (me|mij) af"
    r"|unsubscribe|laat (me|mij) met rust", re.I)


def wants_stop(text: str) -> bool:
    """Deterministic opt-out check, so a 'stop' never depends on the AI understanding it."""
    t = text.strip()
    if _STOP_PHRASES.search(t):
        return True
    words = re.findall(r"\w+", t.lower())
    return "stop" in words and len(words) <= 8


def parse_amount(value) -> float:
    """Euro amounts as people write them: 14800, '14.800', '14.800,50', '€ 14 800', '14800.5'."""
    if value is None or value == "":
        return 0.0
    if isinstance(value, (int, float)):
        return float(value)
    s = re.sub(r"[€\s]|eur(o)?", "", str(value), flags=re.I)
    if "," in s and "." in s:                       # 14.800,50
        s = s.replace(".", "").replace(",", ".")
    elif "," in s:                                  # 14800,50 or 14,800
        head, _, tail = s.rpartition(",")
        s = s.replace(",", "") if len(tail) == 3 else head.replace(",", "") + "." + tail
    elif s.count(".") > 1 or (s.count(".") == 1 and len(s.rpartition(".")[2]) == 3):
        s = s.replace(".", "")                      # 14.800 or 1.234.567
    return float(s)


def _cadence(profile: ClientProfile, kind: str) -> list[int]:
    return LEAD_FOLLOWUP_DAYS if kind == "lead" else profile.followup_days


def alert(conn, sender, profile: ClientProfile, subject: str, body: str, contact_id: int | None = None,
          attachments: list[tuple[str, str, bytes]] | None = None) -> None:
    """Notify the contractor AND keep a copy, so the dashboard shows every alert.

    attachments: (filename, content_type, data) tuples, forwarded to the owner by email.
    """
    stored = body + ("\n\nBijlagen: " + ", ".join(a[0] for a in attachments) if attachments else "")
    conn.execute("INSERT INTO alerts (client_id, contact_id, subject, body, created_at) VALUES (?,?,?,?,?)",
                 (profile.id, contact_id, subject, stored, db.now_iso()))
    if attachments:
        sender.notify_owner(profile, subject, body, attachments=attachments)
    else:
        sender.notify_owner(profile, subject, body)


def eur(value) -> str:
    """14800 -> '€ 14.800' (Belgian/Dutch notation)."""
    try:
        return "€ " + f"{float(value):,.0f}".replace(",", ".")
    except (TypeError, ValueError):
        return "€ ?"


def actual_send_time(due: datetime) -> datetime:
    """When a follow-up that is due at `due` really goes out: the first moment inside sending hours."""
    t = due
    for _ in range(8 * 24):            # at most a week of hours to scan
        if within_sending_hours(t):
            return t
        local = t.astimezone(LOCAL_TZ)
        t = (local.replace(minute=0, second=0, microsecond=0) + timedelta(hours=1)).astimezone(timezone.utc)
    return due


_CLOSING = r"(?:met\s+)?(?:vriendelijke|beste|hartelijke)\s+groet(?:en)?|groeten"


def finalize(profile: ClientProfile, body: str) -> str:
    """Strip any sign-off the model wrote at the END of the message and add the standard signature.

    Only trailing closings/signatures are removed, never content. The signature tells the
    customer they are talking to a digital assistant (AI Act transparency).
    """
    sig = re.escape(f"{profile.sender_name} van {profile.company}")
    tail = re.compile(rf"(?:[\s,.\-]*(?:{_CLOSING}|{sig}))+[\s,.\-]*$", re.I)
    text = body.strip()
    stripped = tail.sub("", text)
    if stripped != text and stripped and stripped[-1] not in ".!?":
        stripped += "."
    return f"{stripped or text}\n\n{profile.signature()}"


def _handoff(conn, sender, profile, contact, subject: str, reason: str) -> None:
    conn.execute("UPDATE contacts SET status='handoff', next_action_at=NULL WHERE id=?", (contact["id"],))
    db.add_message(conn, contact["id"], "note", f"Overgedragen aan eigenaar: {reason}")
    convo = "\n".join(f"{h['direction'].upper()}: {h['body']}" for h in db.history(conn, contact["id"]))
    footer = ""
    if contact["kind"] == "quote" and os.environ.get("REPLY_DOMAIN"):
        from .inbound import outcome_links
        footer = outcome_links(contact["id"], os.environ["REPLY_DOMAIN"])
    alert(conn, sender, profile, subject,
          f"{reason}\n\nKlant: {contact['name']} | {contact['email'] or ''} {contact['phone'] or ''}\n\n{convo}{footer}",
          contact["id"])


def _send(conn, sender, profile, contact, body: str) -> None:
    body = finalize(profile, body)
    sender.send(contact, profile, body)
    db.add_message(conn, contact["id"], "out", body)
    if contact["first_response_at"] is None:
        conn.execute("UPDATE contacts SET first_response_at=? WHERE id=?", (db.now_iso(), contact["id"]))


def within_sending_hours(now: datetime) -> bool:
    """Scheduled follow-ups go out Mon-Sat 08:00-20:00 Brussels time. Replies to the customer are instant."""
    local = now.astimezone(LOCAL_TZ)
    return local.weekday() < 6 and 8 <= local.hour < 20


# ---------- events ----------

def handle_new_lead(conn, brain: Brain, sender, client_id: str, lead: dict) -> int:
    """A form / ad lead arrived. Answer within seconds, qualify, push to a site visit."""
    profile = load_client(conn, client_id)
    channel = lead.get("channel") or ("whatsapp" if lead.get("whatsapp_optin") and lead.get("phone") else "email")
    cur = conn.execute(
        "INSERT INTO contacts (client_id, kind, name, email, phone, channel, details_json, created_at) "
        "VALUES (?,?,?,?,?,?,?,?)",
        (client_id, "lead", lead.get("name"), lead.get("email"), lead.get("phone"), channel,
         json.dumps(lead, ensure_ascii=False), db.now_iso()),
    )
    contact_id = cur.lastrowid
    db.add_message(conn, contact_id, "in", lead.get("message") or "(formulier zonder bericht)")
    conn.commit()           # saved before the AI runs: an AI or network error can never lose a lead
    _respond_to_lead(conn, brain, sender, profile, contact_id)
    conn.commit()
    return contact_id


def _respond_to_lead(conn, brain, sender, profile, contact_id: int) -> None:
    contact = db.get_contact(conn, contact_id)
    previous_score = db.loads(contact["qualification_json"]).get("lead_score", 0)
    try:
        reply = brain.lead_reply(profile, db.loads(contact["details_json"]), db.history(conn, contact_id))
    except RefusedError as e:
        _handoff(conn, sender, profile, contact, "Aanvraag vraagt manuele opvolging", str(e))
        return
    except Exception as e:  # API down, timeout, rate limit...: the owner answers this one himself
        _log_ai_error("lead_reply", contact_id, e)
        _handoff(conn, sender, profile, contact, "Nieuwe aanvraag: graag zelf beantwoorden",
                 "De digitale assistent kon deze aanvraag nu niet beantwoorden (technische storing).")
        return
    conn.execute("UPDATE contacts SET qualification_json=? WHERE id=?",
                 (reply.model_dump_json(exclude={"message"}), contact_id))
    if reply.message.strip():
        _send(conn, sender, profile, contact, reply.message)
    if reply.next_action == "handoff_human":
        _handoff(conn, sender, profile, db.get_contact(conn, contact_id), "Aanvraag voor u", reply.reason)
    elif reply.next_action == "disqualify":
        # Not a lost sale: this customer is outside what the contractor does. Kept apart from 'lost'.
        conn.execute("UPDATE contacts SET status='unfit', next_action_at=NULL WHERE id=?", (contact_id,))
    else:
        if reply.lead_score >= 4 and previous_score < 4:     # alert once, when the lead turns warm
            alert(conn, sender, profile, f"Warme lead ({reply.lead_score}/5): {contact['name']}",
                  f"{reply.job_type} | {reply.postcode} | {reply.timeline}\n{reply.reason}", contact_id)
        conn.execute("UPDATE contacts SET followup_step=0 WHERE id=?", (contact_id,))
        _schedule(conn, contact_id, datetime.now(timezone.utc) + timedelta(days=LEAD_FOLLOWUP_DAYS[0]))


def register_quote(conn, client_id: str, quote: dict) -> int:
    """The contractor sent a quote. We take over the follow-up until the customer answers."""
    profile = load_client(conn, client_id)
    sent_at = _parse(quote["sent_at"]) if quote.get("sent_at") else datetime.now(timezone.utc)
    value = parse_amount(quote.get("value"))
    channel = quote.get("channel") or "email"
    cur = conn.execute(
        "INSERT INTO contacts (client_id, kind, name, email, phone, channel, details_json, quote_value, created_at) "
        "VALUES (?,?,?,?,?,?,?,?,?)",
        (client_id, "quote", quote.get("name"), quote.get("email"), quote.get("phone"), channel,
         json.dumps(quote, ensure_ascii=False), value, db.now_iso()),
    )
    contact_id = cur.lastrowid
    db.add_message(conn, contact_id, "note",
                   f"Offerte {quote.get('reference', '')} verstuurd: {quote.get('description', '')} ({eur(value)})")
    _schedule(conn, contact_id, sent_at + timedelta(days=profile.followup_days[0]))
    conn.commit()
    return contact_id


def handle_inbound(conn, brain: Brain, sender, contact_id: int, body: str) -> None:
    """A customer replied (email or WhatsApp)."""
    contact = db.get_contact(conn, contact_id)
    profile = load_client(conn, contact["client_id"])
    db.add_message(conn, contact_id, "in", body)
    if contact["status"] in ("handoff", "won", "stopped") or (contact["kind"] == "quote" and contact["status"] == "lost"):
        alert(conn, sender, profile, f"Nieuw bericht van {contact['name']}", body, contact_id)
        conn.commit()
        return
    if wants_stop(body):
        _stop(conn, sender, profile, contact, body)
        conn.commit()
        return
    if contact["kind"] == "lead":
        _respond_to_lead(conn, brain, sender, profile, contact_id)
        conn.commit()
        return

    conn.commit()           # the customer's message is saved whatever happens next
    try:
        a = brain.analyze_inbound(profile, db.loads(contact["details_json"]), db.history(conn, contact_id))
    except RefusedError as e:
        _handoff(conn, sender, profile, contact, "Antwoord op offerte", str(e))
        conn.commit()
        return
    except Exception as e:
        _log_ai_error("analyze_inbound", contact_id, e)
        _handoff(conn, sender, profile, contact, f"{contact['name']} antwoordde: graag zelf reageren",
                 "De digitale assistent kon dit antwoord nu niet verwerken (technische storing).")
        conn.commit()
        return
    if a.intent == "unsubscribe":
        _stop(conn, sender, profile, contact, body)
        conn.commit()
        return
    if a.intent == "chose_competitor" or a.intent == "not_interested":
        conn.execute("UPDATE contacts SET status='lost', next_action_at=NULL WHERE id=?", (contact_id,))
    if a.message.strip():
        _send(conn, sender, profile, contact, a.message)
    if a.escalate or a.intent == "accepts_quote":
        _handoff(conn, sender, profile, db.get_contact(conn, contact_id),
                 f"{contact['name']} {INTENT_NL.get(a.intent, 'reageerde')}", a.summary)
    elif db.get_contact(conn, contact_id)["status"] == "open":
        # Conversation is alive again: pause the cadence for a few days, then resume.
        _schedule(conn, contact_id, datetime.now(timezone.utc) + timedelta(days=4))
    conn.commit()


def _stop(conn, sender, profile, contact, body: str) -> None:
    """Customer asked to stop: no reply, no more follow-ups, tell the owner."""
    conn.execute("UPDATE contacts SET status='stopped', next_action_at=NULL WHERE id=?", (contact["id"],))
    what = "de offerte" if contact["kind"] == "quote" else "de aanvraag"
    alert(conn, sender, profile, f"{contact['name']} wil geen berichten meer",
          "De klant vroeg om te stoppen. Er worden geen berichten meer verstuurd.\n"
          f"Wilt u {what} nog redden? Bel de klant dan zelf.\n\nLaatste bericht van de klant:\n{body}", contact["id"])


def _log_ai_error(where: str, contact_id: int, error: Exception) -> None:
    print(f"[ai-error] {where} contact={contact_id}: {type(error).__name__}: {error}", flush=True)


# Field names used by website forms (our own Netlify form is Dutch) -> lead keys.
_FORM_FIELDS = {
    "name": ("name", "naam", "voornaam"), "email": ("email", "e-mail", "mail"),
    "phone": ("phone", "telefoon", "tel", "gsm"), "postcode": ("postcode", "zip"),
    "message": ("message", "bericht", "vraag", "opmerking"),
}


def lead_from_form(data: dict) -> dict:
    """Turn any website-form payload (e.g. a Netlify form notification) into a lead.

    Known fields are mapped; everything else (company, trade, ...) is kept and added to the message,
    so the assistant sees all of it.
    """
    fields = data.get("data") if isinstance(data.get("data"), dict) else data
    fields = {str(k).lower(): ("" if v is None else str(v)).strip() for k, v in fields.items()}
    skip = {"form-name", "ip", "user_agent", "referrer", "website", "csrf"}
    lead, used = {}, set()
    for key, names in _FORM_FIELDS.items():
        for n in names:
            if fields.get(n):
                lead[key] = fields[n]
                used.add(n)
                break
    extra = [f"{k}: {v}" for k, v in fields.items() if v and k not in used and k not in skip]
    if extra:
        lead["message"] = (lead.get("message", "") + "\n" + "\n".join(extra)).strip()
    if not lead.get("message"):
        lead["message"] = "(formulier zonder bericht)"
    return lead


def mark_outcome(conn, contact_id: int, outcome: str) -> None:
    """Contractor reports the result: 'won' or 'lost'."""
    if outcome not in ("won", "lost"):
        raise ValueError("outcome must be won or lost")
    conn.execute("UPDATE contacts SET status=?, next_action_at=NULL, closed_at=? WHERE id=?",
                 (outcome, db.now_iso(), contact_id))
    conn.commit()


def send_followup(conn, brain: Brain, sender, contact, now: datetime) -> bool:
    """Send the next follow-up for one contact and schedule the one after. Returns True if sent."""
    profile = load_client(conn, contact["client_id"])
    cadence = _cadence(profile, contact["kind"])
    step = contact["followup_step"]
    if step >= len(cadence):
        _schedule(conn, contact["id"], None)
        conn.commit()
        return False
    try:
        fu = brain.followup(profile, db.loads(contact["details_json"]), step, db.history(conn, contact["id"]))
    except RefusedError as e:
        _handoff(conn, sender, profile, contact, "Opvolging vraagt manuele check", str(e))
        conn.commit()
        return False
    except Exception as e:  # temporary problem: keep the schedule, the next run tries again
        _log_ai_error("followup", contact["id"], e)
        return False
    _send(conn, sender, profile, contact, fu.message)
    step += 1
    conn.execute("UPDATE contacts SET followup_step=? WHERE id=?", (step, contact["id"]))
    if step < len(cadence):
        _schedule(conn, contact["id"], now + timedelta(days=cadence[step] - cadence[step - 1]))
    else:
        _schedule(conn, contact["id"], None)
    conn.commit()
    return True


def send_next_followup_now(conn, brain: Brain, sender, contact_id: int) -> bool:
    """Dashboard / test button: send the next follow-up immediately, ignoring the schedule and sending hours."""
    contact = db.get_contact(conn, contact_id)
    if contact["status"] != "open":
        return False
    return send_followup(conn, brain, sender, contact, datetime.now(timezone.utc))


def tick(conn, brain: Brain, sender, now: datetime | None = None) -> int:
    """Send every follow-up that is due. Run from cron every 15 minutes. Returns messages sent."""
    now = now or datetime.now(timezone.utc)
    if not within_sending_hours(now):
        return 0
    return sum(send_followup(conn, brain, sender, contact, now) for contact in due_contacts(conn, now))
