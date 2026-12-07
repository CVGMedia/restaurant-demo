# Product — Offertemotor (MVP-architectuur)

> Versie 1 · 7 december 2026. Status: **ontwerp + prompts klaar**, workflows nog te bouwen in n8n zodra de VPS er staat (vraagt uw akkoord: ±€6/maand).
> Waarom nog geen n8n-JSON? Onvoldoende geteste JSON breekt bij import. Zodra n8n draait, laat ik de workflows genereren en **valideren** via de n8n-MCP-servers (zie `docs/stack.md`) en test ik ze end-to-end.

## 1. Bouwstenen
```
 Aanvraag binnen ──► [W1 Speed-to-lead] ──► sms/WhatsApp/e-mail < 60 s
 (formulier, mail,        │                    + kwalificatievragen
  Meta/Google-lead,       ▼                    + planningslink
  gemiste oproep)   [Lead-register] ◄──────── [W2 Kwalificatiegesprek (AI)]
                          │                          │ warm? → melding aannemer
                          ▼                          ▼
                    [W5 Offerte-assistent] ──► conceptofferte (docx/pdf) → aannemer keurt goed
                          │
             "offerte verstuurd" ──► [W3 Opvolgreeks d2/d5/d10/d21] ──► antwoord? → melding
                          │
             "werk opgeleverd" ──► [W4 Reviews & referral]
                          │
                 elke 1e van de maand ──► [W6 Maandrapport]
 Oude offertes (CSV) ──► [W7 Reactivatie] ──► antwoorden → melding
 Alle workflows ──► [W0 Bewaking] ──► fout? → push/sms naar Cis
```

## 2. Datamodel (per klant één "lead-register")
Start eenvoudig: **Google Sheet per klant** (of het CRM van de klant als dat er is, of HubSpot Free). Kolommen:

| Kolom | Voorbeeld |
|---|---|
| lead_id | L-2026-0001 |
| ontvangen_op | 2026-12-07 08:14:03 |
| bron | websiteformulier / e-mail / meta / google / gemiste_oproep / reactivatie |
| naam, telefoon, e-mail, gemeente | |
| niche_type_werk | warmtepomp lucht-water |
| kwalificatie (JSON) | {"woningtype":"halfopen","bouwjaar":1978,"epc":"E","budget":"15-20k","timing":"voorjaar"} |
| eerste_antwoord_op | 2026-12-07 08:14:41 |
| reactietijd_sec | 38 |
| status | nieuw → gekwalificeerd → afspraak → offerte_verstuurd → getekend / verloren |
| offerte_bedrag, offerte_verstuurd_op | |
| opvolgstap | 0–4 |
| warm_signaal | ja/nee + reden |
| opt_out | ja/nee (nooit meer berichten) |
| review_gevraagd_op, review_ontvangen | |

## 3. Workflows
| # | Workflow | Trigger | Stappen | Prompt |
|---|---|---|---|---|
| W0 | Bewaking | Elke 15 min + n8n Error Trigger | Fouten → sms/e-mail naar Cis; dagelijkse "alles groen"-check | — |
| W1 | Speed-to-lead | Webhook formulier · IMAP-mailbox · Meta/Google lead-webhook · telefooncentrale "gemiste oproep" | 1. Normaliseer lead 2. Dubbele check (telefoon/e-mail) 3. AI-bericht (timeout 8 s → **vaste fallbacktekst**) 4. Verstuur via voorkeurskanaal 5. Log + reactietijd 6. Melding aannemer | `prompts/01-speed-to-lead.md` |
| W2 | Kwalificatiegesprek | Inkomend antwoord van lead (WhatsApp/sms/mail) | AI voert kort gesprek (max. 5 vragen), herkent "warm"/"stop"/"mens gevraagd" → melding/overdracht | `prompts/02-kwalificatie.md` |
| W3 | Offerte-opvolging | Status → offerte_verstuurd (sheet, CRM-webhook, of mail met "offerte" in BCC naar opvolg@) | Wacht d2, d5, d10, d21 · stopt bij antwoord, opt-out of getekend · antwoord → AI classificeert → melding | `prompts/03-opvolging.md` |
| W4 | Reviews & referral | Status → opgeleverd | d+1 reviewverzoek met directe Google-link · d+5 herinnering (1×) · d+30 doorverwijsvraag | `prompts/04-reviews.md` |
| W5 | AI-offerte-assistent (Pro) | Formulier/WhatsApp met foto's + notities van de aannemer na plaatsbezoek | AI maakt gestructureerde offerte-JSON uit prijslijst → docx/pdf-sjabloon → naar aannemer ter goedkeuring (nooit automatisch naar klant) | `prompts/05-offerte-assistent.md` |
| W6 | Maandrapport | 1e werkdag van de maand | Cijfers uit register → AI schrijft 3 acties → pdf/e-mail naar aannemer | `prompts/06-maandrapport.md` |
| W7 | Reactivatie (instap) | CSV-upload oude offertes | Filter (geen opt-out, < 24 m, niet getekend) → persoonlijke **e-mail** in naam van de aannemer → antwoorden classificeren → melding | `prompts/07-reactivatie.md` |
| W8 | Gemiste oproep | Telefooncentrale/VoIP-webhook of doorschakeling naar Twilio-nummer | Binnen 30 s sms: "Ik sta op de werf…" + link/vragen; Pro: AI-telefoonassistent neemt op | `prompts/08-gemiste-oproep.md` |

## 4. Kwaliteitsregels (in elke workflow)
1. **AI-melding** (AI-verordening art. 50) in het eerste bericht van elk gesprek met AI: "digitale assistent van [Bedrijf]".
2. **Opt-out** respecteren: "stop", "geen interesse", "niet meer sturen" → status opt_out, nooit meer automatische berichten.
3. **Stille uren:** geen sms/WhatsApp tussen 21u00 en 7u30 en niet op zondag (e-mail mag, maar het antwoord op een aanvraag mag altijd meteen — de klant vroeg er zelf om; daarna wel stille uren).
4. **Fallback:** faalt AI of duurt > 8 s → vaste template; faalt sms → e-mail; alles gelogd.
5. **Mens-in-de-lus:** prijzen en offertes gaan nooit automatisch naar de eindklant.
6. **Geen gevoelige data** in prompts loggen langer dan nodig; API-sleutels in n8n-credentials, nooit in code.

## 5. Testplan (vóór elke livegang)
- [ ] Testaanvraag via elk kanaal → antwoord < 60 s op testgsm
- [ ] Antwoord "stop" → geen berichten meer
- [ ] Antwoord "ik wil iemand spreken" → melding aannemer < 1 min
- [ ] Offerte op "verstuurd" zetten met verkorte timers (minuten i.p.v. dagen) → 4 berichten in juiste volgorde, stopt bij antwoord
- [ ] Workflow laten falen → foutmelding bij Cis
- [ ] Stille uren getest
- [ ] Maandrapport met testdata
Documenteer resultaten in `ops/testlog-<klant>.md`.

## 6. Kosten per klant (indicatief, `AANNAME:`)
| Post | Volume/maand | Kost |
|---|---|---|
| Sms/WhatsApp | 300 berichten | ±€20–30 (prijs per bericht BE te verifiëren) |
| AI-tekstgeneratie | ±400 berichten + rapport | ±€2–5 |
| AI-telefoon (Pro) | 150 min × ±$0,10 | ±€13 |
| Hosting-aandeel | | ±€1 |
→ Core ±€25–35, Pro ±€40–50 per maand. Komt overeen met de €45 in het financieel model.
