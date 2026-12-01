"""Turn a prospect list into personalised cold emails, ready to import into your sending tool.

Input CSV columns (export from Google Maps scraper / KBO / your own list):
  company, contact_first_name, email, city, trade, website, google_rating, google_reviews,
  test_submitted_at, test_replied_at        <- your "mystery shopper" speed test (ISO times, optional)

Output CSV adds: hours_to_reply, subject, email_1, email_2, email_3  (Dutch, short, plain text)

Usage:
  python growth/prospects.py prospects.csv out.csv            # uses Claude
  python growth/prospects.py prospects.csv out.csv --dry-run  # no API calls, shows the inputs

Only email generic business addresses (info@, offerte@...) unless you have consent; see docs/LEGAL.md.
"""
from __future__ import annotations

import argparse
import csv
import sys
from datetime import datetime

from pydantic import BaseModel, Field

MODEL = "claude-opus-5-5"

SYSTEM = """Je schrijft koude B2B-mails in het Nederlands (Vlaams voor Belgische bedrijven, Nederlands
voor Nederlandse) namens de oprichter van OfferteMotor. OfferteMotor beantwoordt nieuwe aanvragen van
aannemers binnen 1 minuut en volgt verstuurde offertes automatisch op, zodat meer offertes getekend worden.
Aanbod: 30 dagen proberen; geen extra getekende offertes = niets betalen.

Regels: max. 90 woorden per mail, geen emoji's, geen hype, geen opsommingen, één vraag als
call-to-action (bijv. "Zal ik u 2 minuten tonen hoe dat er voor <bedrijf> uitziet?").
Gebruik alleen feiten uit de gegevens; verzin geen cijfers over het bedrijf. Als er een snelheidstest
is (hours_to_reply), open dan met dat feit, neutraal en zonder verwijt.
Mail 2 (3 dagen later) brengt één nieuw inzicht; mail 3 (7 dagen later) is een korte, beleefde afsluiter.
Sluit elke mail af met: "Wilt u geen mails meer? Antwoord gewoon 'stop'." """


class Sequence(BaseModel):
    subject: str = Field(description="Max 6 words, lowercase, no clickbait.")
    email_1: str
    email_2: str
    email_3: str


def hours_between(a: str, b: str) -> str:
    try:
        return f"{(datetime.fromisoformat(b) - datetime.fromisoformat(a)).total_seconds() / 3600:.0f}"
    except (TypeError, ValueError):
        return ""


def write_sequence(client, row: dict) -> Sequence:
    facts = "\n".join(f"{k}: {v}" for k, v in row.items() if v)
    resp = client.beta.messages.parse(
        model=MODEL,
        max_tokens=4000,
        betas=["server-side-fallback-2026-07-01"],
        fallbacks="default",
        output_config={"effort": "low"},
        system=[{"type": "text", "text": SYSTEM, "cache_control": {"type": "ephemeral"}}],
        messages=[{"role": "user", "content": f"Gegevens van de prospect:\n{facts}"}],
        output_format=Sequence,
    )
    if resp.stop_reason == "refusal" or resp.parsed_output is None:
        raise RuntimeError(f"no output for {row.get('company')}")
    return resp.parsed_output


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("input"); ap.add_argument("output"); ap.add_argument("--dry-run", action="store_true")
    args = ap.parse_args()

    with open(args.input, newline="", encoding="utf-8") as f:
        rows = list(csv.DictReader(f))
    client = None
    if not args.dry_run:
        import anthropic
        client = anthropic.Anthropic()

    fields = list(rows[0].keys()) + ["hours_to_reply", "subject", "email_1", "email_2", "email_3"] if rows else []
    with open(args.output, "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=fields)
        w.writeheader()
        for i, row in enumerate(rows, 1):
            row["hours_to_reply"] = hours_between(row.get("test_submitted_at", ""), row.get("test_replied_at", ""))
            if args.dry_run:
                print(f"[dry-run] {row.get('company')}: {row['hours_to_reply'] or '-'} h to reply")
            else:
                try:
                    row.update(write_sequence(client, row).model_dump())
                except Exception as e:  # keep going; one bad row must not stop a 500-row batch
                    print(f"skip {row.get('company')}: {e}", file=sys.stderr)
                    continue
                print(f"{i}/{len(rows)} {row.get('company')}")
            w.writerow(row)


if __name__ == "__main__":
    main()
