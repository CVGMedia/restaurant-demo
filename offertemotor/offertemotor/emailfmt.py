"""How customer messages look: a clean plain-text version and a matching HTML email.

The AI writes only the body (greeting + a few short paragraphs). Everything around it, the closing,
signature, call-to-action button and footer, is added here, so every message looks the same and
always says it comes from a digital assistant (AI Act transparency).
"""
from __future__ import annotations

import html
import re

from .models import ClientProfile

_CLOSING = r"(?:met\s+)?(?:vriendelijke|beste|hartelijke)\s+groet(?:en)?|groeten"
_URL = re.compile(r"https?://[^\s<>\"']+[^\s<>\"'.,;:!?)]")
FONT = "Arial,Helvetica,sans-serif"


def clean_body(profile: ClientProfile, body: str) -> str:
    """Remove a closing/signature the model may have written at the end (never real content)."""
    sig = re.escape(f"{profile.sender_name} van {profile.company}")
    tail = re.compile(rf"(?:[\s,.\-]*(?:{_CLOSING}|(?:de\s+)?{sig}))+[\s,.\-]*$", re.I)
    text = body.strip()
    stripped = tail.sub("", text)
    if stripped != text and stripped and stripped[-1] not in ".!?":
        stripped += "."
    return stripped or text


def _website_url(site: str) -> str:
    return site if site.startswith(("http://", "https://")) else f"https://{site}"


def _contact_parts(p: ClientProfile) -> list[str]:
    return [x for x in (f"namens {p.owner_name}" if p.owner_name else "", p.phone, p.website) if x]


def footer_text(p: ClientProfile) -> str:
    return (f"U ontvangt dit bericht omdat u contact opnam met {p.company}. "
            "Liever geen berichten meer? Antwoord dan 'stop'.")


def text_version(p: ClientProfile, body: str) -> str:
    lines = [body.strip(), ""]
    if p.booking_url and p.booking_url not in body:
        lines += [f"Plan zelf een moment voor uw {p.next_step}: {p.booking_url}", ""]
    lines += ["Met vriendelijke groeten,", "", p.signature()]
    contact = " · ".join(_contact_parts(p))
    if contact:
        lines.append(contact)
    lines += ["", "--", footer_text(p)]
    return "\n".join(lines)


def _brand(p: ClientProfile) -> str:
    return p.brand_color if re.fullmatch(r"#[0-9a-fA-F]{6}", p.brand_color or "") else "#111111"


def _paragraphs(body: str, brand: str) -> str:
    out = []
    for block in re.split(r"\n\s*\n", body.strip()):
        safe = html.escape(block.strip())
        safe = _URL.sub(lambda m: f'<a href="{m.group(0)}" style="color:{brand};">{m.group(0)}</a>', safe)
        out.append(f'<p style="margin:0 0 16px;">{safe.replace(chr(10), "<br>")}</p>')
    return "".join(out)


def html_version(p: ClientProfile, body: str) -> str:
    brand = _brand(p)
    e = html.escape
    first_lines = body.strip().split("\n", 1)
    preheader = (first_lines[1] if len(first_lines) > 1 else first_lines[0]).strip()[:110]
    header = (f'<img src="{e(p.logo_url)}" alt="{e(p.company)}" height="36" style="display:block;height:36px;border:0;">'
              if p.logo_url else e(p.company))
    cta = ""
    if p.booking_url:
        cta = (f'<tr><td style="padding:4px 32px 20px;"><a href="{e(p.booking_url)}" '
               f'style="display:inline-block;background:{brand};color:#ffffff;text-decoration:none;'
               f'font:600 15px/1 {FONT};padding:13px 20px;border-radius:8px;">Plan uw {e(p.next_step)}</a></td></tr>')
    contact = []
    if p.owner_name:
        contact.append(f"namens {e(p.owner_name)}")
    if p.phone:
        contact.append(f'<a href="tel:{e(re.sub(r"[^0-9+]", "", p.phone))}" style="color:#5c5c5a;text-decoration:none;">{e(p.phone)}</a>')
    if p.website:
        contact.append(f'<a href="{e(_website_url(p.website))}" style="color:#5c5c5a;">{e(p.website)}</a>')
    contact_html = f'<br><span style="font-size:14px;color:#5c5c5a;">{" &middot; ".join(contact)}</span>' if contact else ""
    return f"""<!doctype html>
<html lang="nl"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1">
<meta name="color-scheme" content="light"><title>{e(p.company)}</title></head>
<body style="margin:0;padding:0;background:#f5f1ec;">
<div style="display:none;max-height:0;overflow:hidden;opacity:0;">{e(preheader)}</div>
<table role="presentation" width="100%" cellpadding="0" cellspacing="0" style="background:#f5f1ec;">
<tr><td align="center" style="padding:24px 12px;">
<table role="presentation" width="100%" cellpadding="0" cellspacing="0" style="max-width:600px;background:#ffffff;border:1px solid #e6e1d9;border-radius:12px;">
<tr><td style="padding:20px 32px;border-bottom:3px solid {brand};font:600 18px/1.3 {FONT};color:#111111;">{header}</td></tr>
<tr><td style="padding:28px 32px 4px;font:16px/1.6 {FONT};color:#1f1f1f;">{_paragraphs(body, brand)}</td></tr>
{cta}
<tr><td style="padding:4px 32px 28px;font:16px/1.6 {FONT};color:#1f1f1f;">Met vriendelijke groeten,<br><br>
<strong>{e(p.signature())}</strong>{contact_html}</td></tr>
</table>
<table role="presentation" width="100%" cellpadding="0" cellspacing="0" style="max-width:600px;">
<tr><td style="padding:16px 32px;font:12px/1.5 {FONT};color:#8a8580;text-align:center;">{e(footer_text(p))}</td></tr>
</table>
</td></tr></table>
</body></html>"""


def render(p: ClientProfile, raw_body: str) -> tuple[str, str]:
    """(plain text, html) for a message body written by the assistant."""
    body = clean_body(p, raw_body)
    return text_version(p, body), html_version(p, body)
