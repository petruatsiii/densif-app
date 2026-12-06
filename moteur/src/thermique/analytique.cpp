#include "densif/thermique/analytique.hpp"

#include <algorithm>
#include <cmath>

namespace densif::thermique {

double theta(double xi, double Fo, int n_termes) {
  const double pi = 3.141592653589793;
  Fo = std::max(Fo, 0.0);
  if (Fo < 1e-6) return (xi <= 0 || xi >= 1) ? 0.0 : 1.0;
  double s = 0.0;
  for (int j = 0; j < n_termes; ++j) {
    const double m = 2.0 * j + 1.0;
    const double mpi = m * pi;
    s += (4.0 / mpi) * std::sin(mpi * xi) * std::exp(-(mpi * mpi) * Fo);
  }
  return s;
}

double fourier_compression(double t, double e0_mm, double v_mm_min, double a, double eps_max) {
  const double e0 = e0_mm * 1e-3;
  const double v = v_mm_min / 60.0 * 1e-3;
  const double t_fin = eps_max * e0 / v;
  const double tc = std::min(t, t_fin);
  double Fo = a / v * (1.0 / (e0 - v * tc) - 1.0 / e0);
  Fo = Fo + a * std::max(t - t_fin, 0.0) / std::pow(e0 * (1 - eps_max), 2.0);
  return Fo;
}

}  // namespace densif::thermique
