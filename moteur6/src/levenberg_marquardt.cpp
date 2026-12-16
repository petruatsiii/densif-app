#include "densif6/levenberg_marquardt.hpp"

#include <algorithm>
#include <cmath>
#include <stdexcept>

namespace densif6::lm {
namespace {

using Matrice = std::vector<std::vector<double>>;

double carre(const std::vector<double>& v) {
  double s = 0.0;
  for (double x : v) s += x * x;
  return s;
}

// Factorisation de Cholesky en place (triangulaire inférieure) ; false si non définie positive.
bool cholesky(Matrice& a) {
  const std::size_t n = a.size();
  for (std::size_t j = 0; j < n; ++j) {
    double d = a[j][j];
    for (std::size_t k = 0; k < j; ++k) d -= a[j][k] * a[j][k];
    if (!(d > 0.0) || !std::isfinite(d)) return false;
    a[j][j] = std::sqrt(d);
    for (std::size_t i = j + 1; i < n; ++i) {
      double s = a[i][j];
      for (std::size_t k = 0; k < j; ++k) s -= a[i][k] * a[j][k];
      a[i][j] = s / a[j][j];
    }
  }
  return true;
}

std::vector<double> resoudre_cholesky(const Matrice& L, std::vector<double> b) {
  const std::size_t n = L.size();
  for (std::size_t i = 0; i < n; ++i) {
    for (std::size_t k = 0; k < i; ++k) b[i] -= L[i][k] * b[k];
    b[i] /= L[i][i];
  }
  for (std::size_t i = n; i-- > 0;) {
    for (std::size_t k = i + 1; k < n; ++k) b[i] -= L[k][i] * b[k];
    b[i] /= L[i][i];
  }
  return b;
}

Matrice JtJ(const Matrice& J, std::size_t n) {
  Matrice A(n, std::vector<double>(n, 0.0));
  for (const auto& ligne : J)
    for (std::size_t a = 0; a < n; ++a)
      for (std::size_t b = 0; b <= a; ++b) A[a][b] += ligne[a] * ligne[b];
  for (std::size_t a = 0; a < n; ++a)
    for (std::size_t b = a + 1; b < n; ++b) A[a][b] = A[b][a];
  return A;
}

}  // namespace

bool inverse_JtJ(const Matrice& J, Matrice& inverse) {
  if (J.empty()) return false;
  const std::size_t n = J[0].size();
  Matrice L = JtJ(J, n);
  if (!cholesky(L)) return false;
  inverse.assign(n, std::vector<double>(n, 0.0));
  for (std::size_t j = 0; j < n; ++j) {
    std::vector<double> e(n, 0.0);
    e[j] = 1.0;
    const auto c = resoudre_cholesky(L, e);
    for (std::size_t i = 0; i < n; ++i) inverse[i][j] = c[i];
  }
  return true;
}

ResultatLM levenberg_marquardt(const EvaluateurLot& f, Point x, const Point& bas, const Point& haut,
                               const OptionsLM& opt, const Avancement& avancement) {
  const std::size_t n = x.size();
  if (bas.size() != n || haut.size() != n) throw std::invalid_argument("levenberg_marquardt : bornes incohérentes");
  for (std::size_t j = 0; j < n; ++j) {
    if (!(bas[j] < haut[j])) throw std::invalid_argument("levenberg_marquardt : borne basse >= borne haute");
    x[j] = std::min(std::max(x[j], bas[j]), haut[j]);
  }
  const int max_eval = opt.max_evaluations > 0 ? opt.max_evaluations : 100 * static_cast<int>(n + 1);
  ResultatLM r;
  auto evaluer = [&](const std::vector<Point>& pts) {
    auto v = f(pts);
    r.evaluations += static_cast<int>(pts.size());
    return v;
  };
  // Jacobien par différences avant, n points évalués en un lot (en parallèle chez l'appelant).
  auto jacobien = [&](const Point& x0, const std::vector<double>& f0) {
    std::vector<Point> pts(n, x0);
    std::vector<double> h(n);
    for (std::size_t j = 0; j < n; ++j) {
      double hj = opt.pas_relatif * std::max(1.0, std::fabs(x0[j]));
      if (x0[j] + hj > haut[j]) hj = -hj;  // reste dans les bornes
      pts[j][j] = x0[j] + hj;
      h[j] = pts[j][j] - x0[j];
    }
    const auto fs = f(pts);
    if (opt.jacobien_hors_compte) r.evaluations_jacobien += static_cast<int>(pts.size());
    else r.evaluations += static_cast<int>(pts.size());
    Matrice J(f0.size(), std::vector<double>(n));
    for (std::size_t j = 0; j < n; ++j) {
      if (fs[j].size() != f0.size()) throw std::runtime_error("levenberg_marquardt : nombre de résidus variable");
      for (std::size_t i = 0; i < f0.size(); ++i) J[i][j] = (fs[j][i] - f0[i]) / h[j];
    }
    return J;
  };

  std::vector<double> fx = evaluer({x})[0];
  double cout = 0.5 * carre(fx);
  if (avancement) avancement(r.evaluations, cout);
  Matrice J = jacobien(x, fx);
  std::vector<double> D(n, 0.0);
  auto maj_echelle = [&]() {
    for (std::size_t j = 0; j < n; ++j) {
      double c = 0.0;
      for (const auto& l : J) c += l[j] * l[j];
      D[j] = std::max(D[j], std::sqrt(c));
      if (D[j] == 0.0) D[j] = 1.0;
    }
  };
  maj_echelle();
  double lambda = -1.0, nu = 2.0;
  r.arret = "nombre maximal d'évaluations atteint";
  while (r.evaluations < max_eval) {
    ++r.iterations;
    Matrice A = JtJ(J, n);
    std::vector<double> g(n, 0.0);
    for (std::size_t i = 0; i < J.size(); ++i)
      for (std::size_t j = 0; j < n; ++j) g[j] += J[i][j] * fx[i];
    // ensemble actif : variable sur une borne avec un gradient qui la pousse vers l'extérieur → hors du pas
    std::vector<bool> actif(n, false);
    double gmax = 0.0;
    for (std::size_t j = 0; j < n; ++j) {
      const double tol_b = 1e-10 * (haut[j] - bas[j]);
      actif[j] = (x[j] <= bas[j] + tol_b && g[j] > 0) || (x[j] >= haut[j] - tol_b && g[j] < 0);
      if (!actif[j]) gmax = std::max(gmax, std::fabs(g[j]) / D[j]);
    }
    // critère de MINPACK : cosinus entre le vecteur des résidus et chaque colonne (mise à l'échelle) du jacobien
    if (gmax <= opt.gtol * std::sqrt(2.0 * cout)) {
      r.arret = "gradient nul (gtol)";
      break;
    }
    for (std::size_t j = 0; j < n; ++j)
      if (actif[j]) {
        for (std::size_t k = 0; k < n; ++k) A[j][k] = A[k][j] = 0.0;
        A[j][j] = D[j] * D[j];
        g[j] = 0.0;
      }
    if (lambda < 0) {
      double m = 0.0;
      for (std::size_t j = 0; j < n; ++j) m = std::max(m, A[j][j] / (D[j] * D[j]));
      lambda = 1e-3 * m;
    }
    bool accepte = false, fin = false;
    while (!accepte && r.evaluations < max_eval) {
      Matrice M = A;
      for (std::size_t j = 0; j < n; ++j) M[j][j] += lambda * D[j] * D[j];
      if (!cholesky(M)) {
        lambda *= nu;
        nu *= 2.0;
        continue;
      }
      std::vector<double> mg(n);
      for (std::size_t j = 0; j < n; ++j) mg[j] = -g[j];
      const std::vector<double> delta = resoudre_cholesky(M, mg);
      Point xn(n);
      std::vector<double> dc(n);
      double ndc = 0.0, nx = 0.0;
      for (std::size_t j = 0; j < n; ++j) {
        xn[j] = std::min(std::max(x[j] + delta[j], bas[j]), haut[j]);
        dc[j] = xn[j] - x[j];
        ndc += (D[j] * dc[j]) * (D[j] * dc[j]);
        nx += (D[j] * x[j]) * (D[j] * x[j]);
      }
      if (std::sqrt(ndc) <= opt.xtol * (opt.xtol + std::sqrt(nx))) {
        r.arret = "pas négligeable (xtol)";
        fin = true;
        break;
      }
      // réduction prévue par le modèle linéaire avec le pas réellement fait (projeté)
      double pred = 0.0;
      {
        std::vector<double> lin = fx;
        for (std::size_t i = 0; i < lin.size(); ++i)
          for (std::size_t j = 0; j < n; ++j) lin[i] += J[i][j] * dc[j];
        pred = cout - 0.5 * carre(lin);
      }
      const std::vector<double> fn = evaluer({xn})[0];
      const double cn = 0.5 * carre(fn);
      if (avancement) avancement(r.evaluations, std::min(cn, cout));
      const double rho = pred > 0 ? (cout - cn) / pred : -1.0;
      if (rho > 1e-4 && cn < cout) {
        const double baisse = cout - cn;
        const double c_avant = cout;
        x = xn;
        fx = fn;
        cout = cn;
        lambda *= std::max(1.0 / 3.0, 1.0 - std::pow(2.0 * rho - 1.0, 3));
        nu = 2.0;
        accepte = true;
        J = jacobien(x, fx);
        maj_echelle();
        if (baisse <= opt.ftol * c_avant) {
          r.arret = "baisse du coût négligeable (ftol)";
          fin = true;
        }
      } else {
        lambda *= nu;
        nu *= 2.0;
      }
    }
    if (fin) break;
  }
  r.x = x;
  r.residus = fx;
  r.jacobien = J;
  r.cout = cout;
  return r;
}

}  // namespace densif6::lm
