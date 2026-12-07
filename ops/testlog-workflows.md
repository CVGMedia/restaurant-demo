# Testlog — W0/W1/W2 v1 (lokaal, 7/12/2026)

Getest op n8n **2.50.8** met Node 24 (zelfde generatie als de Hostinger-template), met een **nep-Twilio-account** (sms'en worden dus bewust geweigerd).

| Test | Resultaat |
|---|---|
| Import W0/W1/W2 via CLI | ✅ zonder fouten |
| Publiceren/activeren W1, W2 | ✅ webhooks `/webhook/aanvraag` en `/webhook/sms-in` geregistreerd |
| W1: geldig BE-gsm (0470 12 34 56) | ✅ nummer → +32470123456, klant-sms opgesteld, melding aannemer opgesteld, beide Twilio-nodes aangeroepen |
| W1: vast nummer (014…) | ✅ geen sms naar klant, melding "NEE — ongeldig gsm-nummer, bel zelf" naar aannemer |
| W1: ontbrekend type/naam | ✅ nette tekst ("bedankt voor uw aanvraag.") — unit-test `w1-logica.js` |
| W2: "STOP" | ✅ herkend, opt-out opgeslagen, bevestigings-sms opgesteld |
| W2: gewoon antwoord | ✅ doorgestuurd naar aannemer, geen bevestiging |
| W2: antwoord aan Twilio | ✅ `<Response></Response>` als text/xml (getest met uitgeschakelde Twilio-nodes) |
| CORS (demosite → webhook) | ✅ preflight 204, origin toegelaten |
| Twilio-verzending | ⏳ te testen met echte Twilio-gegevens van Cis (verwacht: werkt; nep-sleutels gaven "Forbidden") |

Openstaand na echte setup: end-to-end op Cis' gsm, foutmelding W0 testen door bewust een fout te veroorzaken, stille uren (v2).
