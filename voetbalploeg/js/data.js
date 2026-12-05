/* =========================================================
   CLUBGEGEVENS — pas hier alles aan wat op de site komt.
   Naam, wedstrijden, uitslagen, merch en sponsorpakketten.
   ========================================================= */
window.CLUB = {
  naam: "Café FC Heultje",          // TIJDELIJK: vervang door de echte ploegnaam
  korteNaam: "FC Heultje",
  gemeente: "Heultje (Westerlo)",
  opgericht: 2026,
  stamcafe: "Ons stamcafé (naam volgt)",
  email: "info@fcheultje.be",        // TIJDELIJK
  telefoon: "+32 4xx xx xx xx",       // TIJDELIJK
  instagram: "https://instagram.com/",
  facebook: "https://facebook.com/",
  oprichters: [
    { naam: "Diego Verlinden", rol: "Medeoprichter" },
    { naam: "Cisse Van Dyck", rol: "Medeoprichter" },
    { naam: "Senne Boeckx", rol: "Medeoprichter" }
  ]
};

/* Gespeelde wedstrijden. VOORBEELDDATA: vervang tegenstanders en scores
   door de echte uitslagen van de 5 vriendschappelijke wedstrijden.
   thuis: true = wij spelen thuis. */
window.UITSLAGEN = [
  { datum: "2026-09-12", tegenstander: "Tegenstander 1", thuis: true,  wij: null, zij: null, type: "Vriendschappelijk" },
  { datum: "2026-09-26", tegenstander: "Tegenstander 2", thuis: false, wij: null, zij: null, type: "Vriendschappelijk" },
  { datum: "2026-10-10", tegenstander: "Tegenstander 3", thuis: true,  wij: null, zij: null, type: "Vriendschappelijk" },
  { datum: "2026-10-31", tegenstander: "Tegenstander 4", thuis: false, wij: null, zij: null, type: "Vriendschappelijk" },
  { datum: "2026-11-21", tegenstander: "Tegenstander 5", thuis: true,  wij: null, zij: null, type: "Vriendschappelijk" }
];

/* Komende wedstrijden. VOORBEELDDATA. */
window.KALENDER = [
  { datum: "2026-12-19", uur: "19:30", tegenstander: "Nog te bepalen", thuis: true,  plaats: "Terrein Heultje", type: "Vriendschappelijk", tickets: true },
  { datum: "2027-01-16", uur: "19:30", tegenstander: "Nog te bepalen", thuis: false, plaats: "Uitwedstrijd",   type: "Vriendschappelijk", tickets: false },
  { datum: "2027-09-04", uur: "20:00", tegenstander: "Eerste competitiematch", thuis: true, plaats: "Terrein Heultje", type: "Competitie", tickets: true }
];

window.MERCH = [
  { naam: "Thuisshirt 2026–27",   prijs: 45, tekst: "Officieel wedstrijdshirt, met naam en nummer naar keuze.", icoon: "👕", maten: true },
  { naam: "Supporterssjaal",      prijs: 18, tekst: "Gebreide sjaal in clubkleuren. Onmisbaar langs de lijn.", icoon: "🧣", maten: false },
  { naam: "Hoodie",               prijs: 40, tekst: "Warme hoodie met clublogo op de borst.", icoon: "🧥", maten: true },
  { naam: "Pet",                  prijs: 15, tekst: "Geborduurd logo, verstelbaar.", icoon: "🧢", maten: false },
  { naam: "Bierglas",             prijs: 8,  tekst: "Het officiële glas van het stamcafé. Schol!", icoon: "🍺", maten: false },
  { naam: "Sticker­pakket",       prijs: 5,  tekst: "Vijf stickers voor je laptop, auto of fietshelm.", icoon: "⭐", maten: false }
];

window.TICKETS = [
  { naam: "Losse wedstrijd", prijs: 5,  tekst: "Toegang tot één thuiswedstrijd.", extra: ["Staanplaats langs de lijn", "Gratis voor kinderen onder 12"] },
  { naam: "Seizoenskaart",   prijs: 40, tekst: "Alle thuiswedstrijden van het competitieseizoen 2027–28.", extra: ["Alle thuismatchen", "Eerste drankje gratis in het stamcafé", "Naam op de supportersmuur"], uitgelicht: true },
  { naam: "Steunkaart",      prijs: 15, tekst: "Geen tijd om te komen, wel goesting om te steunen?", extra: ["Je steunt de ploeg rechtstreeks", "Uitnodiging voor het seizoensfeest"] }
];

window.SPONSORPAKKETTEN = [
  { naam: "Brons",  prijs: 250,  extra: ["Logo op de website", "Vermelding op sociale media", "2 seizoenskaarten"] },
  { naam: "Zilver", prijs: 750,  extra: ["Alles van Brons", "Reclamebord langs het terrein", "Logo op de trainingskledij", "5 seizoenskaarten"] },
  { naam: "Goud",   prijs: 1500, extra: ["Alles van Zilver", "Logo op het wedstrijdshirt", "Bedrijfsevent met de ploeg", "10 seizoenskaarten"], uitgelicht: true }
];
