# Legal checklist (Belgium / Netherlands)

This is a checklist, not legal advice. Have it reviewed once by a lawyer or your accountant before you
scale past the pilots.

## Your company
- [ ] Self-employed status (BE: zelfstandige in bijberoep via a social insurance fund + KBO number;
      NL: KvK registration).
- [ ] VAT: the small-business exemption has a turnover ceiling (BE €25,000/year) that this plan
      passes in spring. Register for VAT in time and ask your accountant when.
- [ ] Professional liability insurance that covers software/IT services.

## Cold email to prospects
- [ ] **Belgium:** B2B email without consent is in principle only allowed to *impersonal* company
      addresses (info@, offerte@). Do not cold-email personal addresses (jan@…) without consent.
- [ ] **Netherlands:** opt-out is enough for legal entities (BV), but sole traders (eenmanszaak/zzp) are
      treated as natural persons, which means consent is needed. Many small contractors are sole traders. Check the legal form in KvK and filter.
- [ ] Every email: who you are, company details, and an easy opt-out that you honour within days.
- [ ] Keep a suppression list and never re-import addresses that opted out.

## Processing your clients' customer data (GDPR)
- [ ] You are a **processor** for each contractor: sign a data processing agreement with every client.
- [ ] List your sub-processors in it: hosting (VPS), email provider, Meta (WhatsApp) and Anthropic
      (Claude API). Check Anthropic's current commercial terms / DPA for API data handling and retention.
- [ ] Prefer EU hosting for the database. Keep backups encrypted.
- [ ] Retention: delete conversation data X months after a quote is closed (agree on X with the client).

## WhatsApp
- [ ] Only message customers who opted in. Add a checkbox to the contractor's form:
      "Ik ontvang graag antwoord via WhatsApp".
- [ ] Messages outside WhatsApp's 24-hour service window need pre-approved templates (quote
      follow-ups are almost always outside it). Until templates are approved, use email for follow-ups.

## EU AI Act
- [ ] Transparency: people must be told they are interacting with an AI system. The app signs every
      message as "digitale assistent van <bedrijf>". Keep that, and mention it in the form text too.

## Customer messages
- [ ] The AI may only state facts from the client profile (prices, lead times). The client approves
      the profile in writing at onboarding, so they remain responsible for its content.
