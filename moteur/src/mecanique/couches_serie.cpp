#include "densif/mecanique/couches_serie.hpp"

#include <algorithm>
#include <cmath>
#include <stdexcept>

namespace densif::mecanique {
namespace {

double une_population_gibson(double sigma, double E, double sc, double eD, const EtatsCouches& et) {
  const double lo = sc * (1 - et.delta), hi = sc * (1 + et.delta);
  const double ey = lo / E;
  const double e1 = eD * (1.0 - std::pow(et.D, -1.0 / et.m));
  if (sigma < lo) return sigma / E;
  if (sigma <= hi) return ey + (e1 - ey) * (sigma - lo) / std::max(hi - lo, 1e-12);
  return eD * (1.0 - std::pow(hi / (et.D * sigma), 1.0 / et.m));
}

double une_population_additive(double sigma, std::size_t i, const EtatsCouches& et) {
  const double sc = et.sc[i], E = et.E[i], eD = et.eD[i];
  const double lo = sc * (1 - et.delta);
  const double ey = lo / E;
  const double e1 = eD * (1.0 - std::pow(et.D, -1.0 / et.m));
  const double a = 2 * et.delta * sc / std::max(e1 - ey, 1e-9);
  const double b = et.b_dens.empty() ? sc / et.D : et.b_dens[i];
  const double L = eD - ey;
  const double sp = std::max(sigma - lo, 0.0);
  const double B = a * L + b + sp;
  const double x = 2 * sp * L / (B + std::sqrt(std::max(B * B - 4 * a * sp * L, 0.0)));
  return sigma < lo ? sigma / E : ey + x;
}

}  // namespace

std::vector<double> deformations(double sigma, const EtatsCouches& et) {
  const std::size_t n = et.n();
  std::vector<double> eps(n, 0.0);
  if (sigma <= 0) return eps;
  if (et.dispersion <= 0) {
    if (et.loi == LoiDensification::additive) {
      if (et.m != 1.0) throw std::invalid_argument("loi additive avec m ≠ 1 : seulement avec la viscosité");
      for (std::size_t i = 0; i < n; ++i) eps[i] = une_population_additive(sigma, i, et);
    } else {
      for (std::size_t i = 0; i < n; ++i) eps[i] = une_population_gibson(sigma, et.E[i], et.sc[i], et.eD[i], et);
    }
    return eps;
  }
  if (et.loi != LoiDensification::gibson_ashby)
    throw std::invalid_argument("dispersion de densité : seulement avec la loi gibson_ashby");
  constexpr int K = 7;  // sous-populations (np.linspace(-1, 1, 7))
  const double pas_lin = 2.0 / (K - 1);
  for (int k = 0; k < K; ++k) {
    const double xi = k == K - 1 ? 1.0 : k * pas_lin + -1.0;
    const double f = 1.0 + xi * et.dispersion;
    const double f3 = std::pow(f, 3.0);
    const double eD = 1.0 - et.alpha * et.rho_rel * f;
    for (std::size_t i = 0; i < n; ++i) eps[i] += une_population_gibson(sigma, et.E[i] * f3, et.sc[i] * f3, eD, et);
  }
  for (std::size_t i = 0; i < n; ++i) eps[i] = eps[i] / K;
  return eps;
}

std::pair<double, std::vector<double>> contrainte_pour_course(double u_mm, const std::vector<double>& h0,
                                                              const EtatsCouches& et, double aire_mm2, double k_N_mm,
                                                              double s_max) {
  if (u_mm <= 0) return {0.0, std::vector<double>(h0.size(), 0.0)};
  const double souple = k_N_mm > 0 ? aire_mm2 / k_N_mm : 0.0;
  auto course = [&](double s) {
    const auto e = deformations(s, et);
    double c = 0.0;
    for (std::size_t i = 0; i < h0.size(); ++i) c += h0[i] * e[i];
    return c + s * souple;
  };
  double lo = 0.0, hi = 1.0;
  while (course(hi) < u_mm && hi < s_max) hi *= 2.0;
  for (int i = 0; i < 60; ++i) {
    const double mi = 0.5 * (lo + hi);
    if (course(mi) < u_mm)
      lo = mi;
    else
      hi = mi;
  }
  const double s = 0.5 * (lo + hi);
  return {s, deformations(s, et)};
}

}  // namespace densif::mecanique
