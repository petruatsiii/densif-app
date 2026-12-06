#include "verif.hpp"

#include <cmath>
#include <stdexcept>

#include "densif/numerique/tridiagonal.hpp"

using densif::numerique::resoudre_tridiagonal;

TEST(Tridiagonal, Laplacien) {
  // -x[i-1] + 2 x[i] - x[i+1] = 0, x[-1] = 0, x[n] = 1 -> x[i] = (i+1)/(n+1)
  const std::size_t n = 50;
  std::vector<double> a(n, -1.0), b(n, 2.0), c(n, -1.0), d(n, 0.0);
  d[n - 1] = 1.0;
  auto x = resoudre_tridiagonal(a, b, c, d);
  for (std::size_t i = 0; i < n; ++i) VERIF_PROCHE(x[i], double(i + 1) / double(n + 1), 1e-13);
}

TEST(Tridiagonal, Residu) {
  const std::size_t n = 200;
  std::vector<double> a(n), b(n), c(n), d(n);
  for (std::size_t i = 0; i < n; ++i) {
    a[i] = -0.3 - 0.001 * double(i);
    c[i] = -0.5 + 0.002 * double(i % 7);
    b[i] = 2.0 + std::sin(double(i));
    d[i] = std::cos(0.1 * double(i));
  }
  auto x = resoudre_tridiagonal(a, b, c, d);
  for (std::size_t i = 0; i < n; ++i) {
    double r = b[i] * x[i] - d[i];
    if (i > 0) r += a[i] * x[i - 1];
    if (i + 1 < n) r += c[i] * x[i + 1];
    VERIF_PROCHE(r, 0.0, 1e-12);
  }
}

TEST(Tridiagonal, TaillesIncoherentes) {
  VERIF_LEVE(resoudre_tridiagonal({1.0}, {1.0, 2.0}, {1.0, 1.0}, {1.0, 1.0}), std::invalid_argument);
}
