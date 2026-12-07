#include "densif/mecanique/viscosite.hpp"

#include <algorithm>
#include <cmath>
#include <numeric>
#include <stdexcept>

#include "../materiau/commun.hpp"

namespace densif::mecanique {
namespace {

using detail::clip;

double val(const Vec& v, std::size_t i) { return v.size() == 1 ? v[0] : v[i]; }

double ey_de(const EtatsCouches& et, std::size_t i) { return et.sc[i] * (1 - et.delta) / et.E[i]; }
double b_de(const EtatsCouches& et, std::size_t i) { return et.b_dens.empty() ? et.sc[i] / et.D : et.b_dens[i]; }

Vec delta_cl(const EtatsCouches& et) {
  Vec d(et.n());
  for (std::size_t i = 0; i < d.size(); ++i) d[i] = et.fermeture_lumens * std::max(et.eD[i] - ey_de(et, i), 0.0);
  return d;
}

double produit(const Vec& a, const Vec& b) {
  double s = 0.0;
  for (std::size_t i = 0; i < a.size(); ++i) s += a[i] * b[i];
  return s;
}

}  // namespace

ValeurPente amorce_contact(const Vec& x, const Vec& d) {
  const std::size_t n = x.size();
  ValeurPente r{x, Vec(n, 1.0)};
  if (std::none_of(d.begin(), d.end(), [](double v) { return v > 0; })) return r;
  for (std::size_t i = 0; i < n; ++i) {
    const double di = std::max(val(d, i), 1e-12);
    r.v[i] = x[i] < di ? x[i] * x[i] / (2 * di) : x[i] - di / 2;
    r.dv[i] = x[i] < di ? x[i] / di : 1.0;
  }
  return r;
}

Reperes reperes_squelette(const EtatsCouches& et) {
  const std::size_t n = et.n();
  Reperes r{Vec(n), Vec(n), Vec(n)};
  for (std::size_t i = 0; i < n; ++i) {
    r.ey[i] = ey_de(et, i);
    r.eD[i] = et.eD[i];
    r.e1[i] = et.eD[i] * (1.0 - std::pow(et.D, -1.0 / et.m));
  }
  return r;
}

ValeurPente squelette(const Vec& p, const EtatsCouches& et) {
  const std::size_t n = p.size();
  ValeurPente r{Vec(n), Vec(n)};
  Vec x(n), ey(n);
  for (std::size_t i = 0; i < n; ++i) {
    ey[i] = ey_de(et, i);
    x[i] = std::max(p[i] - ey[i], 0.0);
  }
  ValeurPente g;
  const bool additive = et.loi == LoiDensification::additive;
  if (additive && et.m == 1.0) g = amorce_contact(x, delta_cl(et));
  for (std::size_t i = 0; i < n; ++i) {
    const double lo = et.sc[i] * (1 - et.delta);
    const double eD = et.eD[i];
    const double e1 = eD * (1.0 - std::pow(et.D, -1.0 / et.m));
    double post, dpost;
    if (additive) {
      const double a = 2 * et.delta * et.sc[i] / std::max(e1 - ey[i], 1e-9);
      const double b = b_de(et, i);
      const double L = std::max(eD - p[i], 1e-9);
      if (et.m == 1.0) {
        post = lo + a * x[i] + b * g.v[i] / L;
        dpost = a + b * (g.dv[i] * L + g.v[i]) / (L * L);
      } else {
        const double Ly = std::max(eD - ey[i], 1e-9);
        const double rr = p[i] > ey[i] ? Ly / L : 1.0;
        post = lo + a * x[i] + b * (std::pow(rr, et.m) - 1.0);
        dpost = a + (p[i] > ey[i] ? b * et.m * std::pow(rr, et.m) / L : 0.0);
      }
    } else {
      const double hi = et.sc[i] * (1 + et.delta);
      const double pl = lo + (hi - lo) * x[i] / std::max(e1 - ey[i], 1e-9);
      const double dpl = (hi - lo) / std::max(e1 - ey[i], 1e-9) * 1.0;
      const double L = std::max(eD - p[i], 1e-9);
      const double de = hi / et.D * std::pow(eD / L, et.m);
      const double dde = de * et.m / L;
      post = p[i] <= e1 ? pl : de;
      dpost = p[i] <= e1 ? dpl : dde;
    }
    r.v[i] = p[i] < ey[i] ? et.E[i] * p[i] : post;
    r.dv[i] = p[i] < ey[i] ? et.E[i] : dpost;
  }
  return r;
}

Vec module_decharge(const Vec& p, const EtatsCouches& et) {
  Vec r(p.size());
  for (std::size_t i = 0; i < p.size(); ++i) {
    double E = et.E[i];
    if (!et.E_r.empty()) {  // E14 : parois effondrées → module relaxé
      const double ey = std::max(et.sc[i] * (1 - et.delta) / et.E[i], 1e-6);
      E = et.E_r[i] + (et.E[i] - et.E_r[i]) * std::exp(-std::fabs(p[i]) / ey);
    }
    r[i] = E / std::pow(clip(1.0 - p[i], 0.05, 1.0), 3.0);
  }
  return r;
}

ValeurPente limite(const Vec& ep, const EtatsCouches& et) {
  const std::size_t n = ep.size();
  Vec q(n);
  for (std::size_t i = 0; i < n; ++i) q[i] = ep[i] + ey_de(et, i);
  ValeurPente s = squelette(q, et);
  if (et.beta > 0)
    for (std::size_t i = 0; i < n; ++i) {
      const double g = 1.0 - et.beta * std::exp(-ep[i] / et.eps_t);
      const double dg = et.beta / et.eps_t * std::exp(-ep[i] / et.eps_t);
      const double sb = s.v[i];
      s.v[i] = sb * g;
      s.dv[i] = s.dv[i] * g + sb * dg;
    }
  if (et.pic > 0)
    for (std::size_t i = 0; i < n; ++i) {
      const bool voisin = !et.ep_voisin.empty();
      const bool local = ep[i] >= (voisin ? et.ep_voisin[i] : 0.0);
      const double x = voisin ? std::max(ep[i], et.ep_voisin[i]) : ep[i];
      const double g = 1.0 + et.pic * std::exp(-x / et.eps_t);
      const double dg = local ? -et.pic / et.eps_t * std::exp(-x / et.eps_t) : 0.0;
      const double sb = s.v[i];
      s.v[i] = sb * g;
      s.dv[i] = s.dv[i] * g + sb * dg;
    }
  return s;
}

ValeurPente contact(const Vec& eps, const EtatsCouches& et, const Vec& s_fix) {
  const std::size_t n = eps.size();
  Vec x(n), L(n);
  for (std::size_t i = 0; i < n; ++i) {
    L[i] = std::max(et.eD[i] - eps[i], 1e-6);
    x[i] = std::max(eps[i] - ey_de(et, i) - val(s_fix, i), 0.0);
  }
  const ValeurPente g = amorce_contact(x, delta_cl(et));
  ValeurPente r{Vec(n), Vec(n)};
  for (std::size_t i = 0; i < n; ++i) {
    const double b = b_de(et, i);
    r.v[i] = b * g.v[i] / L[i];
    r.dv[i] = x[i] > 0 ? b * (g.dv[i] * L[i] + g.v[i]) / (L[i] * L[i]) : 0.0;
  }
  return r;
}

Vec fixation(const Vec& eps, const Vec& s_fix, const EtatsCouches& et, double dt_s, double tau_s) {
  Vec r(eps.size());
  for (std::size_t i = 0; i < eps.size(); ++i) {
    const double x = std::max(eps[i] - ey_de(et, i) - val(s_fix, i), 0.0);
    r[i] = val(s_fix, i) + x * (1.0 - std::exp(-dt_s / std::max(tau_s, 1e-9)));
  }
  return r;
}

ValeurPente seuil_parois(const Vec& ep, const EtatsCouches& et) {
  ValeurPente r{Vec(ep.size()), Vec(ep.size())};
  for (std::size_t i = 0; i < ep.size(); ++i) {
    const double lo = et.sc[i] * (1 - et.delta);
    const double ey = lo / et.E[i];
    const double e1 = et.eD[i] * (1.0 - std::pow(et.D, -1.0 / et.m));
    const double a = 2 * et.delta * et.sc[i] / std::max(e1 - ey, 1e-9);
    r.v[i] = lo + a * ep[i];
    r.dv[i] = a * 1.0;
  }
  return r;
}

ResultatPas pas(double u_mm, const Vec& h0, Vec eps_prec, Vec ep_prec, double s_prec, EtatsCouches& et,
                double aire_mm2, double k_N_mm, double dt_s, double C, const Vec& q0, double eps_ref, int it_max,
                double tol) {
  const std::size_t n = h0.size();
  const double souple = k_N_mm > 0 ? aire_mm2 / k_N_mm : 0.0;
  const double ln_ref = std::log(eps_ref * dt_s);
  Vec q = q0.empty() ? Vec(n, ln_ref - 8.0) : q0;
  double sig = std::max(s_prec, 0.0);
  Vec eD_lim(n);
  for (std::size_t i = 0; i < n; ++i) eD_lim[i] = et.eD[i] - 1e-6;
  const Vec pp = et.p_pores.empty() ? Vec(n, 0.0) : et.p_pores;  // contrainte effective σ' = σ − p
  const Vec pp0 = et.p_pores_prec.empty() ? pp : et.p_pores_prec;
  if (!et.d_ms.empty())  // E6 : fluage mécanosorptif (explicite)
    for (std::size_t i = 0; i < n; ++i) {
      const double dms = std::min(et.d_ms[i], 0.5 * std::max(eD_lim[i] - ep_prec[i], 0.0));
      ep_prec[i] = ep_prec[i] + dms;
      eps_prec[i] = eps_prec[i] + dms;
    }
  if (!et.d_libre.empty())  // E6 : retrait hydrique
    for (std::size_t i = 0; i < n; ++i) eps_prec[i] = eps_prec[i] + et.d_libre[i];
  if (et.pic > 0) {
    const double moy = std::accumulate(h0.begin(), h0.end(), 0.0) / static_cast<double>(n);
    et.ep_voisin = moyenne_non_locale(ep_prec, h0, std::max(et.l_bande_mm, 3.0 * moy));
  }
  Vec dp(n), ep(n), r(n), drq(n), dRq(n), dq(n);
  int it = 0;
  for (; it < it_max; ++it) {
    for (std::size_t i = 0; i < n; ++i) {
      q[i] = clip(q[i], -400.0, 0.0);
      dp[i] = clip(std::exp(q[i]), 1e-170, std::max(eD_lim[i] - ep_prec[i], 1e-14) * 0.999);
      q[i] = std::log(dp[i]);
      ep[i] = ep_prec[i] + dp[i];
    }
    ValeurPente s = limite(ep, et);
    const Vec Eu = module_decharge(ep, et);
    double R = 0.0, dRs = 0.0;
    for (std::size_t i = 0; i < n; ++i) {
      const double sy = std::max(s.v[i], 1e-12);
      r[i] = C * (q[i] - ln_ref) - (sig - pp[i]) / sy + 1.0;
      const double eps = eps_prec[i] + ((sig - pp[i]) - (s_prec - pp0[i])) / Eu[i] + dp[i];
      R += h0[i] * eps;
      drq[i] = C + (sig - pp[i]) * s.dv[i] * dp[i] / (sy * sy);
      s.v[i] = sy;
      dRq[i] = h0[i] * dp[i];
      dRs += h0[i] / Eu[i];
    }
    R = R + sig * souple - u_mm;
    dRs = dRs + souple;
    double num = 0.0, den = 0.0;
    for (std::size_t i = 0; i < n; ++i) {
      num += dRq[i] * (r[i] / drq[i]);
      den += dRq[i] * ((-1.0 / s.v[i]) / drq[i]);
    }
    num = R - num;
    den = dRs - den;
    const double ds = -num / den;
    double dq_max = 0.0;
    for (std::size_t i = 0; i < n; ++i) {
      dq[i] = clip(-(r[i] + (-1.0 / s.v[i]) * ds) / drq[i], -3.0, 3.0);
      dq_max = std::max(dq_max, std::fabs(dq[i]));
    }
    double sig_new = sig + ds;
    if (sig_new < 0) sig_new = 0.5 * sig;
    sig = sig_new;
    for (std::size_t i = 0; i < n; ++i) q[i] = q[i] + dq[i];
    if (std::fabs(ds) < tol * std::max(sig, 1e-6) && dq_max < 1e-8) {
      ++it;
      break;
    }
  }
  ResultatPas res;
  res.sigma = sig;
  res.iterations = it;
  res.ep.resize(n);
  res.eps.resize(n);
  res.q.resize(n);
  for (std::size_t i = 0; i < n; ++i) {
    dp[i] = clip(std::exp(clip(q[i], -400.0, 0.0)), 1e-170, std::max(eD_lim[i] - ep_prec[i], 1e-14) * 0.999);
    res.ep[i] = ep_prec[i] + dp[i];
  }
  const Vec Eu = module_decharge(res.ep, et);
  for (std::size_t i = 0; i < n; ++i) {
    res.eps[i] = eps_prec[i] + ((sig - pp[i]) - (s_prec - pp0[i])) / Eu[i] + dp[i];
    res.q[i] = std::log(dp[i]);
  }
  return res;
}

ResultatPas pas_deux_branches(double u_mm, const Vec& h0, const Vec& eps_prec, const Vec& ep_prec, const Vec& sw_prec,
                              const EtatsCouches& et, double aire_mm2, double k_N_mm, double dt_s, double C,
                              const Vec& q0, double eps_ref, int it_max, double tol, const Vec& s_fix) {
  const std::size_t n = h0.size();
  const double souple = k_N_mm > 0 ? aire_mm2 / k_N_mm : 0.0;
  const double ln_ref = std::log(eps_ref * dt_s);
  Vec q = q0.empty() ? Vec(n, ln_ref - 8.0) : q0;
  const ValeurPente c0 = contact(eps_prec, et, s_fix);
  const Vec& kc = c0.dv;
  Vec S0(n);
  for (std::size_t i = 0; i < n; ++i) S0[i] = c0.v[i] + sw_prec[i];
  double sig = std::max(produit(h0, S0) / std::accumulate(h0.begin(), h0.end(), 0.0), 0.0);
  Vec eD_lim(n);
  for (std::size_t i = 0; i < n; ++i) eD_lim[i] = et.eD[i] - 1e-6;
  Vec dp(n), ep(n), r(n), drq(n), drs(n), dRq(n), dq(n);
  int it = 0;
  for (; it < it_max; ++it) {
    for (std::size_t i = 0; i < n; ++i) {
      q[i] = clip(q[i], -400.0, 0.0);
      dp[i] = clip(std::exp(q[i]), 1e-170, std::max(eD_lim[i] - ep_prec[i], 1e-14) * 0.999);
      q[i] = std::log(dp[i]);
      ep[i] = ep_prec[i] + dp[i];
    }
    const ValeurPente s = seuil_parois(ep, et);
    const Vec Eu = module_decharge(ep, et);
    double R = 0.0, dRs = 0.0;
    for (std::size_t i = 0; i < n; ++i) {
      const double sy = std::max(s.v[i], 1e-12);
      const double Kt = Eu[i] + kc[i];
      const double de = (sig - S0[i] + Eu[i] * dp[i]) / Kt;
      const double sw = sw_prec[i] + Eu[i] * (de - dp[i]);
      r[i] = C * (q[i] - ln_ref) - sw / sy + 1.0;
      R += h0[i] * (eps_prec[i] + de);
      const double dsw_q = -Eu[i] * kc[i] * dp[i] / Kt;
      drq[i] = C - dsw_q / sy + sw * s.dv[i] * dp[i] / (sy * sy);
      drs[i] = -(Eu[i] / Kt) / sy;
      dRq[i] = h0[i] * Eu[i] * dp[i] / Kt;
      dRs += h0[i] / Kt;
    }
    R = R + sig * souple - u_mm;
    dRs = dRs + souple;
    double num = 0.0, den = 0.0;
    for (std::size_t i = 0; i < n; ++i) {
      num += dRq[i] * (r[i] / drq[i]);
      den += dRq[i] * (drs[i] / drq[i]);
    }
    num = R - num;
    den = dRs - den;
    const double ds = -num / den;
    double dq_max = 0.0;
    for (std::size_t i = 0; i < n; ++i) {
      dq[i] = clip(-(r[i] + drs[i] * ds) / drq[i], -3.0, 3.0);
      dq_max = std::max(dq_max, std::fabs(dq[i]));
    }
    double sig_new = sig + ds;
    if (sig_new < 0) sig_new = 0.5 * sig;
    sig = sig_new;
    for (std::size_t i = 0; i < n; ++i) q[i] = q[i] + dq[i];
    if (std::fabs(ds) < tol * std::max(sig, 1e-6) && dq_max < 1e-8) {
      ++it;
      break;
    }
  }
  ResultatPas res;
  res.sigma = sig;
  res.iterations = it;
  res.ep.resize(n);
  res.eps.resize(n);
  res.q.resize(n);
  res.sw.resize(n);
  for (std::size_t i = 0; i < n; ++i) {
    dp[i] = clip(std::exp(clip(q[i], -400.0, 0.0)), 1e-170, std::max(eD_lim[i] - ep_prec[i], 1e-14) * 0.999);
    res.ep[i] = ep_prec[i] + dp[i];
  }
  const Vec Eu = module_decharge(res.ep, et);
  for (std::size_t i = 0; i < n; ++i) {
    const double de = (sig - S0[i] + Eu[i] * dp[i]) / (Eu[i] + kc[i]);
    res.eps[i] = std::min(eps_prec[i] + de, et.eD[i] - 1e-6);
    res.sw[i] = sw_prec[i] + Eu[i] * (de - dp[i]);
    res.q[i] = std::log(dp[i]);
  }
  return res;
}

ResultatPas pas_force_deux(double sig, const Vec& eps_prec, const Vec& ep_prec, const Vec& sw_prec, const Vec& s_fix,
                           const EtatsCouches& et, double dt_s, double C, double eps_ref, int it) {
  const std::size_t n = eps_prec.size();
  Vec abs_ep(n), ep_pos(n);
  for (std::size_t i = 0; i < n; ++i) {
    abs_ep[i] = std::fabs(ep_prec[i]);
    ep_pos[i] = std::max(ep_prec[i], 0.0);
  }
  const Vec Eu = module_decharge(abs_ep, et);
  const ValeurPente sp = seuil_parois(ep_pos, et);
  const double k = eps_ref * dt_s;
  ResultatPas res;
  res.sigma = sig;
  res.ep.resize(n);
  res.eps.resize(n);
  res.sw.resize(n);
  for (std::size_t i = 0; i < n; ++i) {
    const double sy = std::max(sp.v[i], 1e-9);
    const double sf = val(s_fix, i);
    auto dpf = [&](double sw) {
      const double signe = sw > 0 ? 1.0 : (sw < 0 ? -1.0 : 0.0);
      return signe * k * std::exp(std::min((std::fabs(sw) / sy - 1.0) / C, 50.0));
    };
    // ε de la branche de contact pour la charge y = σ − σ_w (inverse de f_c, Δ_cl = 0)
    const double ey = et.sc[i] * (1 - et.delta) / et.E[i];
    const double b = b_de(et, i);
    auto eps_contact = [&](double y) {
      const double e0 = ey + sf;
      y = std::max(y, 0.0);
      return (y * et.eD[i] + b * e0) / (y + b);
    };
    const double dp_o = dpf(sig);
    const double e_o = eps_prec[i] + (sig - sw_prec[i]) / Eu[i] + dp_o;
    const bool ouvert = e_o <= ey + sf;
    double lo = std::min(sw_prec[i], sig) - 5.0 * sy - 1.0, hi = sig;
    for (int j = 0; j < it; ++j) {
      const double mid = 0.5 * (lo + hi);
      const double dp = dpf(mid);
      const double g = mid - sw_prec[i] - Eu[i] * (eps_contact(sig - mid) - eps_prec[i] - dp);
      if (g < 0)
        lo = mid;
      else
        hi = mid;
    }
    double sw, e_new, dp;
    if (ouvert) {
      sw = sig;
      e_new = e_o;
      dp = dp_o;
    } else {
      sw = 0.5 * (lo + hi);
      dp = dpf(sw);
      e_new = eps_contact(sig - sw);
    }
    res.ep[i] = ep_prec[i] + dp;
    res.eps[i] = std::min(e_new, et.eD[i] - 1e-6);
    res.sw[i] = sw;
  }
  return res;
}

}  // namespace densif::mecanique
