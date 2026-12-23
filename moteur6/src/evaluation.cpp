// Portage de analyse/evaluation.py, mesure/forme.py, mesure/indicateurs.py (courbes) et analyse/plancher.py.
#include "densif6/evaluation.hpp"

#include <algorithm>
#include <cmath>
#include <map>
#include <mutex>
#include <set>
#include <stdexcept>
#include <thread>
#include <tuple>

namespace densif6 {

namespace {
const double NaN = std::nan("");
const std::vector<double> T_GRILLE_SUIVI = {0.5, 1, 2, 3, 5, 7, 10, 15, 20, 30, 45, 59};
constexpr double EPS_FIN = 0.55;

double moyenne(const std::vector<double>& v) { return v.empty() ? NaN : somme_np(v.data(), v.size()) / v.size(); }
double rms_vec(const std::vector<double>& v) {
  if (v.empty()) return NaN;
  std::vector<double> c(v.size());
  for (size_t i = 0; i < v.size(); ++i) c[i] = v[i] * v[i];
  return std::sqrt(somme_np(c.data(), c.size()) / c.size());
}
double interp_v(double x, const std::vector<double>& xp, const std::vector<double>& fp) {
  return interp(x, xp.data(), fp.data(), xp.size());
}
// np.linalg.lstsq de [x, 1] (formule centrée)
std::pair<double, double> pente(const std::vector<double>& x, const std::vector<double>& y) {
  if (x.size() < 3) return {NaN, NaN};
  const double xm = moyenne(x), ym = moyenne(y);
  double sxy = 0, sxx = 0;
  for (size_t i = 0; i < x.size(); ++i) {
    sxy += (x[i] - xm) * (y[i] - ym);
    sxx += (x[i] - xm) * (x[i] - xm);
  }
  const double a = sxy / sxx;
  return {a, ym - a * xm};
}
// np.arange(debut, fin, pas)
std::vector<double> arange(double debut, double fin, double pas) {
  const double nn = std::ceil((fin - debut) / pas);
  const long n = nn > 0 ? static_cast<long>(nn) : 0;
  std::vector<double> v(static_cast<size_t>(n));
  if (n == 0) return v;
  v[0] = debut;
  const double delta = (debut + pas) - debut;
  for (long i = 1; i < n; ++i) v[i] = debut + i * delta;
  return v;
}
std::vector<double> interp_g(const std::vector<double>& g, const std::vector<double>& xp,
                             const std::vector<double>& fp) {
  std::vector<double> o(g.size());
  for (size_t i = 0; i < g.size(); ++i) o[i] = interp_v(g[i], xp, fp);
  return o;
}
double max_v(const std::vector<double>& v) { return *std::max_element(v.begin(), v.end()); }
}  // namespace

const std::array<const char*, N_CRITERES>& noms_criteres() {
  static const std::array<const char*, N_CRITERES> n = {"E_app",  "sigma_y", "sigma_pl",    "pente_rel", "eps_D",
                                                         "remontee", "E_el", "sigma_coude", "eps_coude", "larg_coude"};
  return n;
}
bool critere_log(int k) { return k == 0 || k == 1 || k == 2 || k == 6 || k == 7; }

IndicateursCharge indicateurs_charge(const std::vector<double>& eps, const std::vector<double>& sig, const Projet& pr) {
  IndicateursCharge o;
  const double dw = pr.ind_fenetre_module_eps, emax = pr.ind_eps_max_module;
  double best_a = -1.0, best_b = 0.0;
  for (double e_deb : arange(0.0, emax - dw, dw / 4)) {
    std::vector<double> xs, ys;
    for (size_t i = 0; i < eps.size(); ++i)
      if (eps[i] >= e_deb && eps[i] <= e_deb + dw) {
        xs.push_back(eps[i]);
        ys.push_back(sig[i]);
      }
    const auto ab = pente(xs, ys);
    if (ab.first == ab.first && ab.first > best_a) {
      best_a = ab.first;
      best_b = ab.second;
    }
  }
  o.E_app = best_a;
  std::vector<double> xs, ys;
  for (size_t i = 0; i < eps.size(); ++i)
    if (eps[i] >= pr.ind_plateau_lo && eps[i] <= pr.ind_plateau_hi) {
      xs.push_back(eps[i]);
      ys.push_back(sig[i]);
    }
  o.sigma_pl = ys.empty() ? NaN : moyenne(ys);
  const auto pl = pente(xs, ys);
  o.pente_pl = pl.first;
  if (o.E_app > pl.first) {
    o.eps_y = (pl.second - best_b) / (o.E_app - pl.first);
    o.sigma_y = pl.first * o.eps_y + pl.second;
  }
  o.eps_max = eps.back();
  o.sigma_max = sig.back();
  std::vector<double> W(eps.size(), 0.0);
  double c = 0.0;
  for (size_t i = 1; i < eps.size(); ++i) {
    c += 0.5 * (sig[i] + sig[i - 1]) * (eps[i] - eps[i - 1]);
    W[i] = c;
  }
  o.W_tot = W.back();
  size_t imax = 0;
  double emx = -HUGE_VAL;
  for (size_t i = 0; i < eps.size(); ++i) {
    const double eta = (eps[i] > 0.05 && sig[i] > 0) ? W[i] / sig[i] : 0.0;
    if (eta > emx) {
      emx = eta;
      imax = i;
    }
  }
  o.eps_D_atteint = eps[imax] < eps.back() - 0.01;
  o.eps_D = o.eps_D_atteint ? eps[imax] : NaN;
  return o;
}

Elastique elastique(const std::vector<double>& eps, const std::vector<double>& sig) {
  Elastique r;
  const double fin = std::min(0.15, eps.back());
  const std::vector<double> g = linspace(0.0, fin, 601);
  const std::vector<double> s = interp_g(g, eps, sig);
  const int k = std::max(3, static_cast<int>(std::nearbyint(0.005 / (g[1] - g[0]))));
  const size_t nw = g.size() - k + 1;
  std::vector<double> sl(nw), gc(nw), ym(nw);
  std::vector<double> a(k), b(k);
  for (size_t i = 0; i < nw; ++i) {
    const double xm = somme_np(&g[i], k) / k, yy = somme_np(&s[i], k) / k;
    for (int j = 0; j < k; ++j) {
      a[j] = (g[i + j] - xm) * (s[i + j] - yy);
      b[j] = (g[i + j] - xm) * (g[i + j] - xm);
    }
    sl[i] = somme_np(a.data(), k) / somme_np(b.data(), k);
    gc[i] = xm;
    ym[i] = yy;
  }
  long i0 = -1;
  double m = -HUGE_VAL;
  for (size_t i = 0; i < nw; ++i)
    if (gc[i] < 0.08 && (i0 < 0 || sl[i] > m)) {
      m = sl[i];
      i0 = static_cast<long>(i);
    }
  if (i0 < 0) return r;
  const double E = sl[i0];
  const double pied = gc[i0] - ym[i0] / E;
  auto premier = [&](double fr) {
    for (size_t j = static_cast<size_t>(i0); j < nw; ++j)
      if (sl[j] < fr * E) return gc[j];
    return NaN;
  };
  const double e80 = premier(0.8), e50 = premier(0.5), e20 = premier(0.2);
  r.E_el = E;
  r.sigma_coude = e50 == e50 ? interp_v(e50, g, s) : NaN;
  r.eps_coude = e50 - pied;
  r.larg_coude = e20 - e80;
  return r;
}

std::array<double, N_CRITERES> indicateurs_courbe(const std::vector<double>& eps, const std::vector<double>& sig,
                                                  const Projet& pr) {
  const IndicateursCharge c = indicateurs_charge(eps, sig, pr);
  const Elastique e = elastique(eps, sig);
  return {c.E_app, c.sigma_y, c.sigma_pl, c.pente_pl / c.sigma_pl, c.eps_D, NaN, e.E_el, e.sigma_coude, e.eps_coude,
          e.larg_coude};
}

std::array<double, N_CRITERES> ecarts_forme(const std::vector<double>& eps_p, const std::vector<double>& sig_p,
                                            const std::vector<double>& eps_m, const std::vector<double>& sig_m,
                                            const Projet& pr) {
  auto p = indicateurs_courbe(eps_p, sig_p, pr), m = indicateurs_courbe(eps_m, sig_m, pr);
  const double ef = std::min({EPS_FIN, max_v(eps_p) - 0.005, max_v(eps_m) - 0.005});
  p[5] = p[2] > 0 ? std::log10(interp_v(ef, eps_p, sig_p) / p[2]) : NaN;
  m[5] = m[2] > 0 ? std::log10(interp_v(ef, eps_m, sig_m) / m[2]) : NaN;
  std::array<double, N_CRITERES> o{};
  for (int k = 0; k < N_CRITERES; ++k)
    o[k] = critere_log(k) ? ((p[k] > 0 && m[k] > 0) ? std::log10(p[k] / m[k]) : NaN) : p[k] - m[k];
  return o;
}

std::vector<double> grille(double lo, double hi, int n) {
  const int k = n / 3;
  std::vector<double> a = linspace(lo, 0.05, k, false), b = linspace(0.05, hi, n - k);
  a.insert(a.end(), b.begin(), b.end());
  return a;
}

bool a_maintien(const Essai& e) {
  return e.t_maintien_min > 0 && e.courbe && e.courbe->duree_maintien_s() > 30.0;
}

std::vector<double> grille_maintien(const Essai& e, double t_max) {
  std::vector<double> y = linspace(0.0, std::log10(std::min(t_max, e.courbe->duree_maintien_s() - 1.0)), 15);
  for (double& v : y) v = std::pow(10.0, v);
  return y;
}

std::vector<double> relaxation_mesuree(const Essai& e, const std::vector<double>& g) {
  const Courbe& c = *e.courbe;
  const size_t i0 = c.i_fin_charge, i1 = c.i_ouverture;
  std::vector<double> t, r;
  for (size_t i = i0; i <= i1; ++i) {
    t.push_back(c.t[i] - c.t[i0]);
    r.push_back(c.F[i] / c.F[i0]);
  }
  return interp_g(g, t, r);
}

double eau_perdue_pts(const Resultat& r) {
  const size_t N = static_cast<size_t>(r.N), o = (r.segments.size() - 1) * N;
  std::vector<double> d(N);
  for (size_t i = 0; i < N; ++i) d[i] = (r.M_debut[i] - r.fin_M_moyenne[o + i]) * r.poids_couches[i];
  return 100.0 * somme_np(d.data(), N);
}

LigneEvaluation evaluer_piece(const Modele& m, const Essai& e, int parties, bool garder) {
  const Projet& pr = m.projet;
  std::vector<Segment> segs = protocole_standard(e, pr);
  if (!(parties & P_OUVERTURE)) segs.resize((parties & P_MAINTIEN) ? 3 : 2);
  Simulation s(m, e, segs);
  s.simuler();
  auto r = std::make_shared<Resultat>(s.resultat());
  return evaluer_resultat(m, e, r, parties, garder);
}

LigneEvaluation evaluer_resultat(const Modele& m, const Essai& e, std::shared_ptr<Resultat> r, int parties,
                                 bool garder) {
  const Projet& pr = m.projet;
  LigneEvaluation o;
  o.code = e.code;
  o.conditions = e.etiquette.empty() ? etiquette(e, false) : etiquette(e, false);
  o.H = e.H;
  o.T = e.T_plateaux_C;
  o.t_maintien_min = e.t_maintien_min;
  o.v_mm_min = e.v_mm_min;
  o.phase = e.phase;
  o.replicat = e.replicat;
  o.M0 = e.M0_pct ? *e.M0_pct : NaN;
  std::vector<double> eps_p, sig_p;
  r->charge(eps_p, sig_p);
  if ((parties & P_COURBE) && e.mesure && !e.mesure->charge_eps.empty()) {
    const auto& em = e.mesure->charge_eps;
    const auto& sm = e.mesure->charge_sigma;
    const std::vector<double> g =
        grille(pr.cal_eps_lo, std::min({pr.cal_eps_hi, eps_p.back() - 1e-3, em.back()}), pr.cal_n_points_courbe);
    std::vector<double> d(g.size());
    for (size_t i = 0; i < g.size(); ++i)
      d[i] = std::log10(std::max(interp_v(g[i], eps_p, sig_p), 1e-6) / interp_v(g[i], em, sm));
    o.a_courbe = true;
    o.grille_courbe = g;
    o.ecarts_courbe = d;
    o.rms_log = rms_vec(d);
    o.biais_log = moyenne(d);
    o.forme = ecarts_forme(eps_p, sig_p, em, sm, pr);
    o.eps = eps_p;
    o.sigma = sig_p;
  } else {
    o.eps = eps_p;
    o.sigma = sig_p;
  }
  if ((parties & P_MAINTIEN) && a_maintien(e)) {
    const std::vector<double> g = grille_maintien(e, pr.cal_t_max_maintien_s);
    std::vector<double> tm, sm;
    r->maintien(tm, sm);
    const double s0 = sm[0];
    for (double& v : sm) v = v / s0;
    o.a_maint = true;
    o.t_maintien = g;
    o.r_prevu = interp_g(g, tm, sm);
    o.r_mesure = relaxation_mesuree(e, g);
    std::vector<double> d(g.size());
    for (size_t i = 0; i < g.size(); ++i) d[i] = o.r_prevu[i] - o.r_mesure[i];
    o.maintien_rms = rms_vec(d);
    o.maintien_biais = moyenne(d);
  }
  if (parties & P_OUVERTURE) {
    const Resultat::Ouverture ov = r->ouverture(e.aire0_mm2());
    o.a_ouv = true;
    o.e_apres_prevu_mm = ov.e_apres_mm;
    o.e_apres_mesure_mm = e.e_apres_mm;
    if (e.e_apres_mm && *e.e_apres_mm != 0.0) o.ecart_mm = ov.e_apres_mm - *e.e_apres_mm;
    o.instantane_prevu_mm = ov.instantane_mm;
    o.differe_prevu_mm = ov.differe_mm;
    o.r_ouv = ov.r_ouv;
    o.suivi_t = ov.suivi_t;
    o.suivi_delta = ov.suivi_delta;
    o.rem_d = ov.rem_d;
    o.rem_F = ov.rem_F;
    if (e.mesure && e.mesure->ouverture) {
      const MesureOuverture& mo = *e.mesure->ouverture;
      o.instantane_mesure_mm = mo.instantane_mm;
      o.differe_mesure_mm = mo.differe_mm;
      std::vector<double> d(T_GRILLE_SUIVI.size());
      for (size_t i = 0; i < d.size(); ++i)
        d[i] = interp_v(T_GRILLE_SUIVI[i], ov.suivi_t, ov.suivi_delta) - interp_v(T_GRILLE_SUIVI[i], mo.t, mo.delta);
      o.suivi_rms_mm = rms_vec(d);
      const double dmax = std::min(mo.rem_d.back(), ov.rem_d.back());
      if (dmax > 0.05 && ov.rem_d.size() > 1) {
        const std::vector<double> gg = linspace(0, dmax, 15);
        std::vector<double> q;
        for (double x : gg) {
          const double Fm = interp_v(x, mo.rem_d, mo.rem_F), Fp = interp_v(x, ov.rem_d, ov.rem_F);
          if (Fm > 50 && Fp > 50) q.push_back(std::log10(Fp / Fm));
        }
        if (q.size() > 3) o.remontee_rms_log = rms_vec(q);
      }
    }
  }
  if ((parties & P_OUVERTURE) && e.m_avant_g && *e.m_avant_g != 0.0 && e.m_apres_g && *e.m_apres_g != 0.0 && e.m0_g &&
      *e.m0_g != 0.0) {
    // bilan d'eau : perte pendant l'essai (points d'humidité), pesées « avant » et « après »
    o.eau_prevue_pts = eau_perdue_pts(*r);
    o.eau_mesuree_pts = 100.0 * (*e.m_avant_g - *e.m_apres_g) / *e.m0_g;
  }
  if (garder) o.resultat = r;
  return o;
}

int n_coeurs() {
  const unsigned n = std::thread::hardware_concurrency();
  return n == 0 ? 1 : static_cast<int>(n);
}

std::vector<LigneEvaluation> evaluer(const Modele& m, const std::vector<const Essai*>& essais, int parties,
                                     bool garder, const Avancement& av, const std::atomic<bool>* annuler) {
  const int n = static_cast<int>(essais.size());
  std::vector<LigneEvaluation> out(static_cast<size_t>(n));
  std::atomic<int> suivant{0}, faits{0};
  std::mutex mx;
  std::string erreur;
  auto travail = [&] {
    while (true) {
      const int i = suivant.fetch_add(1);
      if (i >= n) return;
      if (annuler && annuler->load()) return;
      try {
        out[i] = evaluer_piece(m, *essais[i], parties, garder);
      } catch (const std::exception& ex) {
        std::lock_guard<std::mutex> l(mx);
        if (erreur.empty()) erreur = essais[i]->code + " : " + ex.what();
        return;
      }
      const int f = faits.fetch_add(1) + 1;
      if (av) {
        std::lock_guard<std::mutex> l(mx);
        av(f, n, essais[i]->code);
      }
    }
  };
  const int nf = std::max(1, std::min(n_coeurs(), n));
  std::vector<std::thread> fils;
  for (int k = 1; k < nf; ++k) fils.emplace_back(travail);
  travail();
  for (auto& f : fils) f.join();
  if (!erreur.empty()) throw std::runtime_error(erreur);
  if (annuler && annuler->load()) throw std::runtime_error("calcul annulé");
  return out;
}

namespace {
double rms_opt(const std::vector<double>& v) {
  std::vector<double> f;
  for (double x : v)
    if (std::isfinite(x)) f.push_back(x);
  return f.empty() ? NaN : rms_vec(f);
}
}  // namespace

Synthese synthese(const std::vector<LigneEvaluation>& L) {
  Synthese s;
  s.n = static_cast<int>(L.size());
  std::vector<double> a, b, c, d, e2, f, g, h, k;
  std::vector<double> eau;
  for (const auto& o : L) {
    if (o.a_courbe) {
      a.push_back(o.rms_log);
      b.push_back(o.biais_log);
    }
    if (o.a_maint) c.push_back(o.maintien_rms);
    if (o.ecart_mm) d.push_back(*o.ecart_mm);
    if (o.instantane_mesure_mm) e2.push_back(o.instantane_prevu_mm - *o.instantane_mesure_mm);
    if (o.differe_mesure_mm) f.push_back(o.differe_prevu_mm - *o.differe_mesure_mm);
    if (o.suivi_rms_mm) g.push_back(*o.suivi_rms_mm);
    if (o.remontee_rms_log) h.push_back(*o.remontee_rms_log);
    if (o.eau_mesuree_pts) eau.push_back(*o.eau_prevue_pts - *o.eau_mesuree_pts);
  }
  s.courbe_rms_log = rms_opt(a);
  s.courbe_biais_log = moyenne(b);
  s.maintien_rms = moyenne(c);
  s.e_apres_rms_mm = rms_opt(d);
  s.e_apres_biais_mm = moyenne(d);
  s.instantane_rms_mm = rms_opt(e2);
  s.differe_rms_mm = rms_opt(f);
  s.suivi_rms_mm = rms_opt(g);
  s.remontee_rms_log = rms_opt(h);
  s.eau_biais_pts = moyenne(eau);
  s.eau_rms_pts = rms_opt(eau);
  for (int q = 0; q < N_CRITERES; ++q) {
    std::vector<double> v;
    for (const auto& o : L)
      if (o.a_courbe) {
        s.a_forme = true;
        if (std::isfinite(o.forme[q])) v.push_back(o.forme[q]);
      }
    s.forme[q].n = static_cast<int>(v.size());
    s.forme[q].rms = v.empty() ? NaN : rms_vec(v);
    s.forme[q].biais = moyenne(v);
  }
  return s;
}

Planchers planchers(const std::vector<Essai>& essais, const Projet& pr) {
  using Cle = std::tuple<std::string, double, double>;
  std::vector<const Essai*> A;
  for (const auto& e : essais)
    if (e.utilisable && e.phase == "A" && e.v_mm_min == pr.cal_vitesse_mm_min && e.mesure) A.push_back(&e);
  std::map<Cle, std::vector<const Essai*>> G;
  std::vector<Cle> ordre;
  for (const Essai* e : A) {
    Cle c{e->H, e->T_plateaux_C, e->t_maintien_min};
    if (!G.count(c)) ordre.push_back(c);
    G[c].push_back(e);
  }
  std::vector<double> courbe, maint, ins, dif, eap;
  for (const Essai* e : A) {
    std::vector<const Essai*> autres;
    for (const Essai* o : G[Cle{e->H, e->T_plateaux_C, e->t_maintien_min}])
      if (o->replicat != e->replicat) autres.push_back(o);
    if (autres.empty()) continue;
    const auto& em = e->mesure->charge_eps;
    const auto& sm = e->mesure->charge_sigma;
    double fmin = HUGE_VAL;
    for (const Essai* o : autres) fmin = std::min(fmin, o->mesure->charge_eps.back());
    const std::vector<double> g = grille(pr.cal_eps_lo, std::min({pr.cal_eps_hi, em.back(), fmin}), pr.cal_n_points_courbe);
    std::vector<double> d(g.size(), 0.0);
    for (size_t i = 0; i < g.size(); ++i) {
      double acc = 0.0;
      for (const Essai* o : autres) acc += std::log10(interp_v(g[i], o->mesure->charge_eps, o->mesure->charge_sigma));
      d[i] = acc / autres.size() - std::log10(interp_v(g[i], em, sm));
    }
    courbe.push_back(rms_vec(d));
    bool tous = a_maintien(*e);
    for (const Essai* o : autres) tous = tous && a_maintien(*o);
    if (tous) {
      std::vector<double> gt0 = grille_maintien(*e, pr.cal_t_max_maintien_s), gt;
      double lim = HUGE_VAL;
      for (const Essai* o : autres) lim = std::min(lim, o->courbe->duree_maintien_s() - 1);
      for (double x : gt0)
        if (x <= lim) gt.push_back(x);
      std::vector<double> p(gt.size(), 0.0);
      for (const Essai* o : autres) {
        const auto r = relaxation_mesuree(*o, gt);
        for (size_t i = 0; i < gt.size(); ++i) p[i] += r[i];
      }
      const auto rm = relaxation_mesuree(*e, gt);
      std::vector<double> q(gt.size());
      for (size_t i = 0; i < gt.size(); ++i) q[i] = p[i] / autres.size() - rm[i];
      maint.push_back(rms_vec(q));
    }
    std::vector<const MesureOuverture*> mo;
    for (const Essai* o : autres)
      if (o->mesure && o->mesure->ouverture) mo.push_back(&*o->mesure->ouverture);
    if (e->mesure->ouverture && !mo.empty()) {
      std::vector<double> a, b;
      for (auto* x : mo) {
        a.push_back(x->instantane_mm);
        b.push_back(x->differe_mm);
      }
      ins.push_back(moyenne(a) - e->mesure->ouverture->instantane_mm);
      dif.push_back(moyenne(b) - e->mesure->ouverture->differe_mm);
    }
    std::vector<double> ea;
    for (const Essai* o : autres)
      if (o->e_apres_mm && *o->e_apres_mm != 0.0) ea.push_back(*o->e_apres_mm);
    if (e->e_apres_mm && *e->e_apres_mm != 0.0 && !ea.empty()) eap.push_back(moyenne(ea) - *e->e_apres_mm);
  }
  Planchers P;
  P.courbe_rms_log = courbe.empty() ? NaN : rms_vec(courbe);
  P.maintien_rms = moyenne(maint);
  P.e_apres_rms_mm = eap.empty() ? NaN : rms_vec(eap);
  P.instantane_rms_mm = ins.empty() ? NaN : rms_vec(ins);
  P.differe_rms_mm = dif.empty() ? NaN : rms_vec(dif);
  std::vector<double> v;
  for (const Cle& c : ordre) {
    std::vector<double> x;
    for (const Essai* o : G[c])
      if (o->e_apres_mm && *o->e_apres_mm != 0.0) x.push_back(*o->e_apres_mm);
    if (x.size() > 1) {
      const double m = moyenne(x);
      double s = 0;
      for (double y : x) s += (y - m) * (y - m);
      v.push_back(s / (x.size() - 1));
    }
  }
  P.e_apres_dispersion_mm = v.empty() ? NaN : std::sqrt(moyenne(v));
  return P;
}

std::vector<BilanEau> bilan_eau(const Modele& m, const std::vector<const Essai*>& essais, const Avancement& av,
                                const std::atomic<bool>* annuler) {
  std::vector<BilanEau> out(essais.size());
  std::atomic<size_t> suivant{0};
  std::atomic<int> faits{0};
  std::mutex mx;
  auto travail = [&]() {
    for (;;) {
      const size_t i = suivant++;
      if (i >= essais.size() || (annuler && *annuler)) return;
      const Essai& e = *essais[i];
      BilanEau b;
      b.code = e.code;
      b.conditions = etiquette(e, false);
      b.H = e.H;
      b.M0 = e.M0_pct ? *e.M0_pct : NaN;
      Simulation s(m, e, protocole_standard(e, m.projet));
      auto moyenne_M = [](const Etat& x) {
        double a = 0, w = 0;
        for (size_t k = 0; k < x.M.size(); ++k) {
          a += x.M[k] * x.h0_mm[k];
          w += x.h0_mm[k];
        }
        return 100.0 * a / w;
      };
      const double M_debut = moyenne_M(s.etat());
      s.simuler(annuler);
      // bords secs compris (v6.6) : même définition que analyse/evaluation.py
      b.perte_prevue_pts = eau_perdue_pts(s.resultat());
      b.M_fin_prevue = M_debut - b.perte_prevue_pts;
      if (e.m_avant_g && e.m_apres_g) {
        double m0 = NaN;
        if (e.m0_g && *e.m0_g > 0)
          m0 = *e.m0_g;
        else if (e.M0_pct)
          m0 = *e.m_avant_g / (1.0 + *e.M0_pct / 100.0);
        if (std::isfinite(m0)) b.perte_mesuree_pts = 100.0 * (*e.m_avant_g - *e.m_apres_g) / m0;
      }
      out[i] = b;
      const int f = ++faits;
      if (av) {
        std::lock_guard<std::mutex> l(mx);
        av(f, static_cast<int>(essais.size()), e.code);
      }
    }
  };
  std::vector<std::thread> fils;
  const int n = std::min<int>(n_coeurs(), static_cast<int>(essais.size()));
  for (int k = 0; k < n; ++k) fils.emplace_back(travail);
  for (auto& f : fils) f.join();
  if (annuler && *annuler) throw std::runtime_error("calcul annulé");
  return out;
}

}  // namespace densif6
