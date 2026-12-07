# Verwerkersovereenkomst (art. 28 AVG) — [KLANT] × [HANDELSNAAM]

> **TEMPLATE — geen juridisch advies.** Bijlage 2 bij de dienstverleningsovereenkomst. Subverwerkerslijst actueel houden (zie `docs/stack.md`).

**Verwerkingsverantwoordelijke:** [Klant], [adres], KBO [..] — "de Verantwoordelijke".
**Verwerker:** [HANDELSNAAM], [adres], KBO [..] — "de Verwerker".

## 1. Voorwerp en duur
De Verwerker verwerkt persoonsgegevens uitsluitend voor rekening van de Verantwoordelijke om de diensten uit de dienstverleningsovereenkomst te leveren, zolang die overeenkomst loopt en daarna enkel voor de terugbezorging/verwijdering (art. 9).

## 2. Beschrijving van de verwerking
| | |
|---|---|
| **Doeleinden** | Beantwoorden en kwalificeren van aanvragen, plannen van afspraken, opvolgen van offertes, opstellen van conceptoffertes, reviewverzoeken, rapportage |
| **Betrokkenen** | Prospecten en klanten van de Verantwoordelijke (meestal particulieren), medewerkers van de Verantwoordelijke |
| **Categorieën gegevens** | Naam, adres, telefoonnummer, e-mail, projectinfo (type werk, afmetingen, budget, timing), foto's van de woning/werf, berichtgeschiedenis, gespreksopnames/transcripties (enkel Pro, AI-telefoonassistent, na melding aan de beller) |
| **Bijzondere categorieën** | Geen. De Verantwoordelijke vraagt geen gezondheids- of andere gevoelige gegevens op via het Systeem. |
| **Bewaartermijn** | Leads zonder opdracht: max. [24] maanden na laatste contact. Gespreksopnames: [30] dagen. Daarna automatisch verwijderd of geanonimiseerd, tenzij de Verantwoordelijke schriftelijk anders vraagt. |

## 3. Verplichtingen van de Verwerker
3.1 Verwerkt enkel op **schriftelijke instructie** van de Verantwoordelijke (de dienstverleningsovereenkomst en configuratie gelden als instructie). Meldt onmiddellijk als een instructie volgens hem inbreuk maakt op de AVG.
3.2 Zorgt dat personen met toegang tot de gegevens **geheimhouding** verplicht zijn.
3.3 Neemt passende **technische en organisatorische maatregelen** (art. 32 AVG), minstens: tweestapsverificatie op alle accounts; versleutelde verbindingen (HTTPS/TLS); toegang op need-to-know-basis; API-sleutels in een kluis, nooit in broncode; dagelijkse back-ups; logging van fouten; hosting bij voorkeur in de EU.
3.4 Helpt de Verantwoordelijke bij verzoeken van betrokkenen (inzage, correctie, wissing, bezwaar) binnen 5 werkdagen na verzoek.
3.5 Helpt bij gegevensbeschermingseffectbeoordelingen en voorafgaande raadplegingen voor zover redelijk.
3.6 Houdt een **register van verwerkingsactiviteiten** bij (art. 30.2 AVG).
3.7 Stelt alle informatie ter beschikking die nodig is om naleving aan te tonen en laat audits toe (max. 1×/jaar, 30 dagen vooraf aangekondigd, op kosten van de Verantwoordelijke tenzij een inbreuk wordt vastgesteld).

## 4. Subverwerkers
4.1 De Verantwoordelijke geeft **algemene toestemming** voor de subverwerkers in bijlage A.
4.2 De Verwerker meldt nieuwe of vervangende subverwerkers minstens 30 dagen vooraf. De Verantwoordelijke kan binnen 14 dagen gemotiveerd bezwaar maken; bij aanhoudend bezwaar mag hij de overeenkomst kosteloos beëindigen.
4.3 De Verwerker legt subverwerkers dezelfde verplichtingen op en blijft aansprakelijk voor hen.

## 5. Doorgifte buiten de EER
Enkel als er een passend doorgiftemechanisme is (adequaatheidsbesluit zoals het EU-VS Data Privacy Framework voor gecertificeerde ondernemingen, of standaardcontractbepalingen). Zie bijlage A.

## 6. Datalekken
De Verwerker meldt een inbreuk in verband met persoonsgegevens **zonder onredelijke vertraging en uiterlijk binnen 24 uur** na ontdekking, met alle informatie die de Verantwoordelijke nodig heeft voor een eventuele melding aan de Gegevensbeschermingsautoriteit (binnen 72 uur) en aan betrokkenen.

## 7. AI
7.1 Persoonsgegevens worden niet gebruikt om AI-modellen van de Verwerker of van derden te **trainen**. De Verwerker gebruikt enkel AI-diensten waarvan de voorwaarden dit uitsluiten voor API-gebruik.
7.2 AI-systemen die rechtstreeks met betrokkenen communiceren, maken duidelijk dat het om AI gaat.

## 8. Aansprakelijkheid
Volgens art. 82 AVG en de aansprakelijkheidsregeling uit de algemene voorwaarden, voor zover wettelijk toegelaten.

## 9. Einde
Bij het einde van de overeenkomst bezorgt de Verwerker op verzoek binnen 30 dagen een export en **wist** hij daarna alle persoonsgegevens (ook bij subverwerkers en in back-ups binnen hun normale rotatietermijn), tenzij een wettelijke bewaarplicht geldt. Hij bevestigt de wissing schriftelijk.

---

## Bijlage A — Subverwerkers (stand [datum])
| Subverwerker | Doel | Locatie gegevens | Doorgiftemechanisme |
|---|---|---|---|
| [Hostinger International Ltd.] | Hosting automatisatieplatform (n8n) | [EU-datacenter — kiezen bij aanmaak] | n.v.t. (EU) |
| [Twilio Ireland Ltd. / WhatsApp-provider] | Sms/WhatsApp | [EU/VS] | [DPF/SCC] |
| [Retell AI, Inc.] (enkel Pro) | AI-telefoonassistent | [VS] | [DPF/SCC — te checken] |
| [AI-modelaanbieder, bv. Anthropic / OpenAI / Mistral] | Tekstgeneratie, offerteconcepten | [EU/VS] | [DPF/SCC] |
| [Google Ireland Ltd.] | E-mail, agenda, documenten | EU/VS | DPF/SCC |
| [HubSpot Ireland Ltd.] (indien CRM bij Verwerker) | CRM | EU (EU-datacenter mogelijk) | SCC |
| [Cal.com / Calendly] | Afspraakplanning | [EU/VS] | [DPF/SCC] |
