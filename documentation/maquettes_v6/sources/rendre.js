// Produit les images des maquettes : node rendre.js (Playwright préinstallé). Échelle 2 pour la lecture.
const { chromium } = require('playwright');
const path = require('path');
const pages = [["accueil.html", "1_accueil.png", ""], ["station.html", "2_station_ramollir.png", ""],
  ["station.html", "2b_station_ramollir_sombre.png", "sombre"], ["simulateur.html", "3_simulateur.png", ""]];
(async () => {
  const b = await chromium.launch();
  const only = process.argv[2];
  for (const [src, out, theme] of pages) {
    if (only && !src.startsWith(only)) continue;
    const p = await b.newPage({ viewport: { width: 1440, height: 900 }, deviceScaleFactor: 2 });
    await p.goto('file://' + path.join(__dirname, src) + (theme ? '#' + theme : ''));
    await p.evaluate(() => document.fonts.ready);
    await p.waitForTimeout(300);
    await p.screenshot({ path: path.join(__dirname, '..', out), fullPage: true });
    console.log(out);
  }
  await b.close();
})();
