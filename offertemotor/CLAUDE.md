# OfferteMotor

AI lead response and quote follow-up for contractors in Flanders. Owner: Cis.

**Start every session by reading `HANDOFF.md`**: goal, current state, what failed, and the next step.
Update `HANDOFF.md` at the end of a session when the state changes.

## Working rules
- Run the tests before every commit: `python -m unittest discover -s tests` (all must pass).
- Customer-facing text (emails, website, sales scripts) is Dutch (Flemish, "u"). Code and docs are English.
- Never commit secrets: `.env`, `site/details.json` values, API keys, form tokens. Secrets live in
  Render environment variables and the local `.env`.
- The live app on Render auto-deploys on every push to the deploy branch: a push changes production.
- Cis is not a developer: give step-by-step instructions with exact commands (Windows PowerShell)
  and ask for screenshots; never ask Cis to paste keys or tokens into chat.
- Claude model: `claude-opus-5-5` via the Anthropic Python SDK (`offertemotor/ai.py`).

## Layout
- `offertemotor/`: the app (engine, AI, email layout, server + scheduler, dashboard)
- `site/`: website for offertemotor.com (`python build.py` → zip for Netlify)
- `docs/`: plan, market research, setup, legal; `sales/`: scripts; `growth/`: prospecting tools
- `tests/`: unit and integration tests
