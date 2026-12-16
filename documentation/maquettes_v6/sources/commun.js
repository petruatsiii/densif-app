// Maquettes v6 : barre latérale, barre du haut et petit traceur SVG (pour les images seulement, pas l'application).
const ICONES = {
  accueil: '<path d="M3 11l9-7 9 7"/><path d="M5 10v10h14V10"/>',
  decouvrir: '<circle cx="12" cy="12" r="9"/><path d="M15.5 8.5l-2 5-5 2 2-5z"/>',
  parcours: '<circle cx="5" cy="6" r="2"/><circle cx="19" cy="12" r="2"/><circle cx="6" cy="18" r="2"/><path d="M7 6h7a5 5 0 010 6H10a3 3 0 000 6h-2"/>',
  simulateur: '<path d="M4 20V4"/><path d="M4 20h16"/><path d="M7 16c3-1 4-8 7-9s4 3 6 3"/>',
  interieur: '<rect x="4" y="4" width="16" height="16" rx="2"/><path d="M4 9h16M4 14h16"/>',
  donnees: '<ellipse cx="12" cy="6" rx="7" ry="3"/><path d="M5 6v12c0 1.7 3.1 3 7 3s7-1.3 7-3V6"/><path d="M5 12c0 1.7 3.1 3 7 3s7-1.3 7-3"/>',
  constantes: '<path d="M5 6h14M5 12h14M5 18h14"/><circle cx="9" cy="6" r="2"/><circle cx="15" cy="12" r="2"/><circle cx="8" cy="18" r="2"/>',
  validation: '<path d="M5 12l4 4 10-10"/>',
  outils: '<path d="M14 6l4 4-9 9H5v-4z"/><path d="M13 7l4 4"/>',
  suivi: '<circle cx="12" cy="13" r="8"/><path d="M12 9v4l3 2"/><path d="M9 2h6"/>',
  reglages: '<circle cx="12" cy="12" r="3"/><path d="M12 2v3M12 19v3M2 12h3M19 12h3M4.9 4.9l2.1 2.1M17 17l2.1 2.1M4.9 19.1L7 17M17 7l2.1-2.1"/>',
  soleil: '<circle cx="12" cy="12" r="4"/><path d="M12 2v2M12 20v2M2 12h2M20 12h2M5 5l1.5 1.5M17.5 17.5L19 19M5 19l1.5-1.5M17.5 6.5L19 5"/>',
  lune: '<path d="M20 14A8 8 0 1110 4a6 6 0 0010 10z"/>',
  loupe: '<circle cx="11" cy="11" r="6"/><path d="M20 20l-4.5-4.5"/>',
};
function svgIcone(n) { return `<svg viewBox="0 0 24 24">${ICONES[n]}</svg>`; }

function chrome(actif, opts = {}) {
  const items = [["accueil", "Accueil"], ["decouvrir", "Découvrir"], ["parcours", "Parcours"], ["sep"],
    ["simulateur", "Simulateur"], ["interieur", "Intérieur"], ["donnees", "Données"], ["constantes", "Constantes"],
    ["validation", "Validation"], ["sep"], ["outils", "Outils"], ["suivi", "Suivi"]];
  const nav = items.map(([k, l]) => k === "sep" ? '<div class="sep"></div>' :
    `<a class="${k === actif ? "actif" : ""}">${svgIcone(k)}${l}</a>`).join("");
  const sombre = document.body.classList.contains("sombre");
  return `
  <nav class="nav"><div class="logo">d6</div>${nav}<a class="bas">${svgIcone("reglages")}Réglages</a></nav>
  <header class="haut">
    <div class="marque">densif<span>v6.3</span></div>
    <div class="piece"><div class="pastille">H2</div>
      <div><b style="font-weight:600">17.8 % · 130 °C · 20 mm/min · 5 min</b> <span class="code">(D8a.2)</span></div>
      <span class="chev">▾</span><span class="etat"><i></i>calculée</span></div>
    <div class="recherche">${svgIcone("loupe").replace("<svg", '<svg style="width:15px;height:15px;stroke:currentColor;fill:none;stroke-width:1.8"')}
      Rechercher…<kbd>Ctrl K</kbd></div>
    ${opts.niveaux ? `<div class="niveaux"><span ${opts.niveaux === 1 ? 'class="on"' : ""}>Découvrir</span><span ${opts.niveaux === 2 ? 'class="on"' : ""}>Comprendre</span><span ${opts.niveaux === 3 ? 'class="on"' : ""}>Approfondir</span></div>` : ""}
    <div class="icone-btn">${svgIcone(sombre ? "soleil" : "lune")}</div>
  </header>`;
}

// Traceur SVG minimal : axes, grille légère, séries, curseur vertical.
function trace(o) {
  const W = o.w, H = o.h, m = Object.assign({ g: 52, d: 16, h: 30, b: 40 }, o.marges || {});
  const [x0, x1] = o.xr, [y0, y1] = o.yr;
  const X = v => m.g + (v - x0) / (x1 - x0) * (W - m.g - m.d);
  const Y = v => H - m.b - (v - y0) / (y1 - y0) * (H - m.h - m.b);
  let s = `<svg width="${W}" height="${H}" viewBox="0 0 ${W} ${H}">`;
  s += '<g class="grille">' + o.yt.map(v => `<line x1="${m.g}" x2="${W - m.d}" y1="${Y(v)}" y2="${Y(v)}"/>`).join("") + "</g>";
  if (o.zones) for (const z of o.zones) s += `<rect x="${X(z[0])}" y="${m.h}" width="${X(z[1]) - X(z[0])}" height="${H - m.h - m.b}" fill="${z[2]}" opacity="${z[3] ?? .08}"/>`;
  if (o.hline !== undefined) s += `<line x1="${m.g}" x2="${W - m.d}" y1="${Y(o.hline)}" y2="${Y(o.hline)}" stroke="var(--discret)" stroke-dasharray="3 4"/>`;
  s += '<g class="axe">';
  s += `<line x1="${m.g}" x2="${W - m.d}" y1="${H - m.b}" y2="${H - m.b}"/>`;
  s += o.xt.map(v => `<text x="${X(v)}" y="${H - m.b + 17}" text-anchor="middle">${o.fx ? o.fx(v) : v}</text>`).join("");
  s += o.yt.map(v => `<text x="${m.g - 8}" y="${Y(v) + 4}" text-anchor="end">${o.fy ? o.fy(v) : v}</text>`).join("");
  if (o.xl) s += `<text x="${W - m.d}" y="${H - 6}" text-anchor="end">${o.xl}</text>`;
  if (o.yl) s += `<text x="${m.g - 30}" y="${m.h - 14}" text-anchor="start" style="font-weight:600">${o.yl}</text>`;
  s += "</g>";
  for (const se of o.series) {
    if (se.aire) {
      const p = se.x.map((v, i) => `${X(v).toFixed(1)},${Y(se.y[i]).toFixed(1)}`);
      s += `<polygon points="${X(se.x[0])},${Y(y0)} ${p.join(" ")} ${X(se.x[se.x.length - 1])},${Y(y0)}" fill="${se.aire}" opacity=".10"/>`;
    }
    const d = se.x.map((v, i) => `${i ? "L" : "M"}${X(v).toFixed(1)},${Y(se.y[i]).toFixed(1)}`).join("");
    s += `<path d="${d}" fill="none" stroke="${se.c}" stroke-width="${se.l || 2}" ${se.dash ? `stroke-dasharray="${se.dash}"` : ""} stroke-linejoin="round" stroke-linecap="round"/>`;
    if (se.points) for (let i = 0; i < se.x.length; i++) s += `<circle cx="${X(se.x[i])}" cy="${Y(se.y[i])}" r="3.2" fill="${se.c}"/>`;
  }
  if (o.curseur !== undefined) {
    s += `<line x1="${X(o.curseur)}" x2="${X(o.curseur)}" y1="${m.h}" y2="${H - m.b}" stroke="var(--encre)" stroke-width="1.2"/>`;
    s += `<circle cx="${X(o.curseur)}" cy="${m.h}" r="4" fill="var(--encre)"/>`;
  }
  if (o.marques) for (const k of o.marques) s += `<circle cx="${X(k[0])}" cy="${Y(k[1])}" r="5" fill="var(--surface)" stroke="${k[2]}" stroke-width="2.2"/>` +
    (k[3] ? `<text x="${X(k[0]) + (k[4] ?? 9)}" y="${Y(k[1]) + 4 + (k[5] || 0)}" fill="${k[2]}" style="font-size:11.5px;font-weight:600" text-anchor="${(k[4] ?? 9) < 0 ? "end" : (k[4] === 0 ? "middle" : "start")}">${k[3]}</text>` : "");
  return s + "</svg>";
}
