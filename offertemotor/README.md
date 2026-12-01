# OfferteMotor

AI lead response + automatic quote follow-up for contractors in Dutch-speaking Belgium and the Netherlands.

| Folder | What |
|---|---|
| `docs/PLAN.md` | **Start here.** The business plan, numbers, 30-week roadmap, checkpoints, risks |
| `docs/model.py` | Revenue model behind the plan (edit inputs, re-run) |
| `docs/SETUP.md` | Deploying the app and onboarding a client |
| `docs/LEGAL.md` | GDPR / cold email / WhatsApp / AI Act checklist |
| `offertemotor/` | The product: webhook server, Claude-powered replies, follow-up scheduler, ROI reports |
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
