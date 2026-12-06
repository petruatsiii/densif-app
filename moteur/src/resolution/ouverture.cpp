#include "densif/resolution/ouverture.hpp"

#include <algorithm>
#include <cmath>

namespace densif::resolution {
namespace {
std::vector<double> linspace(double a, double b, int n) {  // np.linspace (dernier point exact)
  std::vector<double> y(n);
  const double pas = (b - a) / (n - 1);
  for (int i = 0; i < n; ++i) y[i] = i * pas + a;
  y[n - 1] = b;
  return y;
}
}  // namespace

double kww(double t, double tau, double beta) { return 1.0 - std::exp(-std::pow(std::max(t, 0.0) / tau, beta)); }

double poids_humidite(double M, const ConstantesOuverture& k) {
  if (k.forme_humidite == "aucune") return 1.0;
  const double Mc = k.forme_humidite == "M_plus_Mc" ? k.M_c_pct : 0.0;
  return (M + Mc) / (k.M_ref_pct + Mc);
}

double facteur_humidite(const EtatOuverture& e, const ConstantesOuverture& k) {
  if (k.forme_humidite == "aucune" || e.h0_mm.empty()) return 1.0;
  double sw = 0.0, s = 0.0;
  for (std::size_t i = 0; i < e.h0_mm.size(); ++i) sw += std::max(e.h0_mm[i] * e.eps_couches[i], 0.0);
  if (sw <= 0) return 1.0;
  for (std::size_t i = 0; i < e.h0_mm.size(); ++i)
    s += std::max(e.h0_mm[i] * e.eps_couches[i], 0.0) * poids_humidite(e.M_couches[i], k);
  return s / sw;
}

double g_contact(double aire, const EtatOuverture& e, const ConstantesOuverture& k) {
  const double F_s = k.F_suivi_N;
  const double F_max = e.sigma_max_MPa * aire, F_o = e.sigma_ouv_MPa * aire;
  if (F_max <= F_s * 1.0001) return 1.0;
  return std::max(std::log(std::max(F_o, F_s) / F_s), 0.0) / std::log(F_max / F_s);
}

std::pair<double, double> parts(double aire, const EtatOuverture& e, const ConstantesOuverture& k, double lam) {
  const double u = e.u_bois_mm, r = e.r_ouv;
  const double gi = k.contact_log != 0.0 ? g_contact(aire, e, k) : 1.0;
  const double fh = facteur_humidite(e, k);
  return {lam * u * k.phi * r * gi * fh, lam * u * (1 - k.phi) * std::pow(r, k.q) * fh};
}

CourbesOuverture ouverture_complete(double e0_mm, double aire, const EtatOuverture& e, const ConstantesOuverture& k,
                                    double lam) {
  CourbesOuverture c;
  const double F_s = k.F_suivi_N, F_o = e.sigma_ouv_MPa * aire;
  const auto [Ri, Rd] = parts(aire, e, k, lam);
  if (F_o > F_s && Ri > 0) {
    c.remontee_delta_mm = linspace(0.0, Ri, 41);
    for (double d : c.remontee_delta_mm) c.remontee_F_N.push_back(F_o * std::pow(F_s / F_o, std::pow(d / Ri, 1.0 / k.p)));
  } else {
    c.remontee_delta_mm = {0.0};
    c.remontee_F_N = {F_o};
  }
  c.suivi_t_s = linspace(0.0, k.t_suivi_s, 121);
  for (double t : c.suivi_t_s) c.suivi_delta_mm.push_back(Ri + Rd * kww(t, k.tau, k.beta));
  c.R_mm = Ri + Rd;
  c.instantane_mm = Ri;
  c.differe_suivi_mm = c.suivi_delta_mm.back() - Ri;
  c.epaisseur_fin_suivi_mm = e0_mm - e.u_bois_mm + c.suivi_delta_mm.back();
  c.epaisseur_apres_mm = e0_mm - e.u_bois_mm + Ri + Rd * kww(k.t_suivi_s + k.t_sortie_s, k.tau, k.beta);
  return c;
}

OuvertureCouches ouverture_couches(double rho0, double aire, const std::vector<double>& h0,
                                   const std::vector<double>& eps, const std::vector<double>& M, double s_max,
                                   double s_ouv, const ConstantesOuverture& k) {
  const std::size_t n = h0.size();
  EtatOuverture e;
  for (std::size_t i = 0; i < n; ++i) e.u_bois_mm += h0[i] * eps[i];
  e.r_ouv = s_ouv / std::max(s_max, 1e-9);
  e.sigma_ouv_MPa = s_ouv;
  e.sigma_max_MPa = s_max;
  const double g = k.contact_log != 0.0 ? g_contact(aire, e, k) : 1.0;
  const double r = e.r_ouv, lam = k.lambda;
  const double f_suivi = kww(k.t_suivi_s + k.t_sortie_s, k.tau, k.beta);
  OuvertureCouches o;
  o.M_couches_ouverture = M;
  o.eps_couches_ouverture = eps;
  for (std::size_t i = 0; i < n; ++i) {
    const double R = lam * r * h0[i] * eps[i] * poids_humidite(M[i], k);
    const double Ri = k.phi * g * R;
    const double Rd = (1.0 - k.phi) * R * std::pow(std::max(r, 1e-12), k.q - 1.0);
    const double R_mes = Ri + Rd * f_suivi;
    const double ea = std::max(eps[i] - R_mes / std::max(h0[i], 1e-12), 0.0);
    o.recouvrance_couches_mm.push_back(R_mes);
    o.recouvrance_instantanee_couches_mm.push_back(Ri);
    o.eps_couches_apres.push_back(ea);
    o.h_couches_apres_mm.push_back(h0[i] * (1.0 - ea));
    o.rho_couches_apres_kg_m3.push_back(rho0 / std::max(1.0 - ea, 1e-6));
    o.epaisseur_apres_mm += o.h_couches_apres_mm.back();
  }
  return o;
}

}  // namespace densif::resolution
