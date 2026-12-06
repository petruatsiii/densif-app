#include "densif/materiau/paroi.hpp"

#include <cmath>
#include <stdexcept>

#include "commun.hpp"
#include "densif/materiau/tg.hpp"

namespace densif::materiau {

double module_constituant(double T_C, double M_pct, Constituant c, const Parametres& p) {
  const int i = static_cast<int>(c);
  const double E_g_ref = p.E_sec_MPa[i], E_r = p.E_caoutchouc_MPa[i], M_ref = p.M_ref_pct[i];
  const double Ts_ref = p.T_ref_C - Tg(M_ref, c, p);
  const double Ts = T_C - Tg(M_pct, c, p);
  const double s = p.pente_vitreuse_par_C, w = p.largeur_transition_C;
  const double lnEg = std::log(E_g_ref) + s * (Ts - Ts_ref);
  const double S = 1.0 / (1.0 + std::exp(detail::clip(Ts / w, -60.0, 60.0)));
  const double lnE = std::log(E_r) + (std::max(lnEg, std::log(E_r)) - std::log(E_r)) * S;
  return std::exp(lnE);
}

double halpin_tsai(double E_f, double E_m, double phi, double xi) {
  const double r = E_f / E_m;
  const double eta = (r - 1.0) / (r + xi);
  return E_m * (1.0 + xi * eta * phi) / (1.0 - eta * phi);
}

double module_matrice(double E_h, double E_l, double f_h, double f_l, Matrice mode) {
  const double a = f_h / (f_h + f_l), b = f_l / (f_h + f_l);
  if (mode == Matrice::reuss) return 1.0 / (a / E_h + b / E_l);
  return a * E_h + b * E_l;
}

double module_paroi_en_place(double T_C, double M_pct, const Parametres& p) {
  const ParoiEnPlace& c = p.en_place;
  const double Tg_ = kwei(fraction_eau(M_pct), c.Tg_sec_C, p.Tg_eau_C, c.k, c.q);
  const double Ts = T_C - Tg_;
  double lnEg = std::log(c.Es_v_MPa) + c.s * (Ts - c.T_star_ref_C);  // branche vitreuse (plastification)
  if (c.s_r > 0) {
    const double wt = c.largeur_transition_C;
    lnEg = lnEg - c.s_r * wt * detail::logaddexp0(Ts / wt);
  }
  const double lnEr = std::log(c.r) + std::log(c.Es_v_MPa) + c.s * (0.0 - c.T_star_ref_C);
  if (c.r >= 1.0) return std::exp(lnEg);  // pas de plancher
  const double S = 1.0 / (1.0 + std::exp(detail::clip(Ts / c.w_C, -60.0, 60.0)));
  return std::exp(lnEr + (std::max(lnEg, lnEr) - lnEr) * S);
}

DetailParoi module_paroi_constituants(double T_C, double M_pct, const Parametres& p) {
  DetailParoi d;
  d.E_hemicelluloses_MPa = module_constituant(T_C, M_pct, Constituant::hemicelluloses, p);
  d.E_lignine_MPa = module_constituant(T_C, M_pct, Constituant::lignine, p);
  d.E_matrice_MPa = module_matrice(d.E_hemicelluloses_MPa, d.E_lignine_MPa, p.f_hemicelluloses, p.f_lignine, p.matrice);
  d.Es_MPa = halpin_tsai(p.E_cellulose_transverse_MPa, d.E_matrice_MPa, p.f_cellulose, p.halpin_tsai_xi);
  return d;
}

double module_paroi(double T_C, double M_pct, const Parametres& p) {
  if (p.loi_paroi == LoiParoi::en_place) return module_paroi_en_place(T_C, M_pct, p);
  return module_paroi_constituants(T_C, M_pct, p).Es_MPa;
}

}  // namespace densif::materiau
