# Setup: from zero to the first live client

## 1. Local check (5 minutes)
```bash
pip install -r requirements.txt
python -m offertemotor demo                 # offline walkthrough, no API key needed
python -m unittest discover -s tests        # all tests must pass
```

## 2. Server (one evening). Ready-made files are in `deploy/`
`deploy/offertemotor.service` (systemd), `deploy/Caddyfile` (HTTPS), `deploy/crontab` (follow-ups every
15 min, monthly reports, nightly backup), `deploy/offertemotor.env.example` (all settings).

1. Rent a small EU VPS (Ubuntu). Install Python 3.11+ and Caddy (automatic HTTPS).
2. Copy this folder, run `pip install -r requirements.txt`.
3. Environment variables (in a systemd unit or `.env`, never in git):
   - `ANTHROPIC_API_KEY` (from the Claude Console; set a monthly spend limit there)
   - `OFFERTEMOTOR_DB=/var/lib/offertemotor/db.sqlite3`
   - `SMTP_HOST, SMTP_PORT, SMTP_USER, SMTP_PASS, SMTP_FROM`: transactional email from your
     *main* domain (not the cold-email domains)
   - `REPLY_DOMAIN`: domain whose inbound mail is forwarded to the reply webhook (step 4)
   - `ADMIN_PASSWORD`: password for the dashboard at `https://app.<yourdomain>/admin`. Required on a
     server; without it the dashboard refuses every request that comes through Caddy.
   - `INBOUND_SECRET`, `PUBLIC_URL`, `DEMO_ENABLED`: see `deploy/offertemotor.env.example`
4. Run `python -m offertemotor serve --live --port 8080` as a systemd service, with Caddy proxying
   `https://app.<yourdomain>` → `localhost:8080`.
5. Cron, every 15 minutes: `python -m offertemotor tick --live`.
6. Daily backup of the SQLite file to another location.

## 3. Add a client (onboarding call, ~1.5h)
1. Before the call: `python -m offertemotor draft-profile <id> <owner_email> <their website URLs> > clients/<id>.json`.
   Claude drafts the profile from their site and prints the open questions to ask. Go through every field with
   them on the call (prices and lead times must come from them), and have them approve it.
2. `python -m offertemotor add-client clients/<id>.json` gives you their API token.
3. Connect their website form to `POST /webhook/lead/<id>` with header `X-Api-Token`.
   Most form builders and WordPress plugins (e.g. via Zapier/Make free tier, or a webhook add-on) can do this.
4. Quotes: the contractor adds `offerte+<id>@REPLY_DOMAIN` in BCC when sending a quote. Claude reads the
   mail and PDF and logs it, and the owner gets a confirmation. Only `owner_email` and `quote_senders`
   addresses can log quotes. Test this live on the call with a real quote.
5. Outcomes: every owner notification about a quote has "Getekend? / Verloren?" mail links. One click
   records the outcome, which feeds the monthly ROI report (sent automatically on the 1st).
6. Test live together: submit their form from your phone and watch the reply arrive.

## 4. Inbound email (quotes, replies, outcomes)
Put REPLY_DOMAIN on Cloudflare (free), enable Email Routing with a catch-all rule to the Worker in
`deploy/email-worker.js`, and set its `APP_URL` and `INBOUND_SECRET`. All mail then flows to
`POST /inbound/email`:
- `offerte+<client_id>@`: BCC'd quotes get logged
- `reply+<contact_id>@`: customer replies (quoted history stripped) continue the conversation; replies
  from an unexpected address go to the owner instead
- `won+<id>@` / `lost+<id>@`: the owner's one-click outcome links

Set up SPF/DKIM for the SMTP sender domain so messages land in the inbox.

## 5. Live demo for sales calls
Set `DEMO_ENABLED=1`. Before a call, create a demo profile from the prospect's website (`id` must start with `demo-`):
```bash
python -m offertemotor draft-profile demo-dakco you@yourdomain https://dakco.be > clients/demo-dakco.json
python -m offertemotor add-client clients/demo-dakco.json
```
On the call, share `https://app.<yourdomain>/demo/demo-dakco`. The prospect types a question as if they were
their own customer and sees their company's reply plus the owner alert. Nothing is sent, demo contacts are never
followed up, and it is rate-limited (6/hour per IP, 100/day) because each request is a Claude call.

## 6. WhatsApp (optional, after first clients)
Meta WhatsApp Business Cloud API: create the app, a phone number per client (or per brand), set
`WHATSAPP_TOKEN` / `WHATSAPP_PHONE_ID`. Submit follow-up templates for approval. Until then, keep the
follow-ups on email. The WhatsApp sender code is written against the Cloud API but **has not been run against
Meta yet**. Test with your own number first.

## Status of the code
- Tested automatically (`python -m unittest discover -s tests`): lead handling, quote cadence, sending
  hours and time zones, replies, stop requests, handoffs, AI refusals and AI outages (a lead or reply is never
  lost), BCC quote parsing and forged-sender rejection, outcome links, reports, dashboard, demo page, webhook
  auth, website build.
- Run for real: the Claude API (local test round, December 2026).
- **Not yet run against the live services:** SMTP sending, WhatsApp and the Cloudflare Email Worker.
  Test them with your own address and number first.
