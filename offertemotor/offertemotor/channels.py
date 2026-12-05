"""Outbound channels. Each sender has .send(contact_row, profile, body) and .notify_owner(profile, subject, body).

Inbound replies come back through the HTTP server (/webhook/reply), posted by your email
inbound-parse service or the WhatsApp webhook relay. See docs/SETUP.md.
"""
from __future__ import annotations

import json
import os
import smtplib
import urllib.request
from email.message import EmailMessage
from email.utils import formatdate, make_msgid

from .models import ClientProfile


class ConsoleSender:
    """Prints instead of sending. Default for demos and dry runs."""

    def __init__(self):
        self.sent: list[tuple[str, str]] = []

    def send(self, contact, profile: ClientProfile, body: str, html: str | None = None) -> None:
        to = contact["email"] or contact["phone"] or "?"
        self.sent.append((to, body))
        print(f"\n--> [{contact['channel']}] to {to} ({profile.company})\n{body}\n")

    def notify_owner(self, profile: ClientProfile, subject: str, body: str, attachments=None) -> None:
        self.sent.append((profile.owner_email, f"{subject}\n{body}"))
        files = f" [+{len(attachments)} attachment(s)]" if attachments else ""
        print(f"\n!!! ALERT for {profile.owner_name} <{profile.owner_email}>: {subject}{files}\n{body}\n")


class LiveSender:
    """Email over SMTP plus WhatsApp Cloud API. Configure with environment variables:

    SMTP_HOST, SMTP_PORT (587), SMTP_USER, SMTP_PASS, SMTP_FROM,
    REPLY_DOMAIN       -> Reply-To becomes reply+<contact_id>@REPLY_DOMAIN so inbound parsing
                          knows which conversation a reply belongs to. Not set: replies go to the owner.
    WHATSAPP_TOKEN, WHATSAPP_PHONE_ID, WHATSAPP_API_VERSION (default v21.0)
    """

    def __init__(self):
        self.env = os.environ

    def send(self, contact, profile: ClientProfile, body: str, html: str | None = None) -> None:
        if contact["channel"] == "whatsapp":
            self._whatsapp(contact["phone"], body)
        else:
            what = "Uw offerte" if contact["kind"] == "quote" else "Uw aanvraag"
            self._email(contact["email"], f"{what} bij {profile.company}", body,
                        # With inbound email routing: replies come back to the app. Without: to the owner.
                        reply_to=(f"reply+{contact['id']}@{self.env['REPLY_DOMAIN']}"
                                  if self.env.get("REPLY_DOMAIN") else profile.owner_email),
                        from_name=profile.company, html=html)

    def notify_owner(self, profile: ClientProfile, subject: str, body: str, attachments=None) -> None:
        self._email(profile.owner_email, f"[OfferteMotor] {subject}", body, from_name="OfferteMotor",
                    attachments=attachments)

    def _email(self, to: str, subject: str, body: str, reply_to: str | None = None,
               from_name: str = "", attachments=None, html: str | None = None) -> None:
        msg = EmailMessage()
        msg["From"] = f"{from_name} <{self.env['SMTP_FROM']}>" if from_name else self.env["SMTP_FROM"]
        msg["To"] = to
        msg["Subject"] = subject
        msg["Date"] = formatdate(localtime=True)        # missing Date/Message-ID raise spam scores
        msg["Message-ID"] = make_msgid(domain=self.env["SMTP_FROM"].rpartition("@")[2] or None)
        if reply_to:
            msg["Reply-To"] = reply_to
        msg.set_content(body)
        if html:
            msg.add_alternative(html, subtype="html")   # designed version; plain text stays as fallback
        for filename, content_type, data in attachments or []:
            maintype, _, subtype = content_type.partition("/")
            msg.add_attachment(data, maintype=maintype or "application", subtype=subtype or "octet-stream",
                               filename=filename)
        port = int(self.env.get("SMTP_PORT", "587"))
        if port == 465:                                  # implicit TLS
            server = smtplib.SMTP_SSL(self.env["SMTP_HOST"], port, timeout=30)
        else:                                            # 587: STARTTLS
            server = smtplib.SMTP(self.env["SMTP_HOST"], port, timeout=30)
        with server as s:
            if port != 465:
                s.starttls()
            s.login(self.env["SMTP_USER"], self.env["SMTP_PASS"])
            s.send_message(msg)

    def _whatsapp(self, phone: str, body: str) -> None:
        # Free-form text only works inside WhatsApp's 24-hour customer-service window.
        # Follow-ups after that need a pre-approved template: see docs/SETUP.md.
        version = self.env.get("WHATSAPP_API_VERSION", "v21.0")
        url = f"https://graph.facebook.com/{version}/{self.env['WHATSAPP_PHONE_ID']}/messages"
        payload = {"messaging_product": "whatsapp", "to": phone.lstrip("+"),
                   "type": "text", "text": {"body": body}}
        req = urllib.request.Request(
            url, data=json.dumps(payload).encode(), method="POST",
            headers={"Authorization": f"Bearer {self.env['WHATSAPP_TOKEN']}",
                     "Content-Type": "application/json"},
        )
        with urllib.request.urlopen(req, timeout=20) as r:
            r.read()
