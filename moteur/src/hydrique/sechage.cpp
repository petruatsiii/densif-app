#include "densif/hydrique/sechage.hpp"

#include <algorithm>
#include <cmath>
#include <limits>
#include <stdexcept>

#include "../materiau/commun.hpp"
#include "densif/thermique/conduction.hpp"

namespace densif::hydrique {

double p_sat_kPa(double T) {
  if (T < 99.0) return 0.133322 * std::pow(10.0, 8.07131 - 1730.63 / (233.426 + T));
  return 0.133322 * std::pow(10.0, 8.14019 - 1810.94 / (244.485 + T));
}

double M_isotherme(double h, double T_C) {
  const double T = 1.8 * std::min(T_C, 100.0) + 32.0;
  const double W = 330.0 + 0.452 * T + 0.00415 * T * T;
  const double K = 0.791 + 4.63e-4 * T - 8.44e-7 * T * T;
  const double K1 = 6.34 + 7.75e-4 * T - 9.35e-5 * T * T;
  const double K2 = 1.09 + 2.84e-2 * T - 9.04e-5 * T * T;
  const double Kh = K * h;
  return 1800.0 / W *
         (Kh / (1.0 - Kh) + (K1 * Kh + 2.0 * K1 * K2 * Kh * Kh) / (1.0 + K1 * Kh + K1 * K2 * Kh * Kh));
}

double M_equilibre_vapeur_atm(double T) {
  if (!(T > T_EBULLITION_C)) return std::numeric_limits<double>::infinity();
  const double h = detail::clip(P_ATM_KPA / p_sat_kPa(std::max(T, T_EBULLITION_C + 1e-6)), 0.0, 0.999);
  return M_isotherme(h, T);
}

double temps_echappement_s(double W_mm, double L_mm, double D_v) {
  const double W = W_mm * 1e-3, L = L_mm * 1e-3;
  const double pi = 3.141592653589793;
  return 1.0 / (std::pow(pi, 2.0) * D_v * (1.0 / std::pow(W, 2.0) + 1.0 / std::pow(L, 2.0)));
}

double chaleur_latente_J_kg(double T_C) { return (2501.0 - 2.42 * T_C) * 1000.0; }

double facteur_porosite(double eps, double eps_D, double exposant) {
  const double x = detail::clip((eps_D - eps) / eps_D, 0.0, 1.0);
  const double f = exposant == 2.0 ? x * x : std::pow(x, exposant);
  return std::max(f, 1e-6);
}

double activite_eau(double M, double T, int iterations) {
  double lo = 0.0, hi = 0.999;
  const bool sature = M >= M_isotherme(hi, T);
  for (int i = 0; i < iterations; ++i) {
    const double mi = 0.5 * (lo + hi);
    if (M_isotherme(mi, T) < M)
      lo = mi;
    else
      hi = mi;
  }
  return sature ? 1.0 : 0.5 * (lo + hi);
}

double rho_vapeur_sat(double T) { return p_sat_kPa(T) * 1e3 * 0.018015 / (8.314 * (T + 273.15)); }

double conductivite_vapeur(double T, double M, double ouvert, double D_vt) {
  if (D_vt <= 0) return 0.0;
  const double drho = rho_vapeur_sat(T + 0.5) - rho_vapeur_sat(T - 0.5);
  return chaleur_latente_J_kg(T) * D_vt * activite_eau(M, T) * drho * ouvert;
}

double pression_pores_MPa(double T, double M, double eps, double eps_D, double biot) {
  if (biot <= 0) return 0.0;
  const double pv = activite_eau(M, T) * p_sat_kPa(T);
  const double sur = std::max(pv - P_ATM_KPA, 0.0) / 1000.0;
  return biot * sur * (1.0 - facteur_porosite(eps, eps_D));
}

double secher(thermique::Plaque& pl, const materiau::Parametres& p, double dt_s, const std::vector<double>& tau) {
  const std::size_t n = pl.T_C.size();
  if (tau.size() != n) throw std::invalid_argument("secher : une valeur de tau par couche");
  std::vector<double> exces(n);
  for (std::size_t i = 0; i < n; ++i) exces[i] = std::max(pl.M[i] - M_equilibre_vapeur_atm(pl.T_C[i]), 0.0);
  if (std::any_of(tau.begin(), tau.end(), [](double t) { return t > 0; }))
    for (std::size_t i = 0; i < n; ++i) exces[i] = exces[i] * (1.0 - std::exp(-dt_s / std::max(tau[i], 1e-12)));
  if (std::none_of(exces.begin(), exces.end(), [](double x) { return x > 0; })) return 0.0;
  const std::vector<double> C = thermique::capacite_J_m2K(pl, &p, nullptr);
  const std::vector<double> m0 = pl.m0_kg_m2();
  double evapore = 0.0;
  for (std::size_t i = 0; i < n; ++i) {
    const double L = chaleur_latente_J_kg(pl.T_C[i]);
    const double dM_max = C[i] * std::max(pl.T_C[i] - T_EBULLITION_C, 0.0) * 100.0 / (m0[i] * L);
    const double dM = std::min(exces[i], dM_max);
    pl.T_C[i] = pl.T_C[i] - m0[i] * dM / 100.0 * L / C[i];
    pl.M[i] = pl.M[i] - dM;
    evapore += m0[i] * dM / 100.0;
  }
  return evapore;
}

}  // namespace densif::hydrique
