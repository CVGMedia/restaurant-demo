---
name: prospect-research
description: Analyseer een Vlaamse aannemer/installateur (KBO-gegevens, website, Google-reviews, advertenties) en geef een fit-score plus één gepersonaliseerde openingszin voor koude e-mail of telefoon. Gebruik bij /nieuwe-prospect of bij het voorbereiden van outbound-batches.
---
# Prospect-research

## Invoer
Bedrijfsnaam en/of KBO-nummer en/of website.

## Stappen
1. **KBO** (Open Data of kbopub.economie.fgov.be): rechtsvorm, NACE-BEL 2025-codes, oprichtingsdatum, vestigingsadres. ❌ Stop als eenmanszaak/VOF/CommV → niet koud mailen (enkel bellen na Bel-me-niet-meer-check).
2. **Website** (Playwright/fetch): contactformulier aanwezig? automatische bevestiging? belofte ("offerte binnen x dagen")? niches/diensten? vacatures? leadplatform-logo's (Bobex…)? onpersoonlijk e-mailadres (info@…)?
3. **Google Bedrijfsprofiel**: rating, aantal reviews, datum laatste review, reageert bedrijf op reviews?
4. **Advertenties**: Meta Ad Library (actief?), Google Ads-transparantie.
5. **Grootte**: medewerkers (LinkedIn, website "ons team", jaarrekening NBB indien beschikbaar).

## Fit-score (0–10)
+2 BV/NV · +2 niche 1 · +1 niche 2/3 · +1 3–25 mw. · +1 contactformulier zonder automatische bevestiging · +1 koopt leads of adverteert · +1 laatste review > 3 maanden · +1 vacature open · −3 geen website · −2 > 50 mw.

## Uitvoer (één regel per prospect, CSV-klaar)
`bedrijf;kbo;rechtsvorm;gemeente;niche;fit_score;email_onpersoonlijk;personalisatie;bron_observatie`

**Personalisatie** = één feitelijke, verifieerbare observatie in Vlaams, max. 25 woorden, geen vleierij. Voorbeelden:
- "Ik zag dat uw laatste Google-review van juni is, terwijl u er daarvoor elke maand een paar kreeg."
- "Op uw site belooft u een offerte binnen 5 werkdagen — dat is netjes, maar de klant hoort tot dan niets van u."
Nooit gissen of iets beweren dat niet op de site/het profiel staat. Persoonsgegevens van medewerkers niet opslaan.
