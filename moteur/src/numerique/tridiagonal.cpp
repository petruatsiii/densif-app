#include "densif/numerique/tridiagonal.hpp"

#include <stdexcept>

namespace densif::numerique {

void resoudre_tridiagonal(const double* a, const double* b, const double* c, const double* d, double* x, double* w,
                          std::size_t n) {
  if (n == 0) return;
  double beta = b[0];
  if (beta == 0.0) throw std::runtime_error("tridiagonal : pivot nul");
  x[0] = d[0] / beta;
  for (std::size_t i = 1; i < n; ++i) {
    w[i] = c[i - 1] / beta;
    beta = b[i] - a[i] * w[i];
    if (beta == 0.0) throw std::runtime_error("tridiagonal : pivot nul");
    x[i] = (d[i] - a[i] * x[i - 1]) / beta;
  }
  for (std::size_t i = n - 1; i-- > 0;) x[i] -= w[i + 1] * x[i + 1];
}

std::vector<double> resoudre_tridiagonal(const std::vector<double>& a, const std::vector<double>& b,
                                         const std::vector<double>& c, const std::vector<double>& d) {
  const std::size_t n = b.size();
  if (a.size() != n || c.size() != n || d.size() != n)
    throw std::invalid_argument("tridiagonal : a, b, c et d doivent avoir la même taille");
  std::vector<double> x(n), w(n);
  resoudre_tridiagonal(a.data(), b.data(), c.data(), d.data(), x.data(), w.data(), n);
  return x;
}

}  // namespace densif::numerique
