// Solveur thermique : solutions analytiques et bilans (repris de reference_python/tests/test_numerique_conduction.py).
#include <algorithm>
#include <cmath>
#include <functional>

#include "densif/thermique/analytique.hpp"
#include "densif/thermique/conduction.hpp"
#include "verif.hpp"

using namespace densif::thermique;

namespace {
const double A = 1.2e-7;
const ProprietesConstantes PROPS{0.12, 0.12 / 1.2e-7};

double avancer(Plaque& p, const ConditionLimite& bas, const ConditionLimite& haut, double t_fin, double dt,
               const std::function<double(double)>& compression = nullptr) {
  double t = 0.0, flux = 0.0;
  while (t < t_fin - 1e-12) {
    const double pas = std::min(dt, t_fin - t);
    t += pas;
    if (compression) comprimer_uniforme(p, compression(t));
    auto q = pas_implicite(p, bas, haut, pas, nullptr, &PROPS);
    flux += (q.first + q.second) * pas;
  }
  return flux;
}
}  // namespace

TEST(Thermique, AnalytiqueDeuxFacesChaudes) {
  auto p = Plaque::uniforme(20.0, 370.0, 10.0, 20.0, 60);
  avancer(p, ConditionLimite::contact(170.0), ConditionLimite::contact(170.0), 40.0, 0.02);
  const auto z = p.z_mm();
  double ecart = 0.0;
  for (std::size_t i = 0; i < z.size(); ++i) {
    const double ref = 170.0 + (20.0 - 170.0) * theta(z[i] / p.epaisseur_mm(), A * 40.0 / (0.02 * 0.02), 200);
    ecart = std::max(ecart, std::fabs(p.T_C[i] - ref));
  }
  VERIF(ecart < 0.3);
}

TEST(Thermique, EnergieAdiabatiqueConservee) {
  auto p = Plaque::uniforme(20.0, 370.0, 10.0, 20.0, 60);
  for (std::size_t i = 0; i < 60; ++i) p.T_C[i] = 20.0 + 130.0 * double(i) / 59.0;
  const double E0 = energie_J_m2(p, nullptr, &PROPS);
  avancer(p, ConditionLimite::adiabatique(), ConditionLimite::adiabatique(), 60.0, 0.1);
  VERIF(std::fabs(energie_J_m2(p, nullptr, &PROPS) - E0) / E0 < 1e-10);
}

TEST(Thermique, BilanEnergieAvecFlux) {
  auto p = Plaque::uniforme(20.0, 370.0, 10.0, 20.0, 60);
  const double E0 = energie_J_m2(p, nullptr, &PROPS);
  const double flux = avancer(p, ConditionLimite::contact(170.0), ConditionLimite::convection(170.0, 20.0), 50.0, 0.05);
  VERIF(std::fabs(energie_J_m2(p, nullptr, &PROPS) - E0 - flux) / flux < 1e-9);
}

TEST(Thermique, RegimePermanentConvection) {
  auto p = Plaque::uniforme(20.0, 370.0, 10.0, 50.0, 60);
  avancer(p, ConditionLimite::contact(100.0), ConditionLimite::convection(0.0, 20.0), 20000.0, 20.0);
  const double q = 100.0 / (0.02 / PROPS.k_W_mK + 1.0 / 20.0);
  const auto z = p.z_mm();
  for (std::size_t i = 0; i < z.size(); ++i) VERIF(std::fabs(p.T_C[i] - (100.0 - q * z[i] * 1e-3 / 0.12)) < 0.05);
}

TEST(Thermique, CompressionUniformeEtSymetrie) {
  const double e0 = 20.0, v = 20.0 / 60.0;
  auto p = Plaque::uniforme(e0, 370.0, 10.0, 20.0, 61);
  avancer(p, ConditionLimite::contact(170.0), ConditionLimite::contact(170.0), 30.0, 0.05,
          [&](double t) { return e0 - v * t; });
  for (std::size_t i = 0; i < 61; ++i) VERIF(std::fabs(p.T_C[i] - p.T_C[60 - i]) < 1e-9);
  VERIF_PROCHE(p.epaisseur_mm(), e0 - v * 30.0, 1e-9);
}

TEST(Thermique, PrincipeDuMaximum) {
  auto p = Plaque::uniforme(20.0, 370.0, 10.0, 20.0, 40);
  avancer(p, ConditionLimite::contact(170.0), ConditionLimite::convection(130.0, 20.0), 40.0, 0.1);
  for (double T : p.T_C) VERIF(T >= 20.0 - 1e-9 && T <= 170.0 + 1e-9);
}

TEST(Thermique, FourierCompression) {
  // Sans compression (eps_max = 0), Fo = a t / e0².
  VERIF_PROCHE(fourier_compression(10.0, 20.0, 20.0, A, 0.0), A * 10.0 / (0.02 * 0.02), 1e-15);
  VERIF_PROCHE(theta(0.5, 0.0), 1.0, 0.0);
  VERIF_PROCHE(theta(0.0, 0.0), 0.0, 0.0);
}
