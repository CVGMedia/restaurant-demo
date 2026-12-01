"""Mystery-shopper speed test: how fast do prospects answer a website enquiry?

The result is your strongest cold-email opener ("I asked you a question on Tuesday evening, the answer
came Thursday") and gives you market statistics for content and calls.

Works on the same prospects CSV as growth/prospects.py (columns test_submitted_at, test_replied_at).

  python growth/speedtest.py start   prospects.csv "Voorbeeld Dakwerken"     # you just submitted their form
  python growth/speedtest.py replied prospects.csv "Voorbeeld Dakwerken"     # mark a phone/manual reply
  python growth/speedtest.py check   prospects.csv                           # find replies in your mailbox (IMAP)
  python growth/speedtest.py summary prospects.csv

check: set IMAP_HOST, IMAP_USER, IMAP_PASS for the mailbox you used in the enquiries. A message counts
as a reply when it arrives after submission and its sender domain matches the prospect's email or
website domain.

Be fair: ask a genuine, simple question under your own name. Don't book fake appointments or waste their time.
"""
from __future__ import annotations

import argparse
import csv
import email
import imaplib
import os
import statistics
import sys
from datetime import datetime, timedelta, timezone
from email.utils import parseaddr, parsedate_to_datetime
from urllib.parse import urlparse

FIELDS = ("test_submitted_at", "test_replied_at")


def now_iso() -> str:
    return datetime.now(timezone.utc).isoformat(timespec="seconds")


def _dt(s: str) -> datetime | None:
    if not s:
        return None
    d = datetime.fromisoformat(s)
    return d if d.tzinfo else d.replace(tzinfo=timezone.utc)


def domain_of(row: dict) -> set[str]:
    out = set()
    if "@" in row.get("email", ""):
        out.add(row["email"].split("@", 1)[1].lower())
    site = row.get("website", "")
    if site:
        host = urlparse(site if "//" in site else f"//{site}").hostname or ""
        out.add(host.lower().removeprefix("www."))
    return {d for d in out if d}


def hours(row: dict) -> float | None:
    a, b = _dt(row.get("test_submitted_at", "")), _dt(row.get("test_replied_at", ""))
    return (b - a).total_seconds() / 3600 if a and b else None


def match_replies(rows: list[dict], messages: list[tuple[str, datetime]]) -> int:
    """messages: (from_address, received_at). Fills test_replied_at with the earliest match. Returns matches."""
    found = 0
    for row in rows:
        sub = _dt(row.get("test_submitted_at", ""))
        if not sub or row.get("test_replied_at"):
            continue
        domains = domain_of(row)
        hits = [t for addr, t in messages
                if t > sub and addr.rsplit("@", 1)[-1].lower().removeprefix("www.") in domains]
        if hits:
            row["test_replied_at"] = min(hits).isoformat(timespec="seconds")
            found += 1
    return found


def fetch_messages(since: datetime) -> list[tuple[str, datetime]]:
    box = imaplib.IMAP4_SSL(os.environ["IMAP_HOST"])
    box.login(os.environ["IMAP_USER"], os.environ["IMAP_PASS"])
    box.select("INBOX", readonly=True)
    _, ids = box.search(None, "SINCE", since.strftime("%d-%b-%Y"))
    out = []
    for i in ids[0].split():
        _, data = box.fetch(i, "(BODY.PEEK[HEADER.FIELDS (FROM DATE)])")
        msg = email.message_from_bytes(data[0][1])
        try:
            when = parsedate_to_datetime(msg["Date"])
        except (TypeError, ValueError):
            continue
        out.append((parseaddr(msg["From"])[1], when if when.tzinfo else when.replace(tzinfo=timezone.utc)))
    box.logout()
    return out


def summary(rows: list[dict], now: datetime | None = None) -> dict:
    now = now or datetime.now(timezone.utc)
    tested = [r for r in rows if r.get("test_submitted_at")]
    done = [r for r in tested if now - _dt(r["test_submitted_at"]) >= timedelta(hours=48) or r.get("test_replied_at")]
    hs = [h for r in done if (h := hours(r)) is not None]
    no_reply_48h = [r for r in done if hours(r) is None or hours(r) > 48]
    return {
        "tested": len(tested),
        "measurable": len(done),
        "median_hours": round(statistics.median(hs), 1) if hs else None,
        "replied_within_1h_pct": round(100 * sum(h <= 1 for h in hs) / len(done)) if done else None,
        "no_reply_within_48h_pct": round(100 * len(no_reply_48h) / len(done)) if done else None,
    }


def load(path):
    with open(path, newline="", encoding="utf-8") as f:
        rows = list(csv.DictReader(f))
    for row in rows:
        for k in FIELDS:
            row.setdefault(k, "")
    return rows


def save(path, rows):
    fields = list(rows[0].keys())
    with open(path, "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=fields)
        w.writeheader()
        w.writerows(rows)


def find(rows, company):
    m = [r for r in rows if r.get("company", "").lower() == company.lower()]
    if not m:
        sys.exit(f"company not found: {company}")
    return m[0]


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("cmd", choices=["start", "replied", "check", "summary"])
    ap.add_argument("csv")
    ap.add_argument("company", nargs="?")
    ap.add_argument("--at", help="ISO time instead of now")
    a = ap.parse_args()
    rows = load(a.csv)
    if a.cmd in ("start", "replied"):
        if not a.company:
            sys.exit("company required")
        find(rows, a.company)[FIELDS[0] if a.cmd == "start" else FIELDS[1]] = a.at or now_iso()
        save(a.csv, rows)
    elif a.cmd == "check":
        pending = [_dt(r["test_submitted_at"]) for r in rows if r["test_submitted_at"] and not r["test_replied_at"]]
        if not pending:
            return print("nothing pending")
        n = match_replies(rows, fetch_messages(min(pending) - timedelta(days=1)))
        save(a.csv, rows)
        print(f"{n} new replies found")
    else:
        for k, v in summary(rows).items():
            print(f"{k}: {v}")


if __name__ == "__main__":
    main()
