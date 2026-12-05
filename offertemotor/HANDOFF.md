# OfferteMotor: handoff (5 December 2026)

## 1. The goal

Build a business that makes **€30,000/month by 30 June 2027**, starting with €300/month and
~28 hours/week (4 evenings + 2 days), with delivery ~90% automated by AI.

The business: **OfferteMotor**, an AI assistant for contractors and installers in Flanders
(heat pumps, solar, roofing, renovation...). It answers every new website request within a minute and
follows up every sent quote (day 2, 5, 9, 16, 30) until the customer answers. Acceptances, price
questions and complaints go to the owner. A monthly report shows the euros signed after follow-up.

Offer: 30 days free (no extra signed quote = pay nothing), then €990 setup + €690/month, cancel monthly.
Plan: ~55 trial starts Dec–Jun → ~33 paying clients → ~€31k revenue in June 2027 (`docs/model.py`).
Slow-sales scenario: ~€17k. Biggest risk: not enough sales, not the product.

## 2. Where things stand

**Live and working**
- Website **https://offertemotor.com** (Netlify, HTTPS, domain at Combell). Demo form → email to
  cisvangestel@hotmail.com + webhook to the app.
- App **https://offertemotor-app.onrender.com** (Render, Starter plan, Frankfurt, 1 GB disk at `/data`,
  auto-deploys on every push to branch `claude/wizardly-hamilton-7lsjd5`).
  Dashboard at `/admin` (password = `ADMIN_PASSWORD` in Render). Built-in scheduler sends follow-ups
  every 15 min (Mon–Sat 08–20 Brussels) and monthly reports on the 1st.
- Email sending via **Resend** from `assistent@offertemotor.com` (domain verified; DKIM/SPF records at Combell).
- **OfferteMotor runs on its own website**: a form submission gets an AI reply in ~7 seconds (tested 3 Dec).
  Client profile `offertemotor` imported; profile updated with phone/website/brand colour on 5 Dec.
- Local copy on Cis's PC: `C:\Users\cisva\Documents\restaurant-demo\offertemotor`, with
  `start-offertemotor.bat` for the local dashboard (test mode).
- 77 automated tests pass (`python -m unittest discover -s tests`), lint clean.

**Waiting / not yet verified**
- New HTML email design (commit `c1a1238`) is deployed, but the **test with a real form submission
  has not been confirmed yet**.
- Old test conversations should be stopped in the dashboard ("Stop all messages").
- Test emails land in **Junk/Spam** (new domain). Mark as "not junk"; tighten DMARC
  (`_dmarc` at Combell: `p=none` → `p=quarantine`) after 2–3 weeks of sending.

**Business side: not started**
- No pilot contractors contacted yet. No paying clients. The list of 20 warm contacts is not made.
- Name check on boip.int (trademark register) not yet done. offertemotor.be/.nl are taken by others
  (parked / unused); offertemotor.com is owned (Combell, renews at €48.99/yr in Dec 2027).

**Accounts**: GitHub `CVGMedia` · Netlify · Render · Resend · Combell · Anthropic Console.
Secrets live only in Render env vars and the local `.env` (never in git).

## 3. Files involved

All under `offertemotor/` in repo `CVGMedia/restaurant-demo`, branch `claude/wizardly-hamilton-7lsjd5`.

| Path | What |
|---|---|
| `docs/PLAN.md` | Business plan, roadmap, checkpoints (31 Jan, 31 Mar, 15 May), risks |
| `docs/model.py` | Revenue model (scenarios) |
| `docs/MARKET.md` | Competitor research (NL crowded; Flanders has a gap) |
| `docs/OWN_WEBSITE.md` | How the app was put on Render + Resend + Netlify webhook |
| `docs/SETUP.md`, `docs/LEGAL.md` | Server setup, legal/GDPR checklist |
| `offertemotor/engine.py` | Core logic: leads, quotes, replies, stop handling, follow-ups |
| `offertemotor/ai.py` | Claude calls (`claude-opus-5-5`, structured outputs) and the system prompt |
| `offertemotor/emailfmt.py` | Email layout (HTML + plain text, signature, footer) |
| `offertemotor/server.py` | HTTP server, webhooks (`/webhook/form/<client>?token=`), scheduler |
| `offertemotor/admin.py` | Dashboard |
| `offertemotor/inbound.py` | Inbound email (BCC quotes, replies, won/lost links) |
| `offertemotor/channels.py` | SMTP and WhatsApp sending |
| `offertemotor/models.py`, `db.py`, `report.py`, `demo.py`, `onboarding.py` | Profile, SQLite, report, sales demo page, profile drafter |
| `examples/offertemotor.json` | OfferteMotor's own client profile |
| `Dockerfile`, `../render.yaml` | Hosting |
| `site/` | Website (`index.html`, `privacy.html`, `bedankt.html`); `details.json` + `python build.py` → `offertemotor-site.zip` for Netlify |
| `sales/PILOT_OUTREACH.md`, `sales/CALL_SCRIPT.md`, `sales/OFFER.md` | Sales scripts (Dutch) |
| `growth/prospects.py`, `growth/speedtest.py` | Cold-email writer, mystery-shopper speed test |
| `tests/` | 77 tests |

## 4. What changed (chronological)

1. Business chosen and planned; product built: lead replies, quote follow-up, reports, webhook server.
2. BCC quote logging, reply handling, won/lost links, onboarding drafter, deploy files, sales demo page, speed test.
3. Windows support (tzdata), local test script, then a **browser dashboard** + one-click start.
4. Test round with real Claude: 6 scenarios passed; fixes (send-time display, "Not a fit", euro notation,
   attachments to owner, stop alert).
5. Market research; name/domain checks; **offertemotor.com bought**; website rebuilt for conversion
   (ROI calculator, guarantee, FAQ, Netlify form, privacy page, self-hosted font).
6. Full code review (3 rounds, 26 fixes): UTC scheduling, stop detection for leads, leads never lost when
   the AI is down, Belgian amounts, forged-sender check, report counts wins by win date, email headers, etc.
7. Website live on Netlify + domain; build makes a Netlify-safe zip.
8. App live on Render + Resend; form webhook; built-in scheduler; profile import; https links;
   token rotation; tokens redacted from logs.
9. Professional HTML emails with signature, button and footer.

## 5. What failed + why

| What | Why | Status |
|---|---|---|
| Move code to its own repo `CVGMedia/offertemotor` | Attaching the new repo was blocked by the session's permission check | Repo exists, empty. Code still in `restaurant-demo` |
| Checking domains/competitor sites directly | This cloud session's network blocks most sites | Worked around via web search and Shopify domain tool |
| `python` on Windows opened the Store | Duplicate Python install manager + app aliases | Fixed via App execution aliases |
| `.venv\Scripts\activate` | PowerShell execution policy | Fixed with `Set-ExecutionPolicy -Scope CurrentUser RemoteSigned` |
| First Netlify upload (folder picker) | Only part of the files arrived | Fixed by uploading a ZIP |
| ZIP from `Compress-Archive` rejected | Windows PowerShell 5.1 writes backslashes in zip paths | Fixed: `build.py` makes the zip |
| API key exposed | Visible in a screenshot | Key rotated |
| Form token exposed | Visible in a log screenshot | Rotation button added; **rotate it in the dashboard and update the Netlify webhook URL if not done yet** |
| First AI reply on Render: 401 | Wrong/old Anthropic key in Render env vars | Fixed by setting a valid key |
| Emails in Junk | New sending domain without reputation | Mark not-junk; warm up; DMARC later |
| Docker image build test | Docker daemon not available in this session | Render builds it fine |
| **Never tested live** | — | WhatsApp sending, Cloudflare inbound email routing (replies to the app, BCC quote logging), `growth/speedtest.py check` against a real mailbox |

## 6. Next step

1. **Confirm the new email design**: stop old test conversations, submit the form on offertemotor.com,
   check the email (and Junk). Adjust wording/layout if needed.
2. **If not done: rotate the form token** (Dashboard → Clients → OfferteMotor → New token) and paste
   the new full link in Netlify → Forms → Notifications → HTTP POST.
3. **Start the business side (most important)**: list 20 warm contractor contacts and call them with
   `sales/PILOT_OUTREACH.md`. Goal: 2 pilot contractors before the end of December.
4. For each pilot: draft their profile from their website (dashboard → Add client → "Draft from website"),
   1-hour onboarding call, connect their form via `/webhook/form/<id>?token=`.
5. Later: Cloudflare email routing (`docs/SETUP.md` step 4) so customer replies and BCC quotes reach
   the app; tighten DMARC; move the code to the `offertemotor` repo.
