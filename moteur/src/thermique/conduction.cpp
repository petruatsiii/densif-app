#include "densif/thermique/conduction.hpp"

#include <stdexcept>

#include "densif/hydrique/sechage.hpp"
#include "densif/materiau/proprietes_thermiques.hpp"
#include "densif/numerique/tridiagonal.hpp"

namespace densif::thermique {

Plaque Plaque::uniforme(double e0_mm, double rho0, double M_pct, double T0_C, std::size_t n) {
  if (n == 0) throw std::invalid_argument("Plaque : au moins une couche");
  Plaque pl;
  pl.h0_mm.assign(n, e0_mm / static_cast<double>(n));
  pl.h_mm = pl.h0_mm;
  pl.rho0 = rho0;
  pl.M.assign(n, M_pct);
  pl.T_C.assign(n, T0_C);
  return pl;
}

double Plaque::epaisseur_mm() const {
  double s = 0.0;
  for (double h : h_mm) s += h;
  return s;
}

std::vector<double> Plaque::z_mm() const {
  std::vector<double> z(h_mm.size());
  double c = 0.0;
  for (std::size_t i = 0; i < h_mm.size(); ++i) {
    c += h_mm[i];
    z[i] = c - 0.5 * h_mm[i];
  }
  return z;
}

std::vector<double> Plaque::m0_kg_m2() const {
  std::vector<double> m(h0_mm.size());
  for (std::size_t i = 0; i < m.size(); ++i) m[i] = rho0 * h0_mm[i] * 1e-3;
  return m;
}

std::vector<double> capacite_J_m2K(const Plaque& pl, const materiau::Parametres* p, const ProprietesConstantes* props) {
  const std::size_t n = pl.T_C.size();
  std::vector<double> C(n);
  if (props) {
    for (std::size_t i = 0; i < n; ++i) C[i] = props->rho_c_J_m3K * pl.h0_mm[i] * 1e-3;
    return C;
  }
  if (!p) throw std::invalid_argument("capacite : paramètres matériau absents");
  const std::vector<double> m0 = pl.m0_kg_m2();
  for (std::size_t i = 0; i < n; ++i)
    C[i] = m0[i] * (1.0 + pl.M[i] / 100.0) * materiau::chaleur_massique(pl.T_C[i], pl.M[i], *p);
  return C;
}

std::vector<double> conductivite_W_mK(const Plaque& pl, const materiau::Parametres* p,
                                      const ProprietesConstantes* props) {
  const std::size_t n = pl.T_C.size();
  std::vector<double> k(n);
  if (props) {
    k.assign(n, props->k_W_mK);
    return k;
  }
  if (!p) throw std::invalid_argument("conductivite : paramètres matériau absents");
  for (std::size_t i = 0; i < n; ++i) {
    const double rho_local = pl.rho0 * pl.h0_mm[i] / pl.h_mm[i];
    k[i] = materiau::conductivite(rho_local, pl.M[i], *p);
  }
  const double D_vt = p->diffusivite_vapeur_transverse_m2_s;
  if (D_vt > 0) {  // E4b : transport de chaleur par la vapeur (caloduc), coupé quand les lumens se ferment
    const double eD = 1.0 - p->alpha_densification * pl.rho0 / p->rho_paroi;
    for (std::size_t i = 0; i < n; ++i) {
      const double ouvert = hydrique::facteur_porosite(1.0 - pl.h_mm[i] / pl.h0_mm[i], eD);
      k[i] = k[i] + hydrique::conductivite_vapeur(pl.T_C[i], pl.M[i], ouvert, D_vt);
    }
  }
  return k;
}

double energie_J_m2(const Plaque& pl, const materiau::Parametres* p, const ProprietesConstantes* props) {
  const std::vector<double> C = capacite_J_m2K(pl, p, props);
  double s = 0.0;
  for (std::size_t i = 0; i < C.size(); ++i) s += C[i] * pl.T_C[i];
  return s;
}

void comprimer_uniforme(Plaque& pl, double epaisseur_mm) {
  double s = 0.0;
  for (double h : pl.h0_mm) s += h;
  for (std::size_t i = 0; i < pl.h_mm.size(); ++i) pl.h_mm[i] = pl.h0_mm[i] * (epaisseur_mm / s);
}

std::pair<double, double> pas_implicite(Plaque& pl, const ConditionLimite& bas, const ConditionLimite& haut,
                                        double dt_s, const materiau::Parametres* p,
                                        const ProprietesConstantes* props) {
  const std::size_t n = pl.T_C.size();
  std::vector<double> h(n);
  for (std::size_t i = 0; i < n; ++i) h[i] = pl.h_mm[i] * 1e-3;
  const std::vector<double> k = conductivite_W_mK(pl, p, props);
  const std::vector<double> C = capacite_J_m2K(pl, p, props);
  std::vector<double> G(n > 1 ? n - 1 : 0);
  for (std::size_t i = 0; i + 1 < n; ++i) G[i] = 1.0 / (h[i] / (2 * k[i]) + h[i + 1] / (2 * k[i + 1]));
  const double Ub = conductance_bord(bas, h[0], k[0]), Uh = conductance_bord(haut, h[n - 1], k[n - 1]);
  std::vector<double> a(n, 0.0), b(n), c(n, 0.0), d(n), x(n), w(n);
  for (std::size_t i = 0; i < n; ++i) b[i] = C[i] / dt_s;
  for (std::size_t i = 0; i + 1 < n; ++i) b[i] += G[i];
  for (std::size_t i = 1; i < n; ++i) b[i] += G[i - 1];
  b[0] += Ub;
  b[n - 1] += Uh;
  for (std::size_t i = 0; i < n; ++i) d[i] = C[i] / dt_s * pl.T_C[i];
  d[0] += Ub * bas.T_ext_C;
  d[n - 1] += Uh * haut.T_ext_C;
  for (std::size_t i = 1; i < n; ++i) a[i] = -G[i - 1];
  for (std::size_t i = 0; i + 1 < n; ++i) c[i] = -G[i];
  numerique::resoudre_tridiagonal(a.data(), b.data(), c.data(), d.data(), x.data(), w.data(), n);
  pl.T_C = x;
  return {Ub * (bas.T_ext_C - pl.T_C[0]), Uh * (haut.T_ext_C - pl.T_C[n - 1])};
}

}  // namespace densif::thermique
