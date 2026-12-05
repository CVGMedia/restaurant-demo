(function () {
  const C = window.CLUB;
  const paginas = [
    ["index.html", "Home"],
    ["wedstrijden.html", "Wedstrijden"],
    ["over-ons.html", "Over ons"],
    ["merchandise.html", "Merch"],
    ["bedrijven.html", "Bedrijven"],
    ["contact.html", "Contact"],
    ["tickets.html", "Tickets", "cta"]
  ];
  const huidig = location.pathname.split("/").pop() || "index.html";

  // Header
  const header = document.getElementById("header");
  if (header) {
    header.className = "site-header";
    header.innerHTML = `
      <div class="wrap">
        <a class="merk" href="index.html"><img src="img/logo.png" alt="Logo ${C.naam}"><span>${C.korteNaam}</span></a>
        <button class="menu-knop" aria-label="Menu" aria-expanded="false">☰</button>
        <ul class="nav">${paginas.map(([h, t, k]) =>
          `<li><a href="${h}" class="${h === huidig ? "actief" : ""} ${k || ""}">${t}</a></li>`).join("")}</ul>
      </div>`;
    const knop = header.querySelector(".menu-knop"), nav = header.querySelector(".nav");
    knop.addEventListener("click", () => {
      nav.classList.toggle("open");
      knop.setAttribute("aria-expanded", nav.classList.contains("open"));
    });
  }

  // Footer
  const footer = document.getElementById("footer");
  if (footer) {
    footer.className = "site-footer";
    footer.innerHTML = `
      <div class="wrap">
        <div class="kolommen">
          <div><h4>${C.naam}</h4><p>Cafévoetbalploeg uit ${C.gemeente}, opgericht in ${C.opgericht}. Van het stamcafé naar de competitie, met grote ambities.</p></div>
          <div><h4>Navigatie</h4><ul>${paginas.map(([h, t]) => `<li><a href="${h}">${t}</a></li>`).join("")}</ul></div>
          <div><h4>Volg ons</h4><ul>
            <li><a href="${C.instagram}" target="_blank" rel="noopener">Instagram</a></li>
            <li><a href="${C.facebook}" target="_blank" rel="noopener">Facebook</a></li>
            <li><a href="mailto:${C.email}">${C.email}</a></li></ul></div>
        </div>
        <div class="onder"><span>© ${new Date().getFullYear()} ${C.naam}</span><span>Gemaakt met ⚽ en 🍺 in Heultje</span></div>
      </div>`;
  }

  // Volgende match: balk bovenaan elke pagina
  const nu = new Date();
  const start = m => new Date(`${m.datum}T${m.uur || "00:00"}:00`);
  const volgende = window.KALENDER.filter(m => start(m) > nu).sort((a, b) => start(a) - start(b))[0];
  window.VOLGENDE = volgende;
  window.startVan = start;
  if (volgende && header) {
    const d = start(volgende);
    const dag = d.toLocaleDateString("nl-BE", { weekday: "long", day: "numeric", month: "long" });
    const balk = document.createElement("div");
    balk.className = "volgende";
    balk.innerHTML = `<div class="wrap">
      <b>⚽ Volgende match: ${C.korteNaam} – ${volgende.tegenstander}</b>
      <span>${dag} om ${volgende.uur.replace(":", "u")}${volgende.plaats ? " · " + volgende.plaats : ""}</span>
      <span class="aftel" data-aftel></span>
      ${volgende.tickets ? `<a href="tickets.html">Tickets</a>` : ""}</div>`;
    header.before(balk);
  }
  const tik = () => {
    if (!volgende) return;
    let ms = start(volgende) - new Date();
    if (ms < 0) ms = 0;
    const dd = Math.floor(ms / 864e5), uu = Math.floor(ms / 36e5) % 24, mm = Math.floor(ms / 6e4) % 60, ss = Math.floor(ms / 1e3) % 60;
    document.querySelectorAll("[data-aftel]").forEach(el => el.textContent = `nog ${dd}d ${uu}u ${mm}m`);
    document.querySelectorAll("[data-klok]").forEach(el => el.innerHTML =
      [[dd, "dagen"], [uu, "uur"], [mm, "min"], [ss, "sec"]].map(([v, l]) => `<div><b>${v}</b><small>${l}</small></div>`).join(""));
  };
  window.addEventListener("DOMContentLoaded", () => { tik(); setInterval(tik, 1000); });

  // Helpers
  const MAANDEN = ["jan", "feb", "mrt", "apr", "mei", "jun", "jul", "aug", "sep", "okt", "nov", "dec"];
  const datum = s => { const d = new Date(s + "T12:00:00"); return { dag: d.getDate(), maand: MAANDEN[d.getMonth()], jaar: d.getFullYear(),
    lang: d.toLocaleDateString("nl-BE", { weekday: "long", day: "numeric", month: "long", year: "numeric" }) }; };
  const teams = m => m.thuis == null
    ? `<span class="wij">${C.korteNaam}</span> – ${m.tegenstander}`
    : m.thuis
    ? `<span class="wij">${C.korteNaam}</span> – ${m.tegenstander}`
    : `${m.tegenstander} – <span class="wij">${C.korteNaam}</span>`;
  const badge = m => `<span class="badge ${m.type === "Competitie" ? "competitie" : ""}">${m.type}</span>`;
  const resultaat = m => m.wij == null ? null : m.wij > m.zij ? "W" : m.wij < m.zij ? "V" : "G";

  window.renderKalender = (el, max) => {
    const lijst = window.KALENDER.slice(0, max || 99);
    el.innerHTML = lijst.map(m => { const d = datum(m.datum); return `
      <div class="match">
        <div class="dag"><b>${d.dag}</b><span>${d.maand} ${d.jaar}</span></div>
        <div><div class="teams">${teams(m)}</div>
          <div class="info">${badge(m)}${d.lang} · ${m.uur} · ${m.plaats}</div></div>
        <div>${m.tickets ? `<a class="knop knop-goud" href="tickets.html">Tickets</a>` : `<span class="badge">${m.thuis == null ? "Info volgt" : m.thuis ? "Thuis" : "Uit"}</span>`}</div>
      </div>`; }).join("") || "<p>Nog geen wedstrijden gepland.</p>";
  };

  window.renderUitslagen = (el, max) => {
    const lijst = [...window.UITSLAGEN].reverse().slice(0, max || 99);
    const open = lijst.some(m => m.wij == null) ? `<div class="let-op">De exacte uitslagen worden binnenkort aangevuld.</div>` : "";
    el.innerHTML = open + lijst.map(m => { const d = datum(m.datum), r = resultaat(m);
      const score = r ? (m.thuis ? `${m.wij} – ${m.zij}` : `${m.zij} – ${m.wij}`) : "– : –";
      return `
      <div class="match">
        <div class="dag"><b>${d.dag}</b><span>${d.maand} ${d.jaar}</span></div>
        <div><div class="teams">${teams(m)}</div><div class="info">${badge(m)}${m.thuis ? "Thuis" : "Uit"}</div></div>
        <div class="score ${r || ""}">${score}</div>
      </div>`; }).join("");
  };

  window.stats = () => {
    const u = window.UITSLAGEN, bekend = u.filter(m => m.wij != null);
    return { gespeeld: u.length,
      gewonnen: bekend.filter(m => m.wij > m.zij).length,
      goals: bekend.reduce((s, m) => s + m.wij, 0),
      bekend: bekend.length };
  };

  // Formulieren: demo-afhandeling (nog geen backend gekoppeld)
  document.querySelectorAll("form[data-demo]").forEach(f => f.addEventListener("submit", e => {
    e.preventDefault();
    const ok = f.parentElement.querySelector(".bedankt");
    if (ok) { ok.style.display = "block"; ok.scrollIntoView({ behavior: "smooth", block: "center" }); }
    f.reset();
  }));
})();
