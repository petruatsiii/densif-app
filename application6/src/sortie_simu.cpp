#include "sortie_simu.h"

#include <cmath>

using densif6::Etat;

const std::vector<SortieSimu::Grandeur>& SortieSimu::grandeurs() {
  static const std::vector<Grandeur> g = {
      {"T", "température T", "°C", "chaleur"},
      {"M", "humidité M (milieu de la pièce)", "%", "eau"},
      {"Mmoy", "humidité moyenne, bords secs compris", "%", "eau"},
      {"retrait", "retrait de la couche au séchage", "—", "eau"},
      {"aw", "activité de l'eau a<sub>w</sub>", "—", "eau"},
      {"dM", "eau perdue pendant le pas", "points de %", "eau"},
      {"TgL", "Tg de la lignine", "°C", "bois"},
      {"TgH", "Tg des hémicelluloses", "°C", "bois"},
      {"TsL", "T<sup>*</sup> de la lignine", "°C", "bois"},
      {"TsH", "T<sup>*</sup> des hémicelluloses", "°C", "bois"},
      {"logTau", "log<sub>10</sub> τ (temps de mobilité)", "log10(s)", "bois"},
      {"Ew", "module de la paroi E<sub>w</sub>", "MPa", "bois"},
      {"Ew_el", "module élastique de la paroi", "MPa", "bois"},
      {"EN", "module du réseau caoutchouteux E<sub>N</sub>", "MPa", "bois"},
      {"sys", "seuil de la paroi σ<sub>ys</sub>", "MPa", "bois"},
      {"s_c", "contrainte d'effondrement des cellules σ<sub>c</sub>", "MPa", "bois"},
      {"E0", "module des cellules", "MPa", "bois"},
      {"eD", "déformation de densification ε<sub>D</sub>", "—", "bois"},
      {"x", "écrasement des cellules x", "—", "meca"},
      {"eps", "déformation de la couche ε", "—", "meca"},
      {"h", "épaisseur de la couche", "mm", "meca"},
      {"rho", "masse volumique", "kg/m³", "meca"},
      {"memoire", "mémoire élastique non fixée δ", "—", "memoire"},
      {"memoire_stockee", "mémoire élastique stockée δ<sub>s</sub>", "—", "memoire"},
      {"mecanosorption", "déformation de mécanosorption", "—", "memoire"},
      {"logTauFix", "log<sub>10</sub> τ<sub>fix</sub> (temps de fixation)", "log10(s)", "memoire"},
      {"z", "position (épaisseur initiale)", "mm", "meca"},
  };
  return g;
}

std::vector<double> SortieSimu::valeurs(const Etat& e, const QString& nom) {
  auto log10v = [](const std::vector<double>& v) {
    std::vector<double> o(v.size());
    for (size_t i = 0; i < v.size(); ++i) o[i] = v[i] > 0 ? std::log10(v[i]) : NAN;
    return o;
  };
  auto fois = [](const std::vector<double>& v, double k) {
    std::vector<double> o(v);
    for (double& x : o) x *= k;
    return o;
  };
  if (nom == "T") return e.T;
  if (nom == "M") return fois(e.M, 100.0);
  if (nom == "Mmoy") return fois(e.M_moyenne, 100.0);
  if (nom == "retrait") return e.retrait;
  if (nom == "aw") return e.aw;
  if (nom == "dM") return fois(e.dM, 100.0);
  if (nom == "TgL") return e.TgL;
  if (nom == "TgH") return e.TgH;
  if (nom == "TsL") return e.TsL;
  if (nom == "TsH") return e.TsH;
  if (nom == "logTau") return log10v(e.tau);
  if (nom == "Ew") return e.Ew;
  if (nom == "Ew_el") return e.Ew_el;
  if (nom == "EN") return e.EN;
  if (nom == "sys") return e.sys;
  if (nom == "s_c") return e.s_c;
  if (nom == "E0") return e.E0;
  if (nom == "eD") return e.eD;
  if (nom == "x") return e.x;
  if (nom == "eps") return e.eps;
  if (nom == "h") return e.h_mm;
  if (nom == "rho") return e.rho;
  if (nom == "memoire") return e.memoire;
  if (nom == "memoire_stockee") return e.memoire_stockee;
  if (nom == "mecanosorption") return e.mecanosorption;
  if (nom == "logTauFix") return log10v(e.tau_fix);
  if (nom == "z") return e.z_mm;
  if (nom == "h0") return e.h0_mm;
  return {};
}
