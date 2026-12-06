#include "densif/materiau/proprietes_thermiques.hpp"

#include "commun.hpp"

namespace densif::materiau {

double conductivite(double rho0, double M_pct, const Parametres& p) {
  const double G = rho0 / 1000.0;  // gonflement négligé (⚪ HYP de la référence)
  const double M = detail::clip(M_pct, 0.0, 25.0);
  return G * (p.cond_B + p.cond_C * M) + p.cond_A;
}

double chaleur_massique(double T_C, double M_pct, const Parametres& p) {
  const double TK = T_C + 273.15;
  const double M = detail::clip(M_pct, 0.0, 30.0);
  const double c0 = p.c0_a + p.c0_b * TK;
  const double Ac = M * (p.Ac_b1 + p.Ac_b2 * TK + p.Ac_b3 * M);
  const double c = (c0 + 0.01 * M * p.c_eau) / (1.0 + 0.01 * M) + Ac;
  return 1000.0 * c;
}

double diffusivite(double rho0, double M_pct, double T_C, const Parametres& p) {
  const double rho_h = rho0 * (1.0 + M_pct / 100.0);
  return conductivite(rho0, M_pct, p) / (rho_h * chaleur_massique(T_C, M_pct, p));
}

}  // namespace densif::materiau
