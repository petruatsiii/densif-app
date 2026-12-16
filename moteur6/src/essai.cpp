#include "densif6/essai.hpp"

#include <cstdio>

namespace densif6 {

namespace {
// printf puis point décimal quelle que soit la locale (l'interface Qt peut régler LC_NUMERIC en français).
std::string fmt(const char* f, double x) {
  char b[64];
  std::snprintf(b, sizeof b, f, x);
  std::string s(b);
  for (char& c : s)
    if (c == ',') c = '.';
  return s;
}
}  // namespace

Essai essai_libre(const std::string& nom, double e0_mm, double L0_mm, double W0_mm, double rho0, double M0_pct,
                  double T_initiale_C, double T_plateaux_C, double v_mm_min, double t_maintien_min,
                  double taux_compression, const std::string& H) {
  Essai e;
  e.code = nom;
  e.echantillon = "libre";
  e.phase = "libre";
  e.H = H;
  e.T_plateaux_C = T_plateaux_C;
  e.T_initiale_C = T_initiale_C;
  e.v_mm_min = v_mm_min;
  e.t_maintien_min = t_maintien_min;
  e.e0_mm = e0_mm;
  e.L0_mm = L0_mm;
  e.W0_mm = W0_mm;
  e.M0_pct = M0_pct;
  e.rho0 = rho0;
  e.M0_source = "données libres";
  e.taux_compression = taux_compression;
  e.utilisable = true;
  e.etiquette = etiquette(e, true, false);
  e.etiquette_courte = etiquette(e, false, true);
  return e;
}

std::string etiquette(const Essai& e, bool avec_code, bool courte) {
  const std::string M = e.M0_pct ? fmt("%.1f", *e.M0_pct) + " %" : "? %";
  const std::string v = fmt("%g", e.v_mm_min) + " mm/min";
  const std::string tm = courte ? fmt("%g", e.t_maintien_min) + " min" : "maintien " + fmt("%g", e.t_maintien_min) + " min";
  std::string txt;
  if (courte)
    txt = e.H + " " + M + " · " + fmt("%.0f", e.T_plateaux_C) + " °C · " + v + " · " + tm;
  else
    txt = e.H + " " + M + " · " + fmt("%.0f", e.T_plateaux_C) + " °C (pièce à " + fmt("%.0f", e.T_initiale_C) +
          " °C) · " + v + " · " + tm;
  return avec_code ? txt + " (" + e.code + ")" : txt;
}

}  // namespace densif6
