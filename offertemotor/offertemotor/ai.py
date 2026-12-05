"""All Claude calls live here. Swap ClaudeBrain for FakeBrain in tests and dry runs."""
from __future__ import annotations

import base64
import json
import re
from typing import Protocol, TypeVar

from pydantic import BaseModel

from .models import ClientProfile, FollowUp, InboundAnalysis, LeadReply, QuoteExtract

MODEL = "claude-opus-5-5"
T = TypeVar("T", bound=BaseModel)


class Brain(Protocol):
    def lead_reply(self, client: ClientProfile, lead: dict, history: list[dict]) -> LeadReply: ...
    def analyze_inbound(self, client: ClientProfile, quote: dict, history: list[dict]) -> InboundAnalysis: ...
    def followup(self, client: ClientProfile, quote: dict, step: int, history: list[dict]) -> FollowUp: ...
    def extract_quote(self, client: ClientProfile, subject: str, text: str, pdfs: list[bytes]) -> QuoteExtract: ...


def system_prompt(c: ClientProfile) -> str:
    country = "Belgisch-Nederlands (Vlaams, 'u')" if c.language == "nl-BE" else "Nederlands (Nederland, 'u')"
    faq = "\n".join(f"- V: {q}\n  A: {a}" for q, a in c.faq.items()) or "- (geen)"
    return f"""Je bent de {c.sender_name} van {c.company}, een bedrijf in {c.trade} in {c.region}.
Je schrijft namens het bedrijf met klanten die een aanvraag deden of een offerte kregen.

Doel: snel en behulpzaam antwoorden, de vraag begrijpen, en goede klanten naar een {c.next_step} of
akkoord brengen. Een klant die niet past, help je vriendelijk verder zonder te pushen.

Feiten waar je op mag steunen (verzin niets daarbuiten):
- Diensten: {", ".join(c.services) or c.trade}
- Prijsindicatie die je mag geven: {c.price_guidance or f"geen; zeg dat de eigenaar dit na een {c.next_step} bevestigt"}
- Doen we niet: {", ".join(c.not_served) or "(niets opgegeven)"}
- Afspraak inplannen: {c.booking_url or "stel voor dat de eigenaar belt om een moment te kiezen"}
- Eigenaar: {c.owner_name}
- Veelgestelde vragen:
{faq}

Stijl: {country}; {c.tone}. Schrijf zoals een ervaren, warme medewerker van het bedrijf die de klant
echt verder helpt: concreet en natuurlijk, geen holle complimenten, geen herhaling van wat de klant zelf
al schreef, geen emoji's en geen opsommingstekens.
Opbouw van elk bericht:
- een aanspreking op een eigen regel: "Beste <voornaam>," (of "Goeiedag," als je de naam niet kent);
- daarna 2 à 3 korte alinea's, gescheiden door een lege regel (samen max. ~110 woorden);
- eindig met één duidelijke volgende stap.
Zet er GEEN afsluitgroet of ondertekening onder: het systeem voegt "Met vriendelijke groeten" en de
handtekening ("{c.signature()}") zelf toe, zodat de klant weet dat dit een digitale assistent is.

Geef het over aan een mens (handoff_human / escalate) bij: klachten, juridische of
garantievragen, kortingen of prijsonderhandeling, akkoord op een offerte, of als je het antwoord
niet zeker weet. Beloof nooit prijzen, data of voorwaarden die hierboven niet staan."""


def _render_history(history: list[dict]) -> str:
    if not history:
        return "(nog geen berichten)"
    label = {"in": "KLANT", "out": "WIJ", "note": "NOTITIE"}
    return "\n".join(f"[{h['created_at']}] {label[h['direction']]}: {h['body']}" for h in history)


class RefusedError(RuntimeError):
    """Claude declined; the caller should hand the contact to a human."""


class ClaudeBrain:
    def __init__(self, client=None, effort: str = "low"):
        import anthropic  # imported lazily so tests run without the SDK

        # 60 s per attempt: a slow API call must not freeze the server (callers handle the error).
        self._client = client or anthropic.Anthropic(timeout=60.0, max_retries=2)
        self._effort = effort

    def _ask(self, profile: ClientProfile, task, schema: type[T]) -> T:
        response = self._client.beta.messages.parse(
            model=MODEL,
            max_tokens=4000,
            betas=["server-side-fallback-2026-07-01"],
            fallbacks="default",                 # a refused request is retried on a fallback model
            output_config={"effort": self._effort},
            # The system prompt is identical for every call of one client -> cache it.
            system=[{"type": "text", "text": system_prompt(profile),
                     "cache_control": {"type": "ephemeral"}}],
            messages=[{"role": "user", "content": task}],
            output_format=schema,
        )
        if response.stop_reason == "refusal" or response.parsed_output is None:
            raise RefusedError(f"no usable output (stop_reason={response.stop_reason})")
        return response.parsed_output

    def lead_reply(self, client, lead, history):
        task = (
            "Nieuwe of lopende aanvraag. Gegevens uit het formulier:\n"
            f"{json.dumps(lead, ensure_ascii=False, indent=2)}\n\nGesprek tot nu:\n{_render_history(history)}\n\n"
            "Schrijf het volgende bericht aan de klant en kwalificeer de aanvraag. Als er info ontbreekt "
            f"om een {client.next_step} zinvol te maken ({client.missing_info}), vraag dan naar het "
            f"belangrijkste ontbrekende punt. Is alles duidelijk en past de klant, stel dan een {client.next_step} voor."
        )
        out = self._ask(client, task, LeadReply)
        out.lead_score = max(1, min(5, out.lead_score))
        return out

    def analyze_inbound(self, client, quote, history):
        task = (
            f"Offerte-gegevens:\n{json.dumps(quote, ensure_ascii=False, indent=2)}\n\n"
            f"Gesprek:\n{_render_history(history)}\n\n"
            "De klant heeft net geantwoord (laatste KLANT-bericht). Bepaal de intentie. Schrijf een antwoord "
            "als je dat veilig kan; zet escalate=true als de eigenaar zelf moet reageren."
        )
        return self._ask(client, task, InboundAnalysis)

    def followup(self, client, quote, step, history):
        task = (
            f"Offerte-gegevens:\n{json.dumps(quote, ensure_ascii=False, indent=2)}\n\n"
            f"Gesprek:\n{_render_history(history)}\n\n"
            f"De klant reageerde nog niet. Schrijf opvolgbericht nummer {step + 1} van "
            f"{len(client.followup_days)}. Elk bericht brengt iets nieuws (een vraag over twijfels, "
            "een nuttig weetje over de klus, planning/beschikbaarheid, of een korte laatste check). "
            "Het laatste bericht sluit vriendelijk af en laat de deur open. Nooit drammerig."
        )
        return self._ask(client, task, FollowUp)

    def extract_quote(self, client, subject, text, pdfs):
        content = [
            {"type": "document",
             "source": {"type": "base64", "media_type": "application/pdf",
                        "data": base64.standard_b64encode(pdf).decode("ascii")}}
            for pdf in pdfs[:3]
        ]
        content.append({"type": "text", "text": (
            "De aannemer zette ons in BCC van deze e-mail aan een klant. Haal de offertegegevens eruit "
            "(uit de mail en eventuele PDF). Is het geen offerte (bv. factuur, planning, gewone mail), "
            f"zet dan is_quote=false.\n\nOnderwerp: {subject}\n\nTekst:\n{text[:20000]}")})
        return self._ask(client, content, QuoteExtract)


class FakeBrain:
    """Deterministic stand-in: used by tests and `python -m offertemotor demo`."""

    def lead_reply(self, client, lead, history):
        has_postcode = bool(lead.get("postcode"))
        return LeadReply(
            message=(f"Dag {lead.get('name', '')}, bedankt voor uw aanvraag bij {client.company}. "
                     + (f"Plan hier een plaatsbezoek: {client.booking_url}" if has_postcode
                        else "Mag ik uw postcode, zodat we kunnen kijken wanneer we langskomen?")
                     + f"\n{client.sender_name} van {client.company}"),
            job_type=lead.get("message", "onbekend")[:60], postcode=lead.get("postcode", ""),
            timeline="onbekend", budget_signal="onbekend", lead_score=4 if has_postcode else 3,
            next_action="book_visit" if has_postcode else "ask_question",
            reason="fake brain",
        )

    def analyze_inbound(self, client, quote, history):
        last = next((h["body"] for h in reversed(history) if h["direction"] == "in"), "").lower()
        if "akkoord" in last or "ga ervoor" in last:
            return InboundAnalysis(intent="accepts_quote", message="", escalate=True, summary="Klant gaat akkoord.")
        if "stop" in last or "uitschrijven" in last:
            return InboundAnalysis(intent="unsubscribe", message="", escalate=False, summary="Wil geen berichten meer.")
        return InboundAnalysis(intent="question", message="Goede vraag, ik laat de eigenaar u bellen.",
                               escalate=True, summary="Klant heeft een vraag.")

    def followup(self, client, quote, step, history):
        return FollowUp(message=f"Opvolging {step + 1} voor offerte {quote.get('reference', '')} — "
                                f"heeft u nog vragen?\n{client.sender_name} van {client.company}")

    def extract_quote(self, client, subject, text, pdfs):
        blob = f"{subject}\n{text}".lower()
        amount = re.search(r"(?:€|eur)\s*([\d.]+(?:,\d{2})?)", blob)
        value = float(amount.group(1).replace(".", "").replace(",", ".")) if amount else 0.0
        ref = re.search(r"(off[-\w]+)", blob)
        return QuoteExtract(is_quote="offerte" in blob, customer_name="", customer_phone="",
                            reference=ref.group(1).upper() if ref else "", value_eur=value,
                            description=subject)
