# OfferteMotor

## Start here (Windows)
1. Double-click **`start-offertemotor.bat`**. The first time it sets everything up (about a minute).
2. Your browser opens the dashboard at http://127.0.0.1:8080/admin. Keep the black window open while you work.
3. To use Claude: open the file **`.env`** in this folder with Notepad, paste your API key after
   `ANTHROPIC_API_KEY=`, save, close the black window and double-click the start file again.
4. Begin in **Test lab**: send a test lead, log a test quote, play the customer.

Nothing is sent to real people unless you start it in live mode (`python -m offertemotor app --live`).

AI lead response + automatic quote follow-up for contractors in Dutch-speaking Belgium and the Netherlands.

| Folder | What |
|---|---|
| `docs/PLAN.md` | **Start here.** The business plan, numbers, 30-week roadmap, checkpoints, risks |
| `docs/model.py` | Revenue model behind the plan (edit inputs, re-run) |
| `docs/SETUP.md` | Deploying the app and onboarding a client |
| `docs/LEGAL.md` | GDPR / cold email / WhatsApp / AI Act checklist |
| `offertemotor/` | The product: webhook server, Claude-powered replies, follow-up scheduler, ROI reports, dashboard (`admin.py`) |
| `growth/prospects.py` | Sales automation: prospect CSV → personalised 3-mail cold sequence |
| `growth/speedtest.py` | Mystery-shopper speed test: log enquiries, auto-detect replies via IMAP, market stats |
| `offertemotor/demo.py` | Live demo page for sales calls, personalised to the prospect's own company |
| `sales/` | Offer and demo-call script (Dutch) |
| `site/index.html` | Landing page (Dutch) |
| `deploy/` | systemd unit, Caddy, crontab, env template, Cloudflare Email Worker |

```bash
pip install -r requirements.txt
python -m offertemotor demo                    # offline walkthrough
python -m unittest discover -s tests           # tests
python docs/model.py                           # revenue scenarios
```
