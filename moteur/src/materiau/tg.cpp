#include "densif/materiau/tg.hpp"

#include <stdexcept>

#include "commun.hpp"

namespace densif::materiau {

double kwei(double w_eau, double Tg_sec_C, double Tg_eau_C, double k, double q) {
  const double w2 = detail::clip(w_eau, 0.0, 0.6);
  const double w1 = 1.0 - w2;
  const double T1 = Tg_sec_C + K0, T2 = Tg_eau_C + K0;
  return (w1 * T1 + k * w2 * T2) / (w1 + k * w2) + q * w1 * w2 - K0;
}

double gordon_taylor(double w_eau, double Tg_sec_C, double Tg_eau_C, double k) {
  return kwei(w_eau, Tg_sec_C, Tg_eau_C, k, 0.0);
}

double fraction_eau(double M_pct) { return M_pct / (100.0 + M_pct); }

double Tg(double M_pct, Constituant c, const Parametres& p) {
  const int i = static_cast<int>(c);
  double M = M_pct;
  if (p.eau == EauConstituants::partage) M = M * p.partage[i];
  const double w = fraction_eau(M);
  switch (p.loi_tg[i]) {
    case LoiTg::kwei:
      return kwei(w, p.tg[i].Tg_sec_C, p.Tg_eau_C, p.tg[i].k, p.tg[i].q);
    case LoiTg::gordon_taylor_v4:
      return gordon_taylor(w, p.gt_Tg_sec_C, p.Tg_eau_C, p.gt_k);
  }
  throw std::invalid_argument("loi de Tg inconnue");
}

double T_reduite(double T_C, double M_pct, Constituant c, const Parametres& p) { return T_C - Tg(M_pct, c, p); }

}  // namespace densif::materiau
