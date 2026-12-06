#pragma once
// Petites fonctions numpy reproduites à l'identique (même ordre d'opérations).
#include <algorithm>
#include <cmath>

namespace densif::detail {

inline double clip(double x, double a, double b) { return std::min(std::max(x, a), b); }

// np.logaddexp(0, x) (npy_logaddexp, même branche).
inline double logaddexp0(double x) {
  const double tmp = 0.0 - x;
  if (tmp == 0.0) return 0.0 + 0.693147180559945309417232121458176568;
  if (tmp > 0) return 0.0 + std::log1p(std::exp(-tmp));
  return x + std::log1p(std::exp(tmp));
}

}  // namespace densif::detail
