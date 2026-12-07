# CLAUDE.md — Offertemotor (werknaam)

> Lees dit bestand bij **elke nieuwe sessie** eerst. Houd het kort en actueel.
> Volledige opdracht: zie de masterprompt (plak die opnieuw als context verloren is).

## 1. Wie & wat
- **Eigenaar:** Cis Van Gestel (24), Geel (Kempen). B2B-salesachtergrond (accountmanager uitzend/rekrutering). Runt CVG Media (cvgmedia.be). Geen developer.
- **Business:** "Offertemotor" — done-for-you AI lead-naar-offertesysteem voor Vlaamse bouw-, renovatie- en installatiebedrijven (3–25 mw., B2C-opdrachten €5k–€50k). Start in de Kempen.
- **Doel:** €50.000/maand (MRR + eenmalige fees) tegen maand 15–18, ±30 klanten.
- **Budget:** max. €300/maand alles inbegrepen. Elke tool moet zich binnen 60 dagen terugverdienen.
- **Tijd:** _[X] uur/week — nog in te vullen door Cis_.

## 2. Werkregels voor Claude
1. **Altijd eerst akkoord vragen** voor: alles wat geld kost, iets verstuurt (mail/sms/WhatsApp/post), iets publiceert, een account aanmaakt. Cis voert zelf wachtwoorden en betalingen in.
2. Werk in **fasen**; sluit elke fase af met: klaar / wat Cis moet doen / volgende stap. Wacht op "go".
3. **Verifieer actuele info** (prijzen, commando's, wetgeving) via het web vóór je iets als feit noteert. Vermeld bron + datum.
4. Markeer aannames als `AANNAME:`.
5. Klantgerichte teksten: **natuurlijk Vlaams-Nederlands**, "u" naar klanten, geen Hollandse uitdrukkingen, geen Engelse marketingtaal. Met Cis: taal van zijn bericht.
6. Daag Cis uit waar het plan zwak is; wijzig de kernkeuze (Offertemotor voor aannemers) niet zonder akkoord.
7. **Nooit** wachtwoorden, API-sleutels of persoonsgegevens van prospects/klanten in deze repo committen. Klantdata in `/clients` = enkel structuur/templates; echte data buiten git (zie `.gitignore`).

## 3. Mappen
```
/docs        strategie, BMC, ICP, aanbod, juridisch, stack
/finance     financieel model, prijzen, budget
/sales       scripts, e-mailreeksen, presentatie, contracten (/sales/contracten)
/marketing   website, content, case studies, advertenties
/product     n8n-workflows, prompts, templates per niche
/clients     één map per klant (onboarding, data, rapporten) — echte data niet in git
/ops         SOP's, checklists, weekroutine, KPI's
/.claude     eigen skills (/skills) en slash-commands (/commands)
```
Legacy in de root: `index.html` en `bistro-de-hoek.html` = restaurant-demowebsite (CVG Media, "Bistro De Hoek"). Herbruikbaar als stijlvoorbeeld voor demo-sites; niet verwijderen zonder akkoord.

## 4. Fasestatus
| Fase | Status | Datum |
|---|---|---|
| 0 — Fundament & juridisch | ✅ klaar (contracttemplates: bedrijfsgegevens nog invullen) | 2026-12-07 |
| 1 — Strategie op papier | ✅ BMC, ICP, aanbod, concurrentie, merknamen, financieel model | 2026-12-07 |
| 2 — MVP bouwen | 🟡 architectuur + prompts + demosite klaar · W0/W1/W2 n8n-JSON importklaar (v1 zonder AI) · wacht op VPS + Twilio van Cis | 2026-12-07 |
| 3 — Verkoopmateriaal | 🟡 landingspagina + calculator, e-mailreeks, belscript, bezwaren, LinkedIn, mystery-shop-sjabloon klaar · 10-slide presentatie & 1-pager-pdf nog te doen | 2026-12-07 |
| 4 — Klanten werven | — | |
| 5 — Leveren & behouden | — | |
| 6 — Opschalen & upsells | — | |

## 5. Beslissingslog
| Datum | Beslissing | Waarom |
|---|---|---|
| 2026-12-07 | Kernidee = Offertemotor voor bouw/renovatie/installatie, start Kempen | Masterprompt §1 |
| 2026-12-07 | Voorlopig gewerkt in repo `CVGMedia/restaurant-demo`, branch `claude/lucid-pascal-60o142` | Enige beschikbare repo; voorstel: aparte private repo (open vraag) |
| 2026-12-07 | Basisscenario groei = 2 → 3 nieuwe klanten/maand (niet 4) | Realistisch naast een job; geeft €34k MRR maand 12, €50k omzet maand 15 (`finance/model.xlsx`) |
| 2026-12-07 | n8n self-hosted ok onder Sustainable Use License, **zolang klanten n8n nooit zelf openen** | n8n-licentie-FAQ; bij twijfel license@n8n.io |
| 2026-12-07 | Retargeting-ads en betaalde scraping geschrapt bij start | Geen verkeer/volume; budget start ±€120/m |
| 2026-12-07 | Cis keurt goed: VPS+n8n, Twilio, demosite/landingspagina online, domeinen+mailboxen | Chat 7/12 — Cis betaalt zelf, zie `ops/setup-gids.md` |
| 2026-12-07 | W1/W2 v1 zonder AI (vaste teksten); AI-API pas na akkoord over extra kost | Betrouwbaarheid eerst; Claude Pro dekt geen API |
| 2026-12-07 | Demosite gepubliceerd als privé-artifact op claude.ai; landingspagina wacht op Cal.com-link + bedrijfsgegevens | Wettelijke vermeldingen (KBO, adres) verplicht op een publieke site |
| 2026-12-07 | Prospectie op **NACE-BEL 2025**-codes, niet de oude 2008-codes uit de masterprompt | KBO gebruikt sinds 2025 de nieuwe NACE-revisie — codes in fase 4 opnieuw mappen |

## 6. Stack (samenvatting — details in `docs/stack.md`)
Nog **niets geïnstalleerd of aangemaakt**. Voorgestelde kern: Claude Pro · n8n (self-hosted VPS) · HubSpot Free CRM · Instantly Growth · 2 verzenddomeinen + 3 mailboxen · Peppol-tool (Billit/Accountable) · Mollie (SEPA/Bancontact) · Tally · Loom · Cal.com/Calendly.

## 7. Accounts (géén wachtwoorden hier)
| Dienst | Account/e-mail | Status |
|---|---|---|
| Claude | Cis | actief |
| Hostinger | Cis (webhosting) | actief — VPS nog niet |
| Canva, Buffer, Windsor.ai | Cis | actief (gekoppeld in Claude) |
| Demosite (claude.ai-artifact) | https://claude.ai/artifact/7yMWkMVjrNBo1WSjE8RxaN | 🟢 privé — Cis deelt zelf |
| Hostinger VPS + n8n | Cis | ✅ goedgekeurd, door Cis aan te maken |
| Twilio | Cis | ✅ goedgekeurd, door Cis aan te maken (BE-nummer + regulatory bundle) |
| Domeinen, Google Workspace (3 mailboxen), Instantly | Cis | ✅ goedgekeurd — eerst merknaam kiezen |

## 8. Klantenstatus
| Klant | Niche | Pakket | Status | MRR |
|---|---|---|---|---|
| — | — | — | — | €0 |

## 9. Belangrijkste bestanden
- Startpunt voor Cis: `ops/actieplan-30-dagen.md` · accounts aanmaken: `ops/setup-gids.md`
- Strategie: `docs/` · Model: `finance/model.xlsx` (bouwen: `python3 finance/build_model.py`)
- Product: `product/README.md`, `product/prompts/`, demo `marketing/demo/kempen-klimaattechniek.html`
- Verkoop: `marketing/site/index.html`, `sales/`
- Eigen skills: `vlaamse-copy`, `prospect-research`, `mystery-shop-rapport` · commands: `/weekstart`, `/nieuwe-prospect`, `/nieuwe-klant`, `/maandrapport`, `/kpi`

## 10. Wekelijkse routine (vanaf fase 4 — wordt `/weekstart`)
Maandag: KPI's vorige week · 50 nieuwe prospects met personalisatie · 10 mystery-shop-kandidaten · 3 LinkedIn-posts · openstaande deals & klanttaken. Zie `ops/weekroutine.md` (fase 3–4).

## 11. Open vragen aan Cis
1. Uren/week + contractvorm job (vast of interim/dagcontracten)?
2. Bestaat CVG Media al in KBO met btw-nummer?
3. Aparte private repo `offertemotor`? Oude projecten (offertemotor, AI-opvolging aannemers) toevoegen?
4. Pilotkandidaten in eigen netwerk + niche?
5. Hostinger-pakket, e-mail op cvgmedia.be, HubSpot-account?
6. Merknaam: Offertemotor of Tekenklaar (of andere)?
