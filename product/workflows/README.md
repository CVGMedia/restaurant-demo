# n8n-workflows — importklaar

| Bestand | Wat | Status |
|---|---|---|
| `w0-bewaking.json` | Error Trigger → sms naar Cis bij elke fout | v1 |
| `w1-speed-to-lead.json` | Webhook `POST /webhook/aanvraag` → bericht opstellen → sms naar klant (enkel geldig BE-gsm) + melding naar aannemer | v1 (zonder AI, vaste Vlaamse tekst per niche) |
| `w2-antwoorden.json` | Webhook `POST /webhook/sms-in` (Twilio inkomend) → doorsturen naar aannemer, STOP/afmelden afhandelen | v1 (zonder AI) |
| `w1-logica.js` | De berichtlogica van W1, los testbaar met Node | getest |

## Waarom v1 zonder AI?
Het eerste antwoord moet **altijd** binnen de minuut vertrekken en mag nooit misgaan. Een vaste, goed geschreven tekst per niche doet dat betrouwbaar en kost niets extra. AI (kwalificatiegesprek, personalisatie, offerte-assistent) komt in v2 en vraagt een **API-sleutel bij een AI-aanbieder** (pay-as-you-go, ±€2–5 per klant per maand) — dat is een aparte kost die ik eerst aan u voorleg. Uw Claude Pro-abonnement dekt geen API-gebruik.

## Importeren (na de VPS-setup)
1. n8n → **Workflows → Import from file** → de drie JSON-bestanden.
2. Maak de credential **Twilio API** aan (zie `ops/setup-gids.md` §B) en kies die in elke Twilio-node.
3. Vul in de Code-nodes `CONFIG` in: `twilioVan` (uw Twilio-nummer), `meldingNaar` (uw gsm), bedrijfsgegevens. In W0 de nummers in de node "Sms naar Cis".
4. Zet in W1 en W2 bij **Settings → Error workflow** "W0 Bewaking".
5. **Activeer** de drie workflows.
6. Twilio-console → uw nummer → *Messaging → A message comes in* → Webhook → `https://<uw-n8n>/webhook/sms-in` (HTTP POST).
7. Demosite: zet `WEBHOOK_URL` in `marketing/demo/kempen-klimaattechniek.html` op `https://<uw-n8n>/webhook/aanvraag`.
   ⚠️ De versie op claude.ai kan geen externe verbindingen maken (beveiliging) — voor echte sms'en moet de demosite op uw eigen hosting staan (Hostinger, bv. `demo.cvgmedia.be`).

## Testen
Doorloop `product/README.md` §5. Test eerst met uw eigen gsm-nummer.
