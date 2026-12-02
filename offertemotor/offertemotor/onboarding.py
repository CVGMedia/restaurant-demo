"""Draft a client profile from the contractor's website, so onboarding is a 30-minute review, not a blank page.

python -m offertemotor draft-profile <client_id> <owner_email> <url> [<url> ...]  > clients/<client_id>.json

The draft is a starting point: go through every field with the client on the onboarding call
and have them approve it (docs/LEGAL.md). Prices and lead times especially must come from them.
"""
from __future__ import annotations

import html
import re
import urllib.request

from pydantic import BaseModel, Field

from .ai import MODEL, RefusedError
from .models import ClientProfile


class FaqItem(BaseModel):
    question: str
    answer: str


class ProfileDraft(BaseModel):
    company: str
    trade: str = Field(description="Short description of what they do, Dutch.")
    region: str = Field(description="Area they serve, as stated on the site, or ''.")
    language: str = Field(description="'nl-BE' for Belgian companies, 'nl-NL' for Dutch ones.")
    owner_name: str = Field(description="First name of owner/manager if stated, else ''.")
    services: list[str]
    price_guidance: str = Field(description="Only prices literally stated on the site, else ''.")
    not_served: list[str] = Field(description="Only exclusions literally stated on the site.")
    faq: list[FaqItem] = Field(description="Up to 8 Q&As answerable from the site text only.")
    open_questions: list[str] = Field(description="What to ask the owner on the onboarding call.")


def fetch_text(url: str, limit: int = 40_000) -> str:
    url = url.strip()
    if not url.lower().startswith(("http://", "https://")):
        url = "https://" + url                      # people type www.bedrijf.be
    req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0 (compatible; profile-drafter)"})
    with urllib.request.urlopen(req, timeout=20) as r:
        raw = r.read(2_000_000).decode(r.headers.get_content_charset() or "utf-8", errors="replace")
    raw = re.sub(r"(?is)<(script|style|noscript|svg)[^>]*>.*?</\1>", " ", raw)
    text = html.unescape(re.sub(r"<[^>]+>", " ", raw))
    return re.sub(r"\s+", " ", text).strip()[:limit]


def draft_profile(client_id: str, owner_email: str, pages: dict[str, str], client=None) -> tuple[ClientProfile, list[str]]:
    import anthropic

    client = client or anthropic.Anthropic(timeout=120.0, max_retries=2)
    site = "\n\n".join(f"=== {url} ===\n{text}" for url, text in pages.items())
    resp = client.beta.messages.parse(
        model=MODEL,
        max_tokens=8000,
        betas=["server-side-fallback-2026-07-01"],
        fallbacks="default",
        output_config={"effort": "medium"},
        system=("Je stelt een bedrijfsprofiel op voor een digitale assistent die namens een aannemer met klanten "
                "praat. Gebruik uitsluitend wat letterlijk op de website staat; laat een veld leeg als het er niet "
                "staat en zet het dan bij open_questions. Verzin nooit prijzen, termijnen of garanties."),
        messages=[{"role": "user", "content": f"Websitetekst:\n{site}"}],
        output_format=ProfileDraft,
    )
    if resp.stop_reason == "refusal" or resp.parsed_output is None:
        raise RefusedError(f"no draft (stop_reason={resp.stop_reason})")
    d = resp.parsed_output
    profile = ClientProfile(
        id=client_id, company=d.company, trade=d.trade, region=d.region or "TODO",
        language="nl-NL" if d.language == "nl-NL" else "nl-BE",
        owner_name=d.owner_name or "TODO", owner_email=owner_email,
        services=d.services, price_guidance=d.price_guidance, not_served=d.not_served,
        faq={f.question: f.answer for f in d.faq},
    )
    return profile, d.open_questions
