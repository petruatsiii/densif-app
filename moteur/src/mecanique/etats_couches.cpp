#include "densif/mecanique/etats_couches.hpp"

#include <algorithm>
#include <cmath>
#include <stdexcept>

#include "densif/materiau/paroi.hpp"
#include "densif/materiau/solide_cellulaire.hpp"

namespace densif::mecanique {

std::vector<double> moyenne_non_locale(const std::vector<double>& x, const std::vector<double>& h, double l_mm,
                                       bool* modifie) {
  if (modifie) *modifie = false;
  if (l_mm <= 0 || h.empty() || x.size() < 2) return x;
  const std::size_t n = x.size();
  std::vector<double> z(n), r(n);
  double c = 0.0;
  for (std::size_t i = 0; i < n; ++i) {
    c += h[i];
    z[i] = c - 0.5 * h[i];
  }
  const double s = l_mm / std::sqrt(12.0);
  for (std::size_t i = 0; i < n; ++i) {
    double num = 0.0, den = 0.0;
    for (std::size_t j = 0; j < n; ++j) {
      const double u = (z[i] - z[j]) / s;
      const double w = std::exp(-0.5 * (u * u)) * h[j];
      num += w * x[j];
      den += w;
    }
    r[i] = num / den;
  }
  if (modifie) *modifie = true;
  return r;
}

double eps_D(double rho_rel, const materiau::Parametres& p) { return 1.0 - p.alpha_densification * rho_rel; }

double eps_1(double rho_rel, const materiau::Parametres& p) {
  return eps_D(rho_rel, p) * (1.0 - std::pow(p.D_densification, -1.0 / p.exposant_densification));
}

double facteur_densification(double eps, double rho_rel, const materiau::Parametres& p) {
  const double eD = eps_D(rho_rel, p);
  const double e = std::min(std::max(eps, 0.0), eD - 1e-4);
  return std::max(1.0, std::pow(eD / (eD - e), p.exposant_densification) / p.D_densification);
}

EtatsCouches etats_couches(const std::vector<double>& T, const std::vector<double>& M, double rho_rel,
                           const materiau::Parametres& p, const std::vector<double>& h_mm,
                           const std::vector<double>& Mg) {
  using materiau::module_elastique;
  using materiau::module_paroi;
  const std::size_t n = T.size();
  if (M.size() != 1 && M.size() != n) throw std::invalid_argument("etats_couches : une humidité par couche");
  if (!Mg.empty() && Mg.size() != 1 && Mg.size() != n)
    throw std::invalid_argument("etats_couches : M_gonflement, une valeur par couche");
  auto Mi = [&](std::size_t i) { return M.size() == 1 ? M[0] : M[i]; };
  std::vector<double> Es(n), E(n), sc(n);
  for (std::size_t i = 0; i < n; ++i) {
    Es[i] = module_paroi(T[i], Mi(i), p);
    E[i] = module_elastique(Es[i], rho_rel, p);
    sc[i] = materiau::contrainte_effondrement(Es[i], rho_rel, p);
  }
  const double Es_v = p.en_place.Es_v_MPa;
  if (p.psi != 1.0)  // E4g : module instantané
    for (std::size_t i = 0; i < n; ++i) E[i] = module_elastique(Es_v * std::pow(Es[i] / Es_v, p.psi), rho_rel, p);
  if (p.psi_r != 1.0) {  // E6 : module instantané dans la zone de transition
    materiau::Parametres q = p;
    q.en_place.s_r = 0.0;
    for (std::size_t i = 0; i < n; ++i) {
      const double Es_g = module_paroi(T[i], Mi(i), q);
      E[i] = module_elastique(std::pow(Es_g, 1.0 - p.psi_r) * std::pow(Es[i], p.psi_r), rho_rel, p);
    }
  }
  EtatsCouches et;
  if (p.s_E_present || p.s_rE_present) {  // E14 : pentes propres au module élastique
    if (!p.module_effondre_elastique) et.E_r = E;
    materiau::Parametres q = p;
    if (p.s_E_present && q.en_place.s_calibree) q.en_place.s = -p.s_E;
    if (p.s_rE_present) q.en_place.s_r = p.s_rE;
    for (std::size_t i = 0; i < n; ++i) E[i] = module_elastique(module_paroi(T[i], Mi(i), q), rho_rel, p);
  }
  const double D = p.D_densification;
  const double chi = p.exposant_contact_paroi;
  if (chi != 1.0) {  // E4f : contact des parois moins sensible à la transition vitreuse
    et.b_dens.resize(n);
    for (std::size_t i = 0; i < n; ++i) et.b_dens[i] = sc[i] / D * std::pow(Es_v / Es[i], 1.0 - chi);
  }
  bool non_local = false;
  std::vector<double> sc_nl = moyenne_non_locale(sc, h_mm, p.longueur_bande_mm, &non_local);
  if (et.b_dens.empty() && non_local) {
    et.b_dens.resize(n);
    for (std::size_t i = 0; i < n; ++i) et.b_dens[i] = sc[i] / D;
  }
  std::vector<double> eD(n, eps_D(rho_rel, p));
  if (p.gonflement_paroi) {  // E4b/E4g : l'eau liée gonfle la paroi
    for (std::size_t i = 0; i < n; ++i) {
      const double Mgi = Mg.empty() ? Mi(i) : (Mg.size() == 1 ? Mg[0] : Mg[i]);
      const double Mc = std::min(Mgi, p.M_saturation_parois_pct);
      eD[i] = 1.0 - p.alpha_densification * rho_rel * (1.0 + Mc / 100.0 * p.rho_paroi / 1000.0);
    }
  }
  if (p.chi_D != 0.0)  // E13 : paroi ramollie, repliement plus compact
    for (std::size_t i = 0; i < n; ++i) eD[i] = 1.0 - (1.0 - eD[i]) * std::pow(Es_v / std::max(Es[i], 1e-6), p.chi_D);
  et.E = std::move(E);
  et.sc = std::move(sc_nl);
  et.eD = std::move(eD);
  et.m = p.exposant_densification;
  et.D = D;
  et.delta = p.dispersion_effondrement;
  et.rho_rel = rho_rel;
  et.alpha = p.alpha_densification;
  et.dispersion = p.dispersion_densite;
  et.loi = p.loi_densification;
  et.beta = p.beta_effondrement;
  et.pic = p.pic_effondrement;
  et.l_bande_mm = p.longueur_bande_mm;
  et.fermeture_lumens = p.fermeture_lumens;
  et.eps_t = p.eps_t_effondrement;
  return et;
}

}  // namespace densif::mecanique
