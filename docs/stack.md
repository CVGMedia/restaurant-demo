# Stack — Offertemotor

> Stand: **7 december 2026**. Prijzen opgezocht via het web op die datum; meestal **excl. btw** (als btw-plichtige recupereert u die). Prijzen in $ omgerekend aan ±1,15 $/€.
> **Nog niets geïnstalleerd of aangemaakt.** Status-kolom: 🔲 voorstel · ✅ akkoord Cis · 🟢 actief · ❌ afgewezen.
> Regel: elke tool moet zich binnen 60 dagen terugverdienen. Upgraden pas als de MRR het toelaat.

---

## 1. MCP-connectors voor Claude Code

| # | Connector | Doel | Kost/maand | Installatie (verifiëren bij installatie) | Status |
|---|---|---|---|---|---|
| 1 | **HubSpot** (gratis CRM) | Leads, deals, pipeline, taken | €0 (Free CRM) | Masterprompt: `claude mcp add --transport http hubspot https://mcp.hubspot.com/anthropic`. Een directory vermeldt `https://mcp.hubspot.com` (OAuth). **Officiële HubSpot-doc nog niet bevestigd** → eerst de pagina "HubSpot MCP server" op developers.hubspot.com checken, dan `/mcp` om in te loggen. | 🔲 |
| 2 | **n8n** — 2 servers | (a) bestaande workflows zoeken/runnen/bewerken; (b) nieuwe workflows correct opbouwen (kent ±2.000 nodes) | €0 | (a) **Ingebouwde instance-level MCP**: in n8n → Settings → MCP aanzetten, per workflow inschakelen (status beta/preview, versievereisten verschillen per bron). (b) **czlonkowski/n8n-mcp** (MIT): `claude mcp add n8n-mcp -e MCP_MODE=stdio -e N8N_API_URL=https://<uw-n8n> -e N8N_API_KEY=<key> -- npx -y n8n-mcp` | 🔲 (na VPS) |
| 3 | **Playwright** | Mystery shops, prospect-sites analyseren, formulieren testen | €0 | `claude mcp add playwright npx @playwright/mcp@latest` | 🔲 |
| 4 | **Gmail + Google Drive** | Mails **opstellen** (nooit versturen zonder akkoord), documenten | €0 | Al gekoppeld via claude.ai en **beschikbaar in deze Claude Code-sessie**. Google Calendar: nog niet zichtbaar → koppelen via claude.ai-connectors. | 🟢 / 🔲 Calendar |
| 5 | **Mollie** (aanbevolen) of Stripe | Abonnementen, SEPA-domiciliëring, Bancontact | Geen vaste kost; per transactie (zie §3) | Stripe: `claude mcp add --transport http stripe https://mcp.stripe.com`. Mollie: officiële MCP-server nog te onderzoeken; anders via n8n-node of API. | 🔲 |
| 6 | **Cal.com** (of Calendly) | Plaatsbezoeken & salescalls inplannen | €0 (gratis plan) | MCP-beschikbaarheid te verifiëren; desnoods gewone deellink. | 🔲 |
| 7 | **Context7** | Actuele docs van tools tijdens het bouwen | €0 | `claude mcp add --transport http context7 https://mcp.context7.com/mcp` | 🔲 |
| 8 | **Firecrawl** of **Apify** | Websites / Google Maps van prospects uitlezen | €0 gratis tier, daarna ±€15–30 | Firecrawl: `claude mcp add firecrawl -e FIRECRAWL_API_KEY=<key> -- npx -y firecrawl-mcp` · Apify: remote `https://mcp.apify.com` | 🔲 (pas fase 4) |
| 9 | **Canva** | Visuals, case-study-pdf's, posts | al in bezit | Gekoppeld, **beschikbaar in deze sessie** | 🟢 |
| 10 | **Buffer** | LinkedIn-posts inplannen | €0 (gratis plan) | Gekoppeld, **beschikbaar in deze sessie** | 🟢 |
| 11 | **Windsor.ai** | Ads/analytics-rapportage voor Pro-klanten | al in bezit | Gekoppeld, **beschikbaar in deze sessie** | 🟢 |

⚠️ **Cloud-sessies:** deze sessie draait in een cloudcontainer met netwerk-allowlist. De HubSpot-plugin kon hier niet verbinden (proxy blokkeert de host). Bij installatie moeten we ofwel de host toelaten in de omgevingsinstellingen, ofwel Claude Code lokaal op uw laptop gebruiken.

## 2. Skills voor Claude Code

| Skill | Doel | Installatie | Status |
|---|---|---|---|
| **coreyhaines31/marketingskills** | Cold email, copywriting, landingspagina-CRO, pricing, referral, SEO, launch | In Claude Code: `/plugin marketplace add coreyhaines31/marketingskills` → `/plugin install marketing-skills@marketingskills` · of: `npx -y skills add coreyhaines31/marketingskills --agent claude-code` (pluginnaam soms `marketing` — README checken) | 🔲 |
| **anthropics/skills** | `xlsx`, `docx`, `pdf`, `pptx`, `frontend-design` | `xlsx`/`docx`/`pdf`/`pptx` zijn **al beschikbaar in deze sessie**. `frontend-design`: `/plugin marketplace add anthropics/skills` en daaruit installeren (te verifiëren). | 🟢 / 🔲 |
| **Eigen skills** (`.claude/skills/`) | `prospect-research`, `mystery-shop-rapport`, `klant-onboarding`, `maandrapport`, `vlaamse-copy` | Bouwen we zelf zodra de processen vastliggen (fase 2–4) | — |
| **Slash-commands** (`.claude/commands/`) | `/weekstart`, `/nieuwe-prospect`, `/nieuwe-klant`, `/maandrapport`, `/kpi` | Zelf bouwen (fase 3–4) | — |

## 3. Websites, accounts en externe tools

| Tool | Doel | Kost (geverifieerd 7/12/2026, excl. btw) | Opmerking | Status |
|---|---|---|---|---|
| **Claude Pro** | Claude Code | ±€18 + btw ≈ €22/maand | Max pas bij voldoende MRR | 🟢 |
| **KBO Open Data** (FOD Economie) | Prospectlijsten | Gratis (`AANNAME:` geen kost vermeld) | CSV via SFTP; toegang aanvragen per mail bij kbo-bce-webservice@economie.fgov.be. Dagelijks volledig bestand + wijzigingen. ⚠️ **KBO gebruikt nu NACE-BEL 2025** → de codes uit de masterprompt (43.21, 43.22, 43.32, 43.91, 41.20) zijn NACE 2008 en moeten in fase 4 naar de nieuwe codes gemapt worden. | 🔲 |
| **Instantly Growth** | Koude e-mail + warm-up | $47/maand (maandelijks) ≈ €41 · $37,60 bij jaarbetaling | Growth: onbeperkte mailboxen & warm-up, **5.000 mails/maand, maar volgens derden slechts 1.000 geüploade contacten** → kan knellen bij 500 nieuwe prospects/maand. Officieel te checken. Lead-database/AI-credits = apart abonnement (niet nodig: wij gebruiken KBO). | 🔲 (fase 4) |
| **2 verzenddomeinen** (.be/.com-variant) | Nooit koud mailen vanaf hoofddomein | ±€1–2/maand per domein (`AANNAME:`) | | 🔲 |
| **3 mailboxen** (Google Workspace Business Starter) | Verzendadressen | €8,10/gebruiker flexibel · €6,80 bij jaarcontract → ±€20–25 | Alternatief: Zoho/Microsoft — goedkoper, iets slechtere deliverability (`AANNAME:`) | 🔲 |
| **VPS voor n8n** (Hostinger KVM 1) | Alle klantworkflows | ±€5,49/maand promo, **vooruit te betalen** (meerjarig); verlenging ±$12/maand | 1 vCPU / 4 GB RAM — volstaat voor start, n8n voorgeïnstalleerd. Alternatief: n8n Cloud Starter €20 (jaar) / €24 (maand), 2.500 uitvoeringen. | 🔲 (fase 2) |
| **n8n Community Edition** | Workflow-engine | €0 | ✅ **Licentie nagekeken (7/12):** volgens de [n8n-licentie-FAQ](https://docs.n8n.io/n8n-community-license/community-license/license-faq) mag u workflows voor klanten bouwen en draaien op uw eigen instantie zolang **klanten n8n zelf niet openen of bewerken**. Niet toegelaten: klanten laten inloggen, n8n doorverkopen of geld vragen voor toegang. Bij twijfel: license@n8n.io. | 🔲 |
| **Twilio** / WhatsApp Business API-provider | Sms/WhatsApp naar leads van klanten | Pay-as-you-go, **doorrekenen**; ±€0,10 per sms-segment naar BE (derde bron, te checken op twilio.com/en-us/sms/pricing/be) | Afzendernaam onbetrouwbaar in BE (wordt vaak vervangen) → **Belgisch gsm-nummer + regulatory bundle** (ID + Belgisch adres). ✅ Goedgekeurd 7/12 — zie `ops/setup-gids.md`. WhatsApp: vergelijk 360dialog / Twilio / Meta Cloud API direct. | 🔲 (fase 2) |
| **Retell AI** | AI-telefoonassistent (NL) | ±$0,07–0,31/min afhankelijk van LLM/stem; infra $0,055/min | Vlaamse stemkwaliteit **testen**; geen aparte NL-prijs gevonden. Ook EU-gehoste alternatieven bekijken (GDPR). | 🔲 (Pro-pakket) |
| **Peppol-facturatie** | Verplichte e-facturen B2B | **Accountable**: gratis plan met Peppol (betaald ±€1,50–€9,90) · **Billit**: vanaf €7,50/maand, heeft API (doc volgens reviews beperkt) | Kies er één met API. Abonnement mogelijk 120% aftrekbaar t.e.m. 2027 (`AANNAME:` check met boekhouder). | 🔲 (fase 0–1) |
| **Mollie** | SEPA-domiciliëring + Bancontact | Geen maandkost; SEPA ±€0,25/transactie, Bancontact ±€0,39 (bronnen spreken elkaar deels tegen) | Goedkoper dan Stripe voor Belgische SEPA/Bancontact; Stripe beter voor kaarten/internationaal. | 🔲 |
| **Tally** | Intake/onboardingformulieren | €0 | | 🔲 |
| **Loom** | Gepersonaliseerde demovideo's | €0 (gratis plan, beperkte lengte/aantal) | | 🔲 |
| **Cal.com** | Agenda-links | €0 | | 🔲 |
| **Google Bedrijfsprofiel** | Eigen vindbaarheid | €0 | | 🔲 |
| **Bel-me-niet-meer-lijst** (vzw DNCM) | Check vóór koud bellen naar natuurlijke personen/eenmanszaken | Prijs afhankelijk van aantal werknemers — **niet gevonden**, opvragen via dncm.be | Federale regering plant een "bel-me-wel"-lijst (opt-in) i.p.v. bel-me-niet-meer; was ten vroegste zomer 2026 voorzien — status nakijken vóór fase 4. | 🔲 |

## 4. Budget €300/maand — herberekend

| Post | Masterprompt | **Mijn voorstel (start)** | Wanneer |
|---|---|---|---|
| Claude Pro | 22 | **22** | nu |
| Instantly Growth | 43 | **41** | vanaf fase 4 (warm-up 2–3 weken vroeger) |
| Verzenddomeinen + 3 mailboxen | 25 | **25** | 3 weken vóór fase 4 (warm-up) |
| VPS n8n | 10 | **6** (vooruitbetaald) | fase 2 |
| Scraping/data | 30 | **0** (gratis tiers + KBO) | pas als gratis tier op is |
| Peppol | 15 | **0–8** | bij KBO-inschrijving |
| Retell/Twilio demo's | 25 | **15** | fase 2 |
| Retargeting-ads | 60 | **0** ⚠️ | pas zodra er >500 sitebezoekers/maand zijn |
| Canva Pro / reserve | 20 | **0** (heeft u al) | — |
| Reserve | 50 | **±180** (sparen) | — |
| **Totaal uitgegeven** | ≈300 | **≈110–120** | |

**Waarom ik afwijk:** retargeting zonder verkeer is weggegooid geld (u heeft in maand 1–3 nauwelijks bezoekers), en scraping is overbodig zolang KBO + gratis tiers volstaan. Houd de reserve achter de hand voor (a) een tweede Instantly-niveau als de reply-rate goed is, (b) Claude Max zodra u er dagelijks tegen limieten botst.

## 5. Bronnen (opgezocht 7/12/2026)
- Instantly: [instantly.ai/pricing.md](https://instantly.ai/pricing.md), [Woodpecker-overzicht](https://woodpecker.co/blog/instantly-ai-pricing/), [Saleshandy](https://www.saleshandy.com/blog/instantly-pricing/)
- HubSpot MCP: [HubSpot developer docs](https://developers.hubspot.com/docs/developer-tooling/local-development/mcp-server), [mcpservers.org](https://mcpservers.org/remote-mcp-servers/hubspot)
- n8n: [n8n MCP-docs](https://docs.n8n.io/advanced-ai/accessing-n8n-mcp-server/), [n8n-mcp README](https://unpkg.com/n8n-mcp@2.65.2/README.md), [n8n-prijzen (Jetadmin)](https://www.jetadmin.io/blog/n8n-pricing/), [Sliplane](https://sliplane.io/blog/n8n-pricing)
- Hostinger: [n8n-hosting DE](https://www.hostinger.com/de/vps/n8n-hosting), [vps-hosting.md](https://www.hostinger.com/vps-hosting.md)
- Retell: [retellai.com/pricing](https://retellai.com/pricing), [Cloudtalk](https://www.cloudtalk.io/blog/retell-ai-pricing/)
- Mollie vs Stripe: [PayRequest](https://payrequest.io/nl/blog/stripe-vs-mollie-payment-links-2026), [Wise](https://wise.com/us/blog/mollie-vs-stripe)
- Peppol-tools: [Billit pricing](https://www.billit.eu/pricing), [Capterra Billit](https://www.capterra.com/p/231007/Billit/pricing/), [Accountable Peppol](https://www.accountable.eu/nl-be/peppol/)
- Google Workspace: [workspace.google.com/pricing (NL)](https://workspace.google.com/intl/nl/pricing.html)
- Claude-prijs EU: [SSD Nodes overzicht](https://www.ssdnodes.com/learn/claude-code-price-by-country)
- KBO Open Data: [FOD Economie — CBE Open Data](https://economie.fgov.be/en/themes/enterprises/crossroads-bank-enterprises/services-everyone/public-data-available-reuse/cbe-open-data), [VLAIO — NACE-codes](https://www.vlaio.be/nl/begeleiding-advies/start/opstart-van-je-onderneming/het-belang-van-correcte-nace-codes)
- Marketingskills: [claudemarketplaces.com](https://claudemarketplaces.com/plugins/coreyhaines31-marketingskills)
- Bel-me-niet-meer: [VRT NWS 15/9/2025](https://www.vrt.be/vrtnws/nl/2025/09/15/er-komt-een-bel-me-wel-lijst-in-de-plaats-van-de-bel-me-niet-lij/), [DNCM algemene voorwaarden](https://DNCM.be/doc/general_conditions_nl.pdf)
