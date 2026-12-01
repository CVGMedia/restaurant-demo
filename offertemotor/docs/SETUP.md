# Setup: from zero to the first live client

## 1. Local check (5 minutes)
```bash
pip install -r requirements.txt
python -m offertemotor demo                 # offline walkthrough, no API key needed
python -m unittest discover -s tests        # all tests must pass
```

## 2. Server (one evening)
1. Rent a small EU VPS (Ubuntu). Install Python 3.11+ and Caddy (automatic HTTPS).
2. Copy this folder, run `pip install -r requirements.txt`.
3. Environment variables (in a systemd unit or `.env`, never in git):
   - `ANTHROPIC_API_KEY` (from the Claude Console; set a monthly spend limit there)
   - `OFFERTEMOTOR_DB=/var/lib/offertemotor/db.sqlite3`
   - `SMTP_HOST, SMTP_PORT, SMTP_USER, SMTP_PASS, SMTP_FROM`: transactional email from your
     *main* domain (not the cold-email domains)
   - `REPLY_DOMAIN`: domain whose inbound mail is forwarded to the reply webhook (step 4)
4. Run `python -m offertemotor serve --live --port 8080` as a systemd service, with Caddy proxying
   `https://app.<yourdomain>` → `localhost:8080`.
5. Cron, every 15 minutes: `python -m offertemotor tick --live`.
6. Daily backup of the SQLite file to another location.

## 3. Add a client (onboarding call, ~1.5h)
1. Copy `examples/client.json`, fill in their services, price guidance, region and FAQ. (Tip: let Claude
   draft it from their website, then go through it with them on the call.) Have them approve it.
2. `python -m offertemotor add-client clients/<id>.json` gives you their API token.
3. Connect their website form to `POST /webhook/lead/<id>` with header `X-Api-Token`.
   Most form builders and WordPress plugins (e.g. via Zapier/Make free tier, or a webhook add-on) can do this.
4. Quotes: until BCC logging is built, they log quotes via a simple form that posts to `/webhook/quote/<id>`.
5. Test live together: submit their form from your phone and watch the reply arrive.

## 4. Inbound replies
Replies to emails go to `reply+<contact_id>@REPLY_DOMAIN`. Route that domain's mail (Cloudflare
Email Routing + an Email Worker, or Postmark/Mailgun inbound) to
`POST /webhook/reply/<client_id>` with `{"contact_id": <id>, "body": "<plain text>"}`.
Strip quoted history before posting.

## 5. WhatsApp (optional, after first clients)
Meta WhatsApp Business Cloud API: create the app, a phone number per client (or per brand), set
`WHATSAPP_TOKEN` / `WHATSAPP_PHONE_ID`. Submit follow-up templates for approval. Until then, keep the
follow-ups on email. The WhatsApp sender code is written against the Cloud API but **has not been run against
Meta yet**. Test with your own number first.

## Status of the code
- Tested: lead handling, quote cadence, quiet hours, reply handling, handoffs, refusals, reports, webhook
  auth, and the exact Claude request (validated against the real SDK with a local stub).
- **Not yet run against the live services:** the Claude API (no key was available while building), SMTP and WhatsApp.
  Your first live step: set the key, run `serve` (without `--live`, so messages are printed rather than sent) and
  post a test lead with curl.
