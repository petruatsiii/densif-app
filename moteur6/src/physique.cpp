// Parties non « inline » de la physique : table de l'isotherme (eau.py), conduction (thermique.py), et les règles
// numériques de numpy (np.interp, np.linspace), reproduites pour donner les mêmes nombres.
#include <algorithm>
#include <mutex>

#include "densif6/physique.hpp"

namespace densif6 {

double interp(double x, const double* xp, const double* fp, size_t n, double gauche, double droite) {
  // numpy/core/src/multiarray/compiled_base.c (arr_interp)
  if (n == 1) return x < xp[0] ? gauche : (x > xp[0] ? droite : fp[0]);
  if (x > xp[n - 1]) return droite;
  if (x < xp[0]) return gauche;
  if (x == xp[n - 1]) return fp[n - 1];
  // recherche de j : xp[j] <= x < xp[j + 1]
  size_t lo = 0, hi = n - 1;
  while (hi - lo > 1) {
    const size_t mi = (lo + hi) / 2;
    if (xp[mi] <= x) lo = mi;
    else hi = mi;
  }
  const size_t j = lo;
  const double slope = (fp[j + 1] - fp[j]) / (xp[j + 1] - xp[j]);
  double r = slope * (x - xp[j]) + fp[j];
  if (std::isnan(r)) {
    r = slope * (x - xp[j + 1]) + fp[j + 1];
    if (std::isnan(r) && fp[j] == fp[j + 1]) r = fp[j];
  }
  return r;
}

double interp(double x, const double* xp, const double* fp, size_t n) {
  return interp(x, xp, fp, n, fp[0], fp[n - 1]);
}

std::vector<double> linspace(double a, double b, int n, bool endpoint) {
  std::vector<double> y(std::max(n, 0));
  if (n <= 0) return y;
  const int div = endpoint ? n - 1 : n;
  const double delta = b - a;
  if (div == 0) {
    y[0] = a;
    return y;
  }
  const double step = delta / div;
  if (step == 0.0) {
    for (int i = 0; i < n; ++i) y[i] = static_cast<double>(i) / div * delta + a;
  } else {
    for (int i = 0; i < n; ++i) y[i] = static_cast<double>(i) * step + a;
  }
  if (endpoint && n > 1) y[n - 1] = b;
  return y;
}

double somme_np(const double* a, size_t n) {
  if (n < 8) {
    double res = 0.0;
    for (size_t i = 0; i < n; ++i) res += a[i];
    return res;
  }
  if (n <= 128) {
    double r[8];
    for (int k = 0; k < 8; ++k) r[k] = a[k];
    size_t i = 8;
    for (; i < n - (n % 8); i += 8)
      for (int k = 0; k < 8; ++k) r[k] += a[i + k];
    double res = ((r[0] + r[1]) + (r[2] + r[3])) + ((r[4] + r[5]) + (r[6] + r[7]));
    for (; i < n; ++i) res += a[i];
    return res;
  }
  size_t n2 = n / 2;
  n2 -= n2 % 8;
  return somme_np(a, n2) + somme_np(a + n2, n - n2);
}

namespace {
double M_simpson(double h, double T_C) {
  const double T = 1.8 * std::min(T_C, 100.0) + 32.0;
  const double W = 330.0 + 0.452 * T + 0.00415 * T * T;
  const double K = 0.791 + 4.63e-4 * T - 8.44e-7 * T * T;
  const double K1 = 6.34 + 7.75e-4 * T - 9.35e-5 * T * T;
  const double K2 = 1.09 + 2.84e-2 * T - 9.04e-5 * T * T;
  const double Kh = K * h;
  return 18.0 / W * (Kh / (1.0 - Kh) + (K1 * Kh + 2.0 * K1 * K2 * Kh * Kh) / (1.0 + K1 * Kh + K1 * K2 * Kh * Kh));
}

TableActivite construire_table(bool prolongee) {
  TableActivite t;
  t.v.resize(101 * 401);
  const std::vector<double> h = linspace(0.0, 0.9999, 4001);
  const std::vector<double> TT = linspace(0.0, 200.0, 101);
  const std::vector<double> MM = linspace(0.0, 0.40, 401);
  std::vector<double> Mh(h.size());
  for (int j = 0; j < 101; ++j) {
    for (size_t k = 0; k < h.size(); ++k) Mh[k] = M_isotherme(h[k], TT[j], prolongee);
    for (int i = 0; i < 401; ++i) t.v[static_cast<size_t>(j) * 401 + i] = interp(MM[i], Mh.data(), h.data(), h.size(), h[0], 1.0);
  }
  return t;
}
}  // namespace

double M_isotherme(double h, double T_C, bool prolongee) {
  if (!prolongee) return M_simpson(h, T_C);
  const double M100 = M_simpson(h, 100.0);
  const double pente = (M100 - M_simpson(h, 80.0)) / 20.0;
  const double chaud = std::max(M100 + (T_C - 100.0) * pente, 0.2 * M100);
  return T_C > 100.0 ? chaud : M_simpson(h, T_C);
}

const TableActivite& table_selon(bool prolongee) {
  static std::once_flag f0, f1;
  static TableActivite t0, t1;
  if (prolongee) {
    std::call_once(f1, [] { t1 = construire_table(true); });
    return t1;
  }
  std::call_once(f0, [] { t0 = construire_table(false); });
  return t0;
}

void conduction_implicite(std::vector<double>& T, const std::vector<double>& C, const std::vector<double>& h,
                          const std::vector<double>& k, double dt, int type_bas, double T_bas, double h_bas,
                          int type_haut, double T_haut, double h_haut) {
  const size_t n = T.size();
  std::vector<double> a(n, 0.0), b(n, 0.0), c(n, 0.0), d(n, 0.0);
  for (size_t i = 0; i < n; ++i) {
    b[i] = C[i] / dt;
    d[i] = C[i] / dt * T[i];
  }
  for (size_t i = 0; i + 1 < n; ++i) {
    const double G = 1.0 / (0.5 * h[i] / k[i] + 0.5 * h[i + 1] / k[i + 1]);
    b[i] += G;
    b[i + 1] += G;
    c[i] -= G;
    a[i + 1] -= G;
  }
  for (int face = 0; face < 2; ++face) {
    const size_t i = face == 0 ? 0 : n - 1;
    const int ty = face == 0 ? type_bas : type_haut;
    const double Tx = face == 0 ? T_bas : T_haut;
    const double hx = face == 0 ? h_bas : h_haut;
    double G;
    if (ty == 0) G = 2.0 * k[i] / h[i];
    else if (ty == 1) G = 1.0 / (1.0 / hx + 0.5 * h[i] / k[i]);
    else G = 0.0;
    b[i] += G;
    d[i] += G * Tx;
  }
  for (size_t i = 1; i < n; ++i) {
    const double m = a[i] / b[i - 1];
    b[i] -= m * c[i - 1];
    d[i] -= m * d[i - 1];
  }
  T[n - 1] = d[n - 1] / b[n - 1];
  for (size_t ii = n - 1; ii-- > 0;) T[ii] = (d[ii] - c[ii] * T[ii + 1]) / b[ii];
}

}  // namespace densif6
