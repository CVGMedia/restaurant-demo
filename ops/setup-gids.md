# Setup-gids — VPS + n8n, Twilio, domeinen & mailboxen

> Goedgekeurd door Cis op 7/12/2026. **Cis doet de betalingen en wachtwoorden**; Claude doet daarna de configuratie.
> Bewaar alle wachtwoorden in een wachtwoordmanager (Bitwarden is gratis). **Nooit** in deze repo of in de chat plakken.
> Prijzen excl. btw, nagekeken 7/12/2026 — check op de bestelpagina.

---

## A. Hostinger VPS met n8n (±€5,49/maand, vooraf betaald) — ±20 min

1. Log in op hPanel (Hostinger) → **VPS** → **KVM 1** kiezen.
   - Looptijd: 12 of 24 maanden (de lage prijs vraagt vooruitbetaling; bij verlenging duurder — noteer de vervaldatum).
2. Tijdens de setup:
   - **Datacenter: kies een EU-locatie** (bv. Nederland/Frankrijk/Duitsland/Litouwen) → nodig voor de GDPR-belofte aan klanten.
   - **OS-template: "Ubuntu 24.04 with n8n"** (de gewone, niet "queue mode" — die heeft u pas nodig bij veel klanten).
   - Root-wachtwoord: sterk, in de wachtwoordmanager.
3. Na installatie: VPS-overzicht → **Manage App** → n8n opent → maak het **admin-account** aan (eigen e-mail + sterk wachtwoord). Zet in n8n meteen **tweestapsverificatie** aan (Settings → Personal → 2FA).
4. **Eigen subdomein** (aanbevolen, kan later): in de DNS van cvgmedia.be een A-record `n8n` → IP van de VPS. Zeg het mij, dan geef ik u de exacte aanpassing voor de Docker-config (HTTPS-certificaat).
5. **Stuur mij:** de URL van uw n8n (bv. `https://n8n.cvgmedia.be` of het Hostinger-adres). **Géén wachtwoord.** Daarna maakt u in n8n een API-sleutel (Settings → n8n API → Create) en plakt u die **niet in de chat** — ik leg uit hoe we die veilig koppelen.

## B. Twilio (sms) — ±30 min + 1–3 werkdagen goedkeuring

⚠️ Belgische realiteit: een afzendernaam ("KempenKlimaat") wordt in België vaak vervangen of is niet betrouwbaar. U heeft een **Belgisch gsm-nummer** nodig, en daarvoor vraagt Twilio een **regulatory bundle** (identiteitsbewijs + Belgisch adres, voor bedrijven ook ondernemingsgegevens). Reken 1–3 werkdagen voor goedkeuring.

1. Maak een account op twilio.com (zakelijk e-mailadres). Zet **2FA** aan.
2. **Upgrade** het account (proefaccount kan enkel naar geverifieerde nummers sturen — voor demo's bij prospects moet u upgraden). Laad **€20** op. Zet **auto-recharge UIT** en een **gebruiksalarm** op €15 (Console → Billing → Usage triggers).
3. Phone Numbers → Buy a number → land **Belgium**, type **Mobile**, met **SMS**. Volg de wizard voor de **regulatory bundle** (als particulier of als onderneming als CVG Media al in de KBO staat).
4. Kost: nummer ±enkele euro/maand + ±€0,10 per sms-segment naar België (één antwoord van 280 tekens = 2 segmenten ≈ €0,20). Check de actuele prijs op twilio.com/en-us/sms/pricing/be.
5. In n8n: **Credentials → New → Twilio API** → Account SID + Auth Token uit de Twilio-console invullen (u doet dit zelf, ik zie ze nooit).
6. **Stuur mij:** het Twilio-nummer (bv. +32 4xx xx xx xx) — dat is geen geheim.

Alternatief later: WhatsApp via Meta Cloud API (vraagt Meta-bedrijfsverificatie) — pas na de eerste klanten.

## C. Merknaam → domeinen → mailboxen → warm-up

**Eerst kiezen: merknaam** (zie `docs/merknamen.md`). Hieronder met *Offertemotor* als voorbeeld.

### C1. Domeinen (±€10–15/jaar per stuk)
1. Check op [dnsbelgium.be](https://www.dnsbelgium.be) en bij Hostinger of vrij zijn:
   - **Hoofddomein:** `offertemotor.be` (website — hier wordt NOOIT koud van gemaild)
   - **2 verzenddomeinen**, bv. `offertemotor.eu` en `offertemotor.com` (of `getoffertemotor.be`)
2. Koop ze bij Hostinger (u heeft daar al een account). **Whois-privacy** aan waar mogelijk.
3. Laat de verzenddomeinen **doorverwijzen naar het hoofddomein** (zodat wie erop klikt uw site ziet).

### C2. Mailboxen — Google Workspace Business Starter (±€8,10 flex of €6,80 jaar, per mailbox)
1. Google Workspace aanmaken op het **eerste verzenddomein**; het tweede domein toevoegen als **secundair domein** (dan betaalt u per gebruiker, niet per domein).
2. **3 mailboxen** (gebruikers), bv.:
   - `cis@offertemotor.eu`
   - `cis.vangestel@offertemotor.com`
   - `c.vangestel@offertemotor.eu`
   Zelfde naam en foto, handtekening met uw echte gegevens + KBO-nummer.
3. DNS-records (in Hostinger DNS, per verzenddomein) — ik controleer ze voor u zodra ze erin staan:
   - **SPF:** `v=spf1 include:_spf.google.com ~all`
   - **DKIM:** in Google Admin → Apps → Gmail → Authenticate email → genereren → TXT-record toevoegen → "Start authentication"
   - **DMARC:** TXT op `_dmarc` → `v=DMARC1; p=none; rua=mailto:<uw-adres>`
   - **MX:** de Google-MX-records
4. Elke mailbox: inloggen, 2FA aan, een paar echte mails sturen/ontvangen.

### C3. Instantly Growth (±$47/maand) — warm-up
1. Account op instantly.ai → Growth-plan (maandelijks).
2. De 3 mailboxen koppelen (Google OAuth) → **warm-up AAN** voor alle 3. Geen campagnes versturen tijdens de eerste **2–3 weken**.
3. Instellingen per mailbox: max. **30 mails/dag** na warm-up (3 × 30 × ±21 werkdagen ≈ 1.900/maand — past bij het plan), tracking van opens **uit** (beter voor deliverability), custom tracking domain niet nodig.
4. Unsubscribe-link + voettekst met bedrijfsgegevens instellen (wettelijk verplicht).

### C4. Wat het samen kost (per maand, excl. btw)
| Post | Kost |
|---|---|
| VPS (KVM 1, vooruitbetaald) | ±€5,50 |
| Twilio nummer + sms demo's | ±€5–15 |
| 2 verzenddomeinen + hoofddomein | ±€3 |
| 3 mailboxen Workspace | ±€20–25 |
| Instantly Growth | ±€41 |
| **Totaal** | **±€75–90** + Claude Pro €22 → ruim binnen €300 |

---

## Volgorde (aanbevolen)
1. **Vandaag/morgen:** merknaam kiezen → domeinen kopen → Workspace + Instantly-warm-up starten (de warm-up is het langste wachtwerk).
2. **Deze week:** VPS + n8n → URL aan mij.
3. **Deze week:** Twilio-account + bundle indienen (wachttijd loopt parallel).
4. Zodra n8n + Twilio er zijn: ik importeer W0/W1/W2 (staan klaar in `product/workflows/`), we testen samen op uw gsm, en de demosite verstuurt echte sms'en.
