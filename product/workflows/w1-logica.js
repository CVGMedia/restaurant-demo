// W1 Speed-to-lead — logica van de Code-node "Bericht opstellen" (n8n, mode: runOnceForEachItem).
// Pas CONFIG aan per klant. Geen geheimen hierin: Twilio-sleutels staan in n8n-credentials.
const CONFIG = {
  bedrijf: "Kempen Klimaattechniek",
  zaakvoerder: "Jan",
  reactiebelofte: "vandaag nog",
  planningslink: "",                 // bv. https://cal.com/... — leeg = geen link
  meldingNaar: ["+32470000000"],     // gsm('s) van de aannemer
};
const VRAGEN = {
  warmtepomp: "weet u ongeveer het bouwjaar van de woning, en heeft u radiatoren of vloerverwarming?",
  airco: "over hoeveel ruimtes gaat het, en is het voor koelen, verwarmen of allebei?",
  thuisbatterij: "heeft u al zonnepanelen, en weet u ongeveer hoeveel kWp ze hebben?",
  ventilatie: "gaat het om een renovatie of nieuwbouw, en is er al een ventilatiesysteem aanwezig?",
  onderhoud: "over welk toestel gaat het (merk/type), en is het dringend?",
  ramen: "over hoeveel ramen of deuren gaat het ongeveer, en welk materiaal verkiest u?",
  dak: "gaat het om een plat of hellend dak, en is er een lek of gaat het om renovatie?",
  _standaard: "wanneer bent u het best bereikbaar?",
};
const OMSCHRIJVING = { warmtepomp: "een warmtepomp", airco: "een airco", thuisbatterij: "een thuisbatterij",
  ventilatie: "ventilatie", onderhoud: "onderhoud of een herstelling", ramen: "ramen of deuren", dak: "dakwerken" };

function normaliseerGsm(ruw) {
  let n = String(ruw || "").replace(/[^\d+]/g, "");
  if (n.startsWith("00")) n = "+" + n.slice(2);
  if (n.startsWith("0")) n = "+32" + n.slice(1);
  if (/^4\d{8}$/.test(n)) n = "+32" + n;
  const geldig = /^\+324\d{8}$/.test(n) || /^\+316\d{8}$/.test(n); // BE/NL mobiel
  return { nummer: n, geldig };
}
const schoon = s => String(s || "").replace(/[<>]/g, "").trim().slice(0, 200);

function maakBericht(body, ontvangenOp) {
  const voornaam = schoon(body.voornaam).split(" ")[0] || "";
  const type = String(body.type || "").toLowerCase();
  const gsm = normaliseerGsm(body.gsm || body.telefoon);
  const gemeente = schoon(body.gemeente);
  const wat = OMSCHRIJVING[type] ? ` voor ${OMSCHRIJVING[type]}${gemeente ? " in " + gemeente : ""}` : "";
  const vraag = VRAGEN[type] || VRAGEN._standaard;
  const plan = CONFIG.planningslink ? ` Of plan meteen een plaatsbezoek in: ${CONFIG.planningslink}` : "";
  const bericht = `Dag${voornaam ? " " + voornaam : ""}, bedankt voor uw aanvraag${wat}. ${CONFIG.zaakvoerder} neemt ${CONFIG.reactiebelofte} persoonlijk contact met u op. Om dat goed voor te bereiden: ${vraag}${plan} — ${CONFIG.zaakvoerder}, ${CONFIG.bedrijf} (digitale assistent)`;
  const melding = `Nieuwe aanvraag: ${schoon(body.voornaam)} ${schoon(body.naam)}${gemeente ? " (" + gemeente + ")" : ""} — ${OMSCHRIJVING[type] || type || "onbekend"}. ${schoon(body.bericht) ? '"' + schoon(body.bericht) + '" ' : ""}Bel: ${gsm.nummer || "geen nummer"}. Antwoord verstuurd: ${gsm.geldig ? "ja (sms)" : "NEE — ongeldig gsm-nummer, bel zelf"}`;
  return { lead: { voornaam, naam: schoon(body.naam), gemeente, type, gsm: gsm.nummer, gsm_geldig: gsm.geldig,
      bericht_klant: schoon(body.bericht), bron: schoon(body.bron) || "websiteformulier", ontvangen_op: ontvangenOp },
    sms_klant: bericht, sms_aannemer: melding, melding_naar: CONFIG.meldingNaar };
}
if (typeof module !== "undefined") module.exports = { maakBericht, normaliseerGsm };
