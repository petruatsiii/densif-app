#pragma once
// Lois physiques du v6, portées ligne à ligne de densif6/physique/*.py (une fonction Python = une fonction ici, même
// nom, même ordre des opérations). p : tableau des paramètres (parametres.hpp).
#include <cmath>
#include <vector>

#include "densif6/parametres.hpp"

namespace densif6 {

constexpr double R_GAZ = 8.314;
constexpr double K_B = 1.380649e-23;
constexpr double EPS_REF = 1.0 / 60.0;
constexpr double H_PLANCK = 6.62607015e-34;
constexpr double PI = 3.141592653589793;
constexpr double PI2 = 9.869604401089358;  // math.pi ** 2
constexpr double P_ATM = 101325.0;
constexpr double M_EAU = 0.018015;

// --- transition_vitreuse.py ---------------------------------------------------------------------------------
inline double tg_kwei_C(double M, double Tg1_K, double k, double q, double Tg_eau_K) {
  if (M < 0.0) M = 0.0;
  const double w2 = M / (1.0 + M);
  const double w1 = 1.0 - w2;
  return (w1 * Tg1_K + k * w2 * Tg_eau_K) / (w1 + k * w2) + q * w1 * w2 - 273.15;
}
inline double tg_lignine_C(double M, const double* p) { return tg_kwei_C(M, p[P_TgL_K], p[P_kL], p[P_qL], p[P_Tg_eau_K]); }
inline double tg_hemicelluloses_C(double M, const double* p) {
  return tg_kwei_C(M, p[P_TgH_K], p[P_kH], p[P_qH], p[P_Tg_eau_K]);
}

// --- mobilite.py -------------------------------------------------------------------------------------------
inline double tau_mobilite_s(double T_C, double Ts, const double* p) {
  if (Ts >= 0.0) {
    const double lg = -p[P_C1] * Ts / (p[P_C2] + Ts);
    return p[P_tau_g] * std::pow(10.0, lg);
  }
  const double TK = T_C + 273.15;
  const double Tg = TK - Ts;
  double x = p[P_Ea_bas] / R_GAZ * (1.0 / TK - 1.0 / Tg);
  if (x > 300.0) x = 300.0;
  return p[P_tau_g] * std::exp(x);
}
inline double tau_fixation_s(double T_C, double a_w, const double* p) {
  const double TK = T_C + 273.15;
  const double tv = p[P_tau_fix180] * std::exp(p[P_Ea_fix] / R_GAZ * (1.0 / TK - 1.0 / 453.15));
  if (a_w < 0.0) a_w = 0.0;
  if (a_w > 1.0) a_w = 1.0;
  return 1.0 / (a_w / tv + 1.0 / (p[P_rapport_sec] * tv));
}

// --- paroi.py ----------------------------------------------------------------------------------------------
inline double logistique_descendante(double x, double w) {
  const double z = x / w;
  if (z > 40.0) return 0.0;
  if (z < -40.0) return 1.0;
  return 1.0 / (1.0 + std::exp(z));
}
inline double softplus(double x, double w) {
  const double z = x / w;
  if (z > 40.0) return x;
  return w * std::log1p(std::exp(z));
}
inline double halpin_tsai_k(double Ef, double Em, double Vf, double xi) {
  const double eta = (Ef / Em - 1.0) / (Ef / Em + xi);
  return Em * (1.0 + xi * eta * Vf) / (1.0 - eta * Vf);
}
// Part de la contrainte vitreuse encore présente après une flexion à vitesse constante pendant t = u τ
inline double retention(double u) {
  if (u < 1e-6) return 1.0 - 0.5 * u;
  if (u > 700.0) return 1.0 / u;
  return (1.0 - std::exp(-u)) / u;
}
inline double module_paroi_memoire(double TsL, double TsH, double zL, double zH, const double* p) {
  const double tL = TsL < 0.0 ? TsL : 0.0;
  const double tH = TsH < 0.0 ? TsH : 0.0;
  const double rL = p[P_Em_r_ratio];
  const double rH = p[P_rH_ratio] >= 0.0 ? p[P_rH_ratio] : rL;
  const double EL = p[P_EL_g] * (rL + (std::exp(-p[P_s_g] * (tL - p[P_Tref_star])) - rL) * zL);
  const double EH = p[P_EH_g] * (rH + (std::exp(-p[P_s_g] * (tH - p[P_Tref_star])) - rH) * zH);
  return halpin_tsai_k(p[P_E_c], p[P_xL] * EL + p[P_xH] * EH, p[P_Vc], p[P_xi]);
}
inline double module_constituant(double Eg, double Ts, double T_C, double t_obs, const double* p, double r = -1.0) {
  const double Er = (r < 0.0 ? p[P_Em_r_ratio] : r) * Eg;
  const double tsg = Ts < 0.0 ? Ts : 0.0;
  const double Egt = Eg * std::exp(-p[P_s_g] * (tsg - p[P_Tref_star]));
  double u = t_obs / tau_mobilite_s(T_C, Ts, p);
  if (p[P_opt_visco_mem] > 0.5) return Er + (Egt - Er) * retention(u);
  if (p[P_beta_r] < 0.999) u = u > 1e-300 ? std::exp(p[P_beta_r] * std::log(u)) : 0.0;
  return Er + (Egt - Er) / (1.0 + u);
}
inline double module_paroi(double TsL, double TsH, double T_C, double t_obs, const double* p) {
  const double TsHe = p[P_opt_hemi_liees] > 0.5 ? p[P_Tref_star] : TsH;
  const double Em = p[P_xL] * module_constituant(p[P_EL_g], TsL, T_C, t_obs, p) +
                    p[P_xH] * module_constituant(p[P_EH_g], TsHe, T_C, t_obs, p, p[P_rH_ratio]);
  return halpin_tsai_k(p[P_E_c], Em, p[P_Vc], p[P_xi]);
}
inline double module_paroi_caoutchouc(const double* p) {
  double Em = p[P_Em_r_ratio] * (p[P_xL] * p[P_EL_g] + p[P_xH] * p[P_EH_g]);
  if (p[P_opt_caoutchouc_unique] > 0.5)
    Em = p[P_Em_r_ratio] * p[P_xL] * p[P_EL_g] + p[P_rH_ratio] * p[P_xH] * p[P_EH_g];
  return halpin_tsai_k(p[P_E_c], Em, p[P_Vc], p[P_xi]);
}
inline double module_paroi_vitreux_ref(const double* p) {
  const double Em = p[P_xL] * p[P_EL_g] + p[P_xH] * p[P_EH_g];
  return halpin_tsai_k(p[P_E_c], Em, p[P_Vc], p[P_xi]);
}
// Seuil d'écoulement de la paroi (MPa), loi d'Eyring complète avec le même V* que la vitesse et la relaxation (v6.5)
inline double seuil_eyring(double Ew, double EN, double Ev, double T_C, const double* p) {
  const double TK = p[P_opt_seuil_chaud] > 0.5 ? T_C + 273.15 : 293.15;  // ablation : seuil figé à 20 °C
  const double s = p[P_sig_0] - K_B * TK / p[P_Vact_m3] * 1e-6 * std::log(K_B * TK / H_PLANCK / EPS_REF);
  if (s <= 0.0 || Ew <= EN) return 0.0;
  return s * (Ew - EN) / (Ev - EN);
}
// Rampe linéaire de la v6.0–6.3 (option seuil_eyring = false)
inline double seuil_paroi(double TsL, double TsH, const double* p) {
  const double w = p[P_w_C];
  return p[P_sig_y100] * (p[P_xL] * softplus(-TsL, w) + p[P_xH] * softplus(-TsH, w)) / 100.0;
}

// --- cellules.py -------------------------------------------------------------------------------------------
struct ProprietesCellule {
  double s_c, psi_c, eD, E0, sv;
};
inline ProprietesCellule proprietes(double tl, double rr, double Ew, double EN, double sys_, double M, double T_C,
                                    double Ew_el, const double* p) {
  double tl2 = tl * tl;
  double tl3 = tl2 * tl;
  if (p[P_opt_mousse] > 0.5) {  // cellules ouvertes en 3 dimensions : ρr² (flambement, réseau), ρr^1.5 (charnières)
    tl3 = rr * rr;
    tl2 = rr * std::sqrt(rr);
  }
  const double s_el = p[P_C_el] * Ew * tl3;
  const double s_N = p[P_C_el] * EN * tl3;
  const double s_pl = p[P_C_pl] * sys_ * tl2;
  const double a = s_pl + s_N;
  const double n = p[P_n_min];
  double s_c = std::pow(std::pow(s_el, -n) + std::pow(a, -n), -1.0 / n);
  const double wb = std::pow(s_c / s_el, n);
  double psi_c = wb + (1.0 - wb) * s_N / a;
  if (p[P_opt_flambement] < 0.5) {  // ablation : charnières et réseau seuls
    s_c = a;
    psi_c = s_N / a;
  } else if (p[P_opt_charnieres] < 0.5) {  // ablation : flambement élastique seul
    s_c = s_el;
    psi_c = 1.0;
  }
  const double Mg = M < 0.30 ? M : 0.30;
  double eD = 1.0 - p[P_alpha] * rr * (1.0 + Mg * p[P_rho_s] / 1000.0);
  if (eD < 0.05) eD = 0.05;
  const double E0 = p[P_C_E] * Ew_el * std::pow(rr, p[P_n_E]);
  double sv;
  if (p[P_opt_C_constant] > 0.5) sv = K_B * (T_C + 273.15) / p[P_Vact_m3] / 1e8 * s_c;
  else sv = K_B * (T_C + 273.15) / p[P_Vact_m3] / 1e6 * p[P_C_pl] * tl2;
  return {s_c, psi_c, eD, E0, sv * p[P_f_vitesse]};
}

struct Valeur2 {
  double a, b;
};
inline Valeur2 contact1(double x, double s_c, double eD, double D, bool ga) {
  double g = eD - x;
  if (g < 1e-9) g = 1e-9;
  if (ga) {
    const double u = eD / (D * g) - 1.0;
    const double w = 0.02;
    const double q = std::sqrt(u * u + w * w);
    return {s_c * 0.5 * (u + q), s_c * 0.5 * (1.0 + u / q) * eD / (D * g * g)};
  }
  if (x <= 0.0) return {0.0, s_c / D / eD};
  return {s_c / D * x / g, s_c / D * eD / (g * g)};
}
inline Valeur2 contact(double x, double s_c, double eD, const double* p) {
  const double D = p[P_D_dens];
  const bool ga = p[P_opt_densif] > 0.5;
  const double s = p[P_s_eD];
  if (s <= 0.0) return contact1(x, s_c, eD, D, ga);
  const double r3 = std::sqrt(3.0);
  double sd = 0.0, dsd = 0.0;
  for (int k = 0; k < 3; ++k) {
    const double xk = (k - 1) * r3;
    const double wk = k == 1 ? 2.0 / 3.0 : 1.0 / 6.0;
    double ek = 1.0 - (1.0 - eD) * std::exp(s * xk - 0.5 * s * s);
    if (ek < 0.05) ek = 0.05;
    const Valeur2 v = contact1(x, s_c, ek, D, ga);
    sd += wk * v.a;
    dsd += wk * v.b;
  }
  return {sd, dsd};
}
inline double module_actuel(double E0, double x, double nE) {
  double u = 1.0 - x;
  if (u < 0.02) u = 0.02;
  return E0 / std::pow(u, nE);
}
inline Valeur2 fraction_rappel(double x, double x0, double d0, double ds0, double psi, double xy) {
  const double D = x - x0;
  const double c = D > 0.0 ? psi : 1.0;
  const double d = d0 + c * D;
  const double s = ds0 + c * D;
  double f, df;
  if (s <= 1e-14) {
    f = 1.0;
    df = 0.0;
  } else {
    f = d / s;
    df = c * (ds0 - d0) / (s * s);
  }
  if (f > 1.0) {
    f = 1.0;
    df = 0.0;
  }
  if (f < 0.0) {
    f = 0.0;
    df = 0.0;
  }
  if (x < xy) {
    const double g = x > 0.0 ? x / xy : 0.0;
    return {f * g, df * g + f / xy};
  }
  return {f, df};
}
struct Vitesse {
  double r, drdx, drds;
};
inline Vitesse vitesse(double sig, double x, double x0, double d0, double ds0, double psi, double s_c, double psi_c,
                       double eD, double sv0, double xy, double tau_r, const double* p) {
  const Valeur2 c = contact(x, s_c, eD, p);
  const double sd = c.a, dsd = c.b;
  const double kc = p[P_opt_contacts_elastiques];
  const double kn = p[P_opt_collage_total] > 0.5 ? kc : 1.0;
  const double smax = kn * psi_c * s_c + kc * sd;
  const Valeur2 fr = fraction_rappel(x, x0, d0, ds0, psi, xy);
  const double f = fr.a, df = fr.b;
  const double sB = smax * f;
  const double dsB = kc * dsd * f + smax * df;
  const double sAc = (1.0 - kn * psi_c) * s_c + (1.0 - kc) * sd;
  const double sv = sv0 * (1.0 + sd / s_c);
  const double sA = sig - sB;
  double a1 = (sA - sAc) / sv;
  double a2 = (-sA - sAc) / sv;
  if (a1 > 600.0) a1 = 600.0;
  if (a2 > 600.0) a2 = 600.0;
  const double e1 = std::exp(a1);
  const double e2 = std::exp(a2);
  const double k2 = p[P_opt_recouvrance_mobilite] > 0.5 ? 1.0 / tau_r : EPS_REF;
  const double r = EPS_REF * e1 - k2 * e2;
  const double drds = (EPS_REF * e1 + k2 * e2) / sv;
  return {r, -drds * dsB, drds};
}
inline double part_elastique(double x, double s_c, double psi_c, double eD, const double* p) {
  const double sd = contact(x, s_c, eD, p).a;
  const double kc = p[P_opt_contacts_elastiques];
  const double kn = p[P_opt_collage_total] > 0.5 ? kc : 1.0;
  return (kn * psi_c * s_c + kc * sd) / (s_c + sd);
}
inline Valeur2 ecrasement(double sig, double x0, double d0, double ds0, double dt, double s_c, double psi_c, double eD,
                          double sv0, double xy, double tau_r, const double* p) {
  const double psi = part_elastique(x0, s_c, psi_c, eD, p);
  double lo = x0 - d0;
  if (lo < 0.0) lo = 0.0;
  double hi = eD * (1.0 - 1e-7);
  if (x0 > hi) return {hi, 0.0};  // couche déjà pleine qui reprend de l'eau : la paroi gonfle et repousse
  Vitesse v = vitesse(sig, lo, x0, d0, ds0, psi, s_c, psi_c, eD, sv0, xy, tau_r, p);
  if (lo - x0 - dt * v.r >= 0.0) return {lo, 0.0};
  v = vitesse(sig, hi, x0, d0, ds0, psi, s_c, psi_c, eD, sv0, xy, tau_r, p);
  if (hi - x0 - dt * v.r <= 0.0) return {hi, 0.0};
  double x = x0;
  if (x < lo) x = lo;
  for (int it = 0; it < 80; ++it) {
    v = vitesse(sig, x, x0, d0, ds0, psi, s_c, psi_c, eD, sv0, xy, tau_r, p);
    const double H = x - x0 - dt * v.r;
    if (H > 0.0) hi = x;
    else lo = x;
    const double Hp = 1.0 - dt * v.drdx;
    double xn = x - H / Hp;
    if (!(xn > lo && xn < hi)) xn = 0.5 * (lo + hi);
    if (std::fabs(xn - x) < 1e-14 || hi - lo < 1e-14) {
      x = xn;
      break;
    }
    x = xn;
  }
  v = vitesse(sig, x, x0, d0, ds0, psi, s_c, psi_c, eD, sv0, xy, tau_r, p);
  const double Hp = 1.0 - dt * v.drdx;
  return {x, dt * v.drds / Hp};
}

// --- eau.py ------------------------------------------------------------------------------------------------
inline double p_sat_Pa(double T_C) {
  if (T_C < 99.0) return 133.322 * std::pow(10.0, 8.07131 - 1730.63 / (233.426 + T_C));
  return 133.322 * std::pow(10.0, 8.14019 - 1810.94 / (244.485 + T_C));
}
// Table a_w(M, T) : 101 températures (0 à 200 °C) × 401 humidités (0 à 0.40), rangée par lignes de T.
struct TableActivite {
  std::vector<double> v;  // 101 × 401
  double at(int j, int i) const { return v[static_cast<size_t>(j) * 401 + i]; }
};
const TableActivite& table_selon(bool prolongee);
double M_isotherme(double h, double T_C, bool prolongee);  // humidité d'équilibre (kg/kg)

inline double activite(double M, double T_C, const TableActivite& tab, double T_iso_max) {
  double T = T_C;
  if (T > T_iso_max) T = T_iso_max;
  if (T < 0.0) T = 0.0;
  double x = M / 0.001;
  if (!(x >= 0.0)) x = 0.0;  // NaN compris : jamais de lecture hors de la table
  if (x > 399.999) return 1.0;
  double y = T / 2.0;
  if (y > 99.999) y = 99.999;
  if (!(y >= 0.0)) y = 0.0;
  const int i = static_cast<int>(x);
  const int j = static_cast<int>(y);
  const double fx = x - i;
  const double fy = y - j;
  const double a = tab.at(j, i) * (1 - fx) + tab.at(j, i + 1) * fx;
  const double b = tab.at(j + 1, i) * (1 - fx) + tab.at(j + 1, i + 1) * fx;
  return a * (1 - fy) + b * fy;
}
inline double rho_vapeur(double M, double T_C, const TableActivite& tab, double T_iso_max) {
  return activite(M, T_C, tab, T_iso_max) * p_sat_Pa(T_C) * M_EAU / (R_GAZ * (T_C + 273.15));
}
inline double rho_vapeur_patm(double T_C) { return P_ATM * M_EAU / (R_GAZ * (T_C + 273.15)); }
inline double chaleur_desorption_J_kg(double T_C, double M, const double* p) {
  return (2501.0 - 2.42 * T_C) * 1e3 + p[P_Qs0] * 1e3 * std::exp(-p[P_Qs_dec] * 100.0 * M);
}
inline double diffusivite_vapeur_air(double T_C, const double* p) {
  return p[P_Dva0] * std::pow((T_C + 273.15) / 273.15, 1.75);
}

// Eau liée en travers de la paroi (m²/s, Siau 1984) ; M en kg/kg
inline double diffusivite_eau_liee_M(double T_C, double M) {
  double Mp = 100.0 * M;
  if (Mp > 30.0) Mp = 30.0;
  return 7e-6 * std::exp(-(38500.0 - 290.0 * Mp) / (R_GAZ * (T_C + 273.15)));
}
// Diffusion de l'humidité en travers du bois (m²/s) : paroi et lumen en série (Siau ; Suchomelová et al. 2019, éq. 5)
inline double diffusivite_transverse(double M, double T_C, double va, double rho_s, const double* p,
                                     const TableActivite& tab, double T_iso_max) {
  if (va < 0.01) va = 0.01;
  double m1 = M - 0.004;
  if (m1 < 0.0) m1 = 0.0;
  const double m2 = M + 0.004;
  double pente = (rho_vapeur(m2, T_C, tab, T_iso_max) - rho_vapeur(m1, T_C, tab, T_iso_max)) / (m2 - m1);
  if (pente < 1e-6) pente = 1e-6;
  double sec = 1.0 - rho_vapeur(M, T_C, tab, T_iso_max) / rho_vapeur_patm(T_C);
  if (sec < 0.02) sec = 0.02;
  const double Dl = diffusivite_vapeur_air(T_C, p) / sec * pente * (1.0 + M * rho_s / 1000.0) / rho_s;
  const double Dp = diffusivite_eau_liee_M(T_C, M);
  const double a = std::sqrt(va);
  return Dp * Dl / (Dp + (1.0 - a) * Dl) / (1.0 - va);
}
// Plaque séchée par ses deux faces, Fo = D t/l² (Crank 1975) : part restante, milieu, vitesse du milieu, moyenne/milieu
inline double reste_plaque(double Fo) {
  if (Fo < 0.05) return 1.0 - 4.0 * std::sqrt(Fo / PI);
  double s = 0.0;
  for (int n = 0; n < 4; ++n) {
    const double k = (2 * n + 1) * (2 * n + 1);
    s += std::exp(-k * PI2 * Fo) / k;
  }
  return 8.0 / PI2 * s;
}
inline double coeur_plaque(double Fo) {
  if (Fo < 0.03) return 1.0;
  double s = 0.0;
  for (int n = 0; n < 6; ++n) {
    const double k = 2 * n + 1;
    s += (n % 2 == 0 ? 1.0 : -1.0) / k * std::exp(-k * k * PI2 * Fo);
  }
  const double c = 4.0 / PI * s;
  return c < 1.0 ? c : 1.0;
}
inline double taux_coeur(double Fo, double dFo) {
  if (Fo > 0.6 || dFo < 1e-14) return Fo > 0.6 ? PI2 : 0.0;
  return -std::log(coeur_plaque(Fo + dFo) / coeur_plaque(Fo)) / dFo;
}
inline double part_bord(double Fo) { return reste_plaque(Fo) / coeur_plaque(Fo); }

// --- thermique.py ------------------------------------------------------------------------------------------
inline double conductivite(double rho_sec_actuelle, double M, const double* p) {
  double Mp = 100.0 * M;
  if (Mp > 25.0) Mp = 25.0;
  return rho_sec_actuelle / 1000.0 * (p[P_kB] + p[P_kC] * Mp) + p[P_kA];
}
inline double chaleur_massique(double T_C, double M, const double* p) {
  const double TK = T_C + 273.15;
  double Mp = 100.0 * M;
  if (Mp > 30.0) Mp = 30.0;
  const double c0 = p[P_c0a] + p[P_c0b] * TK;
  const double Ac = Mp * (p[P_Ab1] + p[P_Ab2] * TK + p[P_Ab3] * Mp);
  return 1000.0 * ((c0 + 0.01 * Mp * p[P_c_eau]) / (1.0 + 0.01 * Mp) + Ac);
}
// Un pas implicite. type : 0 Dirichlet, 1 Robin (air), 2 adiabatique. Écrit le résultat dans T.
void conduction_implicite(std::vector<double>& T, const std::vector<double>& C, const std::vector<double>& h,
                          const std::vector<double>& k, double dt, int type_bas, double T_bas, double h_bas,
                          int type_haut, double T_haut, double h_haut);

// --- interpolation et grilles (mêmes règles que numpy) -------------------------------------------------------
double interp(double x, const double* xp, const double* fp, size_t n);  // np.interp (bornes : valeurs extrêmes)
double interp(double x, const double* xp, const double* fp, size_t n, double gauche, double droite);
std::vector<double> linspace(double a, double b, int n, bool endpoint = true);  // np.linspace
// np.sum / np.mean d'un tableau contigu : sommation par paires de numpy (blocs de 8, coupure à 128).
double somme_np(const double* a, size_t n);
inline double moyenne_np(const std::vector<double>& a) { return somme_np(a.data(), a.size()) / static_cast<double>(a.size()); }

}  // namespace densif6
