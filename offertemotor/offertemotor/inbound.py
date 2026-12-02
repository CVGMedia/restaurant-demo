"""Inbound email: one entry point for everything that arrives by mail.

Two address patterns on REPLY_DOMAIN (catch-all routed to POST /inbound/email):
  offerte+<client_id>@domain   contractor BCCs this when sending a quote -> quote is logged automatically
  reply+<contact_id>@domain    customer replies to our messages          -> AI continues the conversation

The envelope recipient must be passed separately (header X-Envelope-To), because BCC addresses
never appear in the message headers.
"""
from __future__ import annotations

import html
import os
import re
from email import policy
from email.message import EmailMessage
from email.parser import BytesParser
from email.utils import getaddresses, parseaddr, parsedate_to_datetime

from . import db, engine

_QUOTE_RE = re.compile(r"^offerte\+([a-z0-9-]+)@", re.I)
_REPLY_RE = re.compile(r"^reply\+(\d+)@", re.I)
_OUTCOME_RE = re.compile(r"^(won|lost)\+(\d+)@", re.I)

# Lines that start the quoted part of a reply (Dutch, English, French mail clients).
_CUT = re.compile(
    r"^(>|-{2,}\s*(original|oorspronkelijk)|_{5,}|"
    r"(op|on|le)\s.+(schreef|wrote|a écrit)\s?.*:\s*$|"
    r"(van|from|de)\s*:\s.+)",
    re.I,
)


def strip_quoted(text: str) -> str:
    """Keep only what the customer newly wrote."""
    kept = []
    for line in text.splitlines():
        if _CUT.match(line.strip()):
            break
        kept.append(line)
    return "\n".join(kept).strip()


def _body_text(msg: EmailMessage) -> str:
    part = msg.get_body(preferencelist=("plain", "html"))
    if part is None:
        return ""
    text = part.get_content()
    if part.get_content_type() == "text/html":
        text = re.sub(r"<(br|/p|/div)[^>]*>", "\n", text, flags=re.I)
        text = re.sub(r"(?is)<(script|style)[^>]*>.*?</\1>", "", text)
        text = re.sub(r"<[^>]+>", "", text)
        text = html.unescape(text).replace("\xa0", " ")
    return text


def _attachments(msg: EmailMessage, max_total: int = 15_000_000) -> list[tuple[str, str, bytes]]:
    """All attachments (any type) up to a total size, for forwarding to the owner."""
    out, total = [], 0
    for part in msg.iter_attachments():
        data = part.get_payload(decode=True) or b""
        if total + len(data) > max_total:
            break
        total += len(data)
        out.append((part.get_filename() or "bijlage", part.get_content_type(), data))
    return out


def _pdfs(msg: EmailMessage, max_bytes: int = 10_000_000) -> list[bytes]:
    out = []
    for part in msg.iter_attachments():
        if part.get_content_type() == "application/pdf":
            data = part.get_content()
            if isinstance(data, bytes) and len(data) <= max_bytes:
                out.append(data)
    return out


def handle_raw_email(conn, brain, sender, raw: bytes, envelope_to: str) -> dict:
    """Route one inbound email. Returns a small status dict (also used as the HTTP response)."""
    msg = BytesParser(policy=policy.default).parsebytes(raw)
    from_addr = parseaddr(str(msg.get("From", "")))[1].lower()
    envelope_to = envelope_to.strip().lower()

    try:
        if m := _QUOTE_RE.match(envelope_to):
            result = _log_quote(conn, brain, sender, m.group(1), msg, from_addr)
        elif m := _OUTCOME_RE.match(envelope_to):
            result = _owner_outcome(conn, sender, m.group(1).lower(), int(m.group(2)), from_addr)
        elif m := _REPLY_RE.match(envelope_to):
            result = _customer_reply(conn, brain, sender, int(m.group(1)), msg, from_addr)
        else:
            result = {"status": "ignored", "reason": "unknown recipient"}
    except KeyError as ex:
        # Unknown or paused client/contact: accept the mail (no endless retries), do nothing.
        conn.rollback()
        return {"status": "ignored", "reason": f"not found or inactive: {ex}"}
    conn.commit()           # alerts written after the engine's own commits must be saved too
    return result


def sender_verification_failed(msg: EmailMessage) -> bool:
    """True when the receiving mail server reports that the From address did not pass SPF/DKIM/DMARC.

    The From header can be forged; we never log quotes (and so never email customers) on a forged sender.
    No Authentication-Results header at all = cannot tell = allowed (see docs/SETUP.md).
    """
    results = " ".join(str(h) for h in msg.get_all("Authentication-Results", [])).lower()
    return bool(re.search(r"\bdmarc=fail\b", results)) or (
        bool(re.search(r"\bspf=(fail|softfail)\b", results)) and not re.search(r"\bdkim=pass\b", results))


def _log_quote(conn, brain, sender, client_id, msg, from_addr) -> dict:
    try:
        profile = engine.load_client(conn, client_id)
    except KeyError:
        return {"status": "ignored", "reason": "unknown client"}
    if not profile.may_log_quotes(from_addr):
        # Anyone can send mail to this address: never message strangers based on it.
        return {"status": "rejected", "reason": "sender not allowed to log quotes"}
    if sender_verification_failed(msg):
        return {"status": "rejected", "reason": "sender address failed verification (possible forgery)"}

    # The customer is whoever the contractor wrote to (To/Cc), excluding our own addresses.
    recipients = [a.lower() for _, a in getaddresses(msg.get_all("To", []) + msg.get_all("Cc", [])) if a]
    customers = [a for a in recipients if not _QUOTE_RE.match(a) and not profile.may_log_quotes(a)]
    if not customers:
        engine.alert(conn, sender, profile, "Offerte niet gelogd",
                     f"Ik vond geen klantadres in de mail '{msg.get('Subject', '')}'. "
                     "Zet de klant in 'Aan' en offerte+…@ in BCC.")
        return {"status": "rejected", "reason": "no customer address"}

    try:
        ex = brain.extract_quote(profile, str(msg.get("Subject", "")), _body_text(msg), _pdfs(msg))
    except Exception as e:  # AI unavailable: tell the owner instead of silently dropping the quote
        print(f"[ai-error] extract_quote: {type(e).__name__}: {e}", flush=True)
        engine.alert(conn, sender, profile, "Offerte niet automatisch gelogd",
                     f"De offerte '{msg.get('Subject', '')}' aan {customers[0]} kon nu niet gelezen worden "
                     "(technische storing). Stuur ze later opnieuw in BCC.")
        return {"status": "error", "reason": "could not read quote"}
    if not ex.is_quote:
        return {"status": "ignored", "reason": "not a quote"}
    try:
        sent_at = parsedate_to_datetime(msg["Date"]).isoformat() if msg.get("Date") else None
    except (TypeError, ValueError):
        sent_at = None
    name = ex.customer_name or parseaddr(str(msg.get("To", "")))[0] or customers[0]
    contact_id = engine.register_quote(conn, client_id, {
        "name": name, "email": customers[0], "phone": ex.customer_phone,
        "reference": ex.reference, "value": ex.value_eur, "description": ex.description,
        "sent_at": sent_at, "channel": "email",
    })
    engine.alert(conn, sender, profile, f"Offerte gelogd: {name}",
                 f"{ex.description} | {engine.eur(ex.value_eur)} | ref {ex.reference or '-'}\n"
                 "Opvolging start automatisch. Klopt er iets niet? Antwoord op deze mail."
                 + (outcome_links(contact_id, os.environ["REPLY_DOMAIN"]) if os.environ.get("REPLY_DOMAIN") else ""),
                 contact_id)
    return {"status": "quote_logged", "contact_id": contact_id}


def _customer_reply(conn, brain, sender, contact_id, msg, from_addr) -> dict:
    try:
        contact = db.get_contact(conn, contact_id)
    except KeyError:
        return {"status": "ignored", "reason": "unknown contact"}
    body = strip_quoted(_body_text(msg)) or "(lege reactie)"
    if (contact["email"] or "").lower() != from_addr:
        # Different sender (forward, spoofing, colleague): let a human decide.
        profile = engine.load_client(conn, contact["client_id"])
        engine.alert(conn, sender, profile, f"Reactie van onbekend adres over {contact['name']}",
                     f"Van: {from_addr}\n\n{body}", contact_id, _attachments(msg))
        conn.commit()
        return {"status": "forwarded_to_owner", "contact_id": contact_id}
    files = _attachments(msg)
    if files:
        body += "\n\n[Bijlage(n): " + ", ".join(f[0] for f in files) + " — doorgestuurd naar de eigenaar]"
    engine.handle_inbound(conn, brain, sender, contact_id, body)
    if files:
        profile = engine.load_client(conn, contact["client_id"])
        engine.alert(conn, sender, profile, f"Bijlage van {contact['name']}",
                     f"{contact['name']} stuurde {len(files)} bijlage(n) mee in een antwoord. Zie bijlage.",
                     contact_id, files)
        conn.commit()
    return {"status": "reply_handled", "contact_id": contact_id}


def _owner_outcome(conn, sender, outcome, contact_id, from_addr) -> dict:
    """Owner clicked a 'gewonnen'/'verloren' mailto link in a notification."""
    try:
        contact = db.get_contact(conn, contact_id)
    except KeyError:
        return {"status": "ignored", "reason": "unknown contact"}
    profile = engine.load_client(conn, contact["client_id"])
    if not profile.may_log_quotes(from_addr):
        return {"status": "rejected", "reason": "sender not allowed"}
    engine.mark_outcome(conn, contact_id, outcome)
    word = "gewonnen" if outcome == "won" else "verloren"
    engine.alert(conn, sender, profile, f"Genoteerd: {contact['name']} = {word}",
                 "Opvolging voor deze klant is gestopt.", contact_id)
    return {"status": f"marked_{outcome}", "contact_id": contact_id}


def outcome_links(contact_id: int, domain: str) -> str:
    """Footer for owner notifications: one click marks the outcome."""
    return (f"\n\nGetekend? mailto:won+{contact_id}@{domain}?subject=gewonnen"
            f"\nVerloren? mailto:lost+{contact_id}@{domain}?subject=verloren")
