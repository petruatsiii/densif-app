// Levenberg-Marquardt borné (numerique/levenberg_marquardt) : cas à solution connue.
#include <cmath>

#include "densif/numerique/levenberg_marquardt.hpp"
#include "verif.hpp"

using namespace densif::numerique;

namespace {
// y = a exp(−b t), données exactes pour a = 2, b = 0.7 ; paramètres (a, b)
EvaluateurLot exponentielle() {
  return [](const std::vector<Point>& X) {
    std::vector<std::vector<double>> out;
    for (const auto& x : X) {
      std::vector<double> r;
      for (int i = 0; i < 30; ++i) {
        const double t = 0.1 * i;
        r.push_back(x[0] * std::exp(-x[1] * t) - 2.0 * std::exp(-0.7 * t));
      }
      out.push_back(r);
    }
    return out;
  };
}
}  // namespace

TEST(LevenbergMarquardt, AjustementExact) {
  const auto r = levenberg_marquardt(exponentielle(), {1.0, 0.1}, {0.0, 0.0}, {10.0, 5.0});
  VERIF_PROCHE(r.x[0], 2.0, 1e-6);
  VERIF_PROCHE(r.x[1], 0.7, 1e-6);
  VERIF(r.cout < 1e-12);
  VERIF(r.evaluations > 0 && r.iterations > 0);
}

TEST(LevenbergMarquardt, BorneActive) {
  // b borné à [0, 0.5] : l'optimum contraint est sur la borne
  const auto r = levenberg_marquardt(exponentielle(), {1.0, 0.1}, {0.0, 0.0}, {10.0, 0.5});
  VERIF_PROCHE(r.x[1], 0.5, 1e-9);
  VERIF(r.x[0] > 1.0 && r.x[0] < 2.0);
}

TEST(LevenbergMarquardt, InverseJtJ) {
  std::vector<std::vector<double>> J = {{1, 0}, {0, 2}, {1, 1}}, inv;
  VERIF(inverse_JtJ(J, inv));
  // JᵀJ = [[2, 1], [1, 5]], inverse = [[5, −1], [−1, 2]] / 9
  VERIF_PROCHE(inv[0][0], 5.0 / 9.0, 1e-14);
  VERIF_PROCHE(inv[0][1], -1.0 / 9.0, 1e-14);
  VERIF_PROCHE(inv[1][1], 2.0 / 9.0, 1e-14);
  std::vector<std::vector<double>> singulier = {{1, 1}, {2, 2}};
  VERIF(!inverse_JtJ(singulier, inv));
}
