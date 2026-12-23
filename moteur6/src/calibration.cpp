#include "densif6/calibration.hpp"

#include <algorithm>
#include <cmath>
#include <set>
#include <stdexcept>

#include "densif6/json.hpp"
#include "densif6/levenberg_marquardt.hpp"

namespace densif6 {

namespace {
const double NaN = std::nan("");
std::string court(const std::string& chemin) {
  const auto p = chemin.rfind('.');
  return p == std::string::npos ? chemin : chemin.substr(p + 1);
}
void dire(const Journal& j, const std::string& s) {
  if (j) j(s);
}
void verifier(const std::atomic<bool>* a) {
  if (a && a->load()) throw std::runtime_error("calcul annulé");
}
double rms(const std::vector<double>& r) {
  if (r.empty()) return NaN;
  double s = 0;
  for (double x : r) s += x * x;
  return std::sqrt(s / r.size());
}
double norme(const std::vector<double>& r) {
  double s = 0;
  for (double x : r) s += x * x;
  return std::sqrt(s);
}
// valeurs propres d'une matrice symétrique (Jacobi)
std::vector<double> valeurs_propres(std::vector<std::vector<double>> A) {
  const size_t n = A.size();
  for (int balayage = 0; balayage < 100; ++balayage) {
    double off = 0;
    for (size_t i = 0; i < n; ++i)
      for (size_t j = i + 1; j < n; ++j) off += A[i][j] * A[i][j];
    if (off < 1e-30) break;
    for (size_t p = 0; p < n; ++p)
      for (size_t q = p + 1; q < n; ++q) {
        if (std::fabs(A[p][q]) < 1e-300) continue;
        const double th = 0.5 * (A[q][q] - A[p][p]) / A[p][q];
        const double t = (th >= 0 ? 1.0 : -1.0) / (std::fabs(th) + std::sqrt(th * th + 1));
        const double c = 1 / std::sqrt(t * t + 1), s = t * c;
        for (size_t k = 0; k < n; ++k) {
          const double akp = A[k][p], akq = A[k][q];
          A[k][p] = c * akp - s * akq;
          A[k][q] = s * akp + c * akq;
        }
        for (size_t k = 0; k < n; ++k) {
          const double apk = A[p][k], aqk = A[q][k];
          A[p][k] = c * apk - s * aqk;
          A[q][k] = s * apk + c * aqk;
        }
      }
  }
  std::vector<double> w(n);
  for (size_t i = 0; i < n; ++i) w[i] = A[i][i];
  return w;
}
}  // namespace

std::vector<double> residus(const std::vector<LigneEvaluation>& L, const std::string& partie, const Projet& pr) {
  std::vector<double> r;
  if (partie == "ensemble") {
    // essai entier : chaque bloc divisé par son échelle et par √n (les trois blocs pèsent selon leur échelle seule)
    const std::pair<const char*, double> blocs[] = {{"charge", pr.cal_echelle_charge},
                                                    {"maintien", pr.cal_echelle_maintien},
                                                    {"ouverture", pr.cal_echelle_ouverture}};
    for (const auto& bl : blocs) {
      const std::vector<double> b = residus(L, bl.first, pr);
      const double rn = std::sqrt(static_cast<double>(b.size()));
      for (double v : b) r.push_back(v / bl.second / rn);
    }
    return r;
  }
  if (partie == "charge") {
    for (const auto& o : L) r.insert(r.end(), o.ecarts_courbe.begin(), o.ecarts_courbe.end());
  } else if (partie == "maintien") {
    for (const auto& o : L)
      if (o.a_maint)
        for (size_t i = 0; i < o.r_prevu.size(); ++i) r.push_back(o.r_prevu[i] - o.r_mesure[i]);
  } else if (partie == "ouverture") {
    for (const auto& o : L)
      if (o.ecart_mm) r.push_back(*o.ecart_mm);
  } else {
    throw std::invalid_argument("partie inconnue : " + partie);
  }
  return r;
}

int parties_etape(const std::string& partie) {
  if (partie == "charge") return P_COURBE;
  if (partie == "maintien") return P_COURBE | P_MAINTIEN;
  return P_TOUT;
}

ResultatEtape calibrer_etape(const std::vector<const Essai*>& essais, const Modele& m, const Projet::Etape& etape,
                             const Journal& jr, const std::atomic<bool>* annuler) {
  ResultatEtape R;
  R.etape = etape.nom;
  for (const auto& n : etape.parametres) {
    auto f = m.figees.find(n);
    if (f == m.figees.end() || !f->second) R.noms.push_back(n);
  }
  if (R.noms.empty()) return R;
  const std::string partie = etape.nom;
  std::vector<const Essai*> E;
  for (const Essai* e : essais)
    if (partie != "maintien" || a_maintien(*e)) E.push_back(e);
  R.n_pieces = static_cast<int>(E.size());
  const size_t n = R.noms.size();
  std::vector<double> lo(n), hi(n), x0(n);
  for (size_t k = 0; k < n; ++k) {
    auto pl = m.plages.find(R.noms[k]);
    if (pl == m.plages.end()) throw std::runtime_error("constante sans plage : " + R.noms[k]);
    lo[k] = std::log(pl->second.first);
    hi[k] = std::log(pl->second.second);
    x0[k] = std::min(std::max(std::log(valeur(m.materiau, R.noms[k])), lo[k] + 1e-6), hi[k] - 1e-6);
  }
  std::string noms_c;
  for (const auto& q : R.noms) noms_c += (noms_c.empty() ? "" : ", ") + court(q);
  dire(jr, "  calibration « " + partie + " » (" + noms_c + ", " + std::to_string(E.size()) + " pièces)");
  double meilleur = HUGE_VAL;
  std::vector<double> xb = x0;
  const int parties = parties_etape(partie);
  int k_eval = 0;
  auto f1 = [&](const std::vector<double>& x) {
    verifier(annuler);
    std::map<std::string, double> v;
    for (size_t k = 0; k < n; ++k) v[R.noms[k]] = std::exp(x[k]);
    const auto L = evaluer(m.avec(v), E, parties, false, nullptr, annuler);
    std::vector<double> r = residus(L, partie, m.projet);
    const double q = partie == "ensemble" ? norme(r) / std::sqrt(3.0) : rms(r);
    if (q < meilleur) {
      meilleur = q;
      xb = x;
    }
    ++k_eval;
    std::string t = "    [" + std::to_string(k_eval) + "] ";
    for (size_t k = 0; k < n; ++k) t += court(R.noms[k]) + " = " + format_nombre("%.4g", std::exp(x[k])) + ", ";
    dire(jr, t + "RMS " + format_nombre("%.4f", q));
    return r;
  };
  lm::EvaluateurLot lot = [&](const std::vector<lm::Point>& pts) {
    std::vector<std::vector<double>> out;
    for (const auto& p : pts) out.push_back(f1(p));
    return out;
  };
  lm::OptionsLM opt;
  opt.max_evaluations = 40;
  opt.jacobien_hors_compte = true;
  opt.pas_relatif = 2e-3;
  opt.xtol = 1e-4;
  opt.ftol = 1e-5;
  const lm::ResultatLM o = lm::levenberg_marquardt(lot, x0, lo, hi, opt);
  R.evaluations = o.evaluations + o.evaluations_jacobien;
  const std::vector<double>& x = xb;
  R.rms = meilleur;
  for (size_t k = 0; k < n; ++k) R.params[R.noms[k]] = std::exp(x[k]);
  std::vector<std::vector<double>> inv;
  if (lm::inverse_JtJ(o.jacobien, inv)) {
    const double s2 = norme(o.residus) * norme(o.residus) / std::max<double>(o.residus.size() - n, 1);
    std::vector<double> u(n);
    for (size_t k = 0; k < n; ++k) u[k] = std::sqrt(inv[k][k] * s2);
    R.correlation.assign(n, std::vector<double>(n));
    for (size_t a = 0; a < n; ++a)
      for (size_t b = 0; b < n; ++b) R.correlation[a][b] = inv[a][b] * s2 / (u[a] * u[b]);
    for (size_t k = 0; k < n; ++k) R.incertitude_rel[R.noms[k]] = u[k];
  } else {
    for (size_t k = 0; k < n; ++k) R.incertitude_rel[R.noms[k]] = NaN;
  }
  for (size_t k = 0; k < n; ++k)
    if (std::min(x[k] - lo[k], hi[k] - x[k]) < 1e-3) R.en_butee.push_back(R.noms[k]);
  return R;
}

ResultatCalibration calibrer(const std::vector<const Essai*>& essais, const Modele& m, const Journal& jr,
                             const std::atomic<bool>* annuler) {
  ResultatCalibration out;
  Modele cfg = m;
  for (int tour = 0; tour < m.projet.cal_tours; ++tour) {
    for (const auto& et : m.projet.cal_etapes) {
      dire(jr, "  tour " + std::to_string(tour + 1) + ", étape « " + et.nom + " »");
      ResultatEtape r = calibrer_etape(essais, cfg, et, jr, annuler);
      r.tour = tour + 1;
      cfg = cfg.avec(r.params);
      std::string t = "    ";
      for (const auto& kv : r.params) t += court(kv.first) + " = " + format_nombre("%.4g", kv.second) + ", ";
      t += "RMS " + format_nombre("%.4f", r.rms);
      if (!r.en_butee.empty()) {
        t += " ; EN BUTÉE :";
        for (const auto& b : r.en_butee) t += " " + court(b);
      }
      dire(jr, t);
      out.etapes.push_back(r);
    }
  }
  for (const auto& h : out.etapes)
    for (const auto& kv : h.params) out.params[kv.first] = kv.second;
  return out;
}

std::vector<Pli> plis_replicats(const std::vector<Essai>& essais, double vitesse) {
  std::vector<const Essai*> L, A, autres;
  for (const auto& e : essais)
    if (e.utilisable && e.v_mm_min == vitesse) L.push_back(&e);
  for (const Essai* e : L) (e->phase == "A" ? A : autres).push_back(e);
  std::set<double> reps;
  for (const Essai* e : A)
    if (e->replicat) reps.insert(*e->replicat);
  std::vector<Pli> plis;
  for (double r : reps) {
    Pli p;
    p.nom = "réplicat " + format_nombre("%g", r);
    for (const Essai* e : A) (e->replicat && *e->replicat == r ? p.test : p.calibration).push_back(e);
    plis.push_back(p);
  }
  if (!autres.empty()) plis.push_back({"autres phases", A, autres});
  return plis;
}

std::vector<const Essai*> autres_vitesses(const std::vector<Essai>& essais, double vitesse) {
  std::vector<const Essai*> v;
  for (const auto& e : essais)
    if (e.utilisable && e.v_mm_min != vitesse) v.push_back(&e);
  return v;
}

Validation validation_croisee(const std::vector<Essai>& essais, const Modele& m, const Journal& jr,
                              const std::atomic<bool>* annuler) {
  Validation V;
  const auto plis = plis_replicats(essais, m.projet.cal_vitesse_mm_min);
  int k = 0;
  for (const auto& p : plis) {
    dire(jr, "pli « " + p.nom + " » (" + std::to_string(++k) + "/" + std::to_string(plis.size()) +
                 ") : calibration sur " + std::to_string(p.calibration.size()) + " pièces, test sur " +
                 std::to_string(p.test.size()));
    ResultatPli r;
    r.nom = p.nom;
    r.calibration = calibrer(p.calibration, m, jr, annuler);
    r.lignes = evaluer(m.avec(r.calibration.params), p.test, P_TOUT, false, nullptr, annuler);
    for (auto& o : r.lignes) o.pli = p.nom;
    r.synthese = synthese(r.lignes);
    dire(jr, "  test : courbe " + format_nombre("%.4f", r.synthese.courbe_rms_log) + ", maintiens " +
                 format_nombre("%.4f", r.synthese.maintien_rms) + ", e_après " +
                 format_nombre("%.2f", r.synthese.e_apres_rms_mm) + " mm");
    V.plis.push_back(std::move(r));
  }
  const Modele mA = (!V.plis.empty() && V.plis.back().nom == "autres phases") ? m.avec(V.plis.back().calibration.params) : m;
  const auto av = autres_vitesses(essais, m.projet.cal_vitesse_mm_min);
  if (!av.empty()) {
    dire(jr, "autres vitesses : " + std::to_string(av.size()) + " pièces");
    V.autres_vitesses = evaluer(mA, av, P_TOUT, false, nullptr, annuler);
  }
  std::vector<LigneEvaluation> LA, LO;
  for (const auto& r : V.plis)
    for (const auto& o : r.lignes) (r.nom.rfind("réplicat", 0) == 0 ? LA : LO).push_back(o);
  V.synthese_A = synthese(LA);
  V.synthese_autres_phases = synthese(LO);
  V.synthese_autres_vitesses = synthese(V.autres_vitesses);
  V.plancher = planchers(essais, m.projet);
  return V;
}

std::vector<std::string> noms_extrapolation() {
  return {"densités hautes (calibré sur ρ0 < médiane)", "densités basses (calibré sur ρ0 ≥ médiane)",
          "plateaux 170 °C (calibré à 130 °C)", "plateaux 130 °C (calibré à 170 °C)", "humide H2 (calibré sur H0 + H1)",
          "secs H0 + H1 (calibré sur H2)", "froides H0 (calibré sur H1 + H2, pièces à 95 °C)"};
}

std::vector<TestExtrapolation> extrapoler(const std::vector<Essai>& essais, const Modele& m, const std::string& filtre,
                                          const Journal& jr, const std::atomic<bool>* annuler) {
  std::vector<const Essai*> A;
  for (const auto& e : essais)
    if (e.utilisable && e.phase == "A" && e.v_mm_min == 20.0 && e.rho0) A.push_back(&e);
  std::vector<double> r;
  for (const Essai* e : A) r.push_back(*e->rho0);
  std::sort(r.begin(), r.end());
  const double med = r.empty() ? 0 : (r.size() % 2 ? r[r.size() / 2] : 0.5 * (r[r.size() / 2 - 1] + r[r.size() / 2]));
  const std::vector<std::function<bool(const Essai&)>> f = {
      [&](const Essai& e) { return *e.rho0 < med; },
      [&](const Essai& e) { return *e.rho0 >= med; },
      [](const Essai& e) { return e.T_plateaux_C == 130.0; },
      [](const Essai& e) { return e.T_plateaux_C == 170.0; },
      [](const Essai& e) { return e.H == "H0" || e.H == "H1"; },
      [](const Essai& e) { return e.H == "H2"; },
      [](const Essai& e) { return e.H == "H1" || e.H == "H2"; }};
  const auto noms = noms_extrapolation();
  std::vector<TestExtrapolation> out;
  for (size_t k = 0; k < noms.size(); ++k) {
    if (!filtre.empty() && noms[k].find(filtre) == std::string::npos) continue;
    std::vector<const Essai*> cal, test;
    for (const Essai* e : A) (f[k](*e) ? cal : test).push_back(e);
    dire(jr, noms[k] + " : calibration sur " + std::to_string(cal.size()) + " pièces, test sur " +
                 std::to_string(test.size()));
    const ResultatCalibration R = calibrer(cal, m, jr, annuler);
    TestExtrapolation t;
    t.nom = noms[k];
    t.n_test = static_cast<int>(test.size());
    t.synthese = synthese(evaluer(m.avec(R.params), test, P_TOUT, false, nullptr, annuler));
    std::set<std::string> b;
    for (const auto& h : R.etapes)
      for (const auto& x : h.en_butee) b.insert(court(x));
    t.en_butee.assign(b.begin(), b.end());
    out.push_back(t);
  }
  return out;
}

Identifiabilite identifiabilite(const std::vector<const Essai*>& essais, const Modele& m,
                                const std::vector<std::string>& noms, double pas, const Journal& jr,
                                const std::atomic<bool>* annuler) {
  const std::vector<std::string> BLOCS = {"charge", "maintien", "ouverture"};
  Identifiabilite I;
  I.noms = noms;
  auto blocs = [&](const Modele& md) {
    const auto L = evaluer(md, essais, P_TOUT, false, nullptr, annuler);
    std::map<std::string, std::vector<double>> r;
    for (const auto& b : BLOCS) r[b] = residus(L, b, md.projet);
    return r;
  };
  dire(jr, "  identifiabilité : " + std::to_string(noms.size() + 1) + " évaluations de " +
               std::to_string(essais.size()) + " pièces");
  const auto r0 = blocs(m);
  std::map<std::string, std::vector<std::vector<double>>> J;
  for (const auto& n : noms) {
    const auto rp = blocs(m.avec({{n, valeur(m.materiau, n) * std::exp(pas)}}));
    for (const auto& b : BLOCS) {
      std::vector<double> c(r0.at(b).size());
      for (size_t i = 0; i < c.size(); ++i) c[i] = (rp.at(b)[i] - r0.at(b)[i]) / pas;
      J[b].push_back(c);
    }
    dire(jr, "    " + n + " fait");
  }
  for (const auto& b : BLOCS)
    for (size_t k = 0; k < noms.size(); ++k)
      I.sensibilite[b][noms[k]] = norme(J[b][k]) / std::max(norme(r0.at(b)), 1e-12) * 0.01;
  // tous les blocs ensemble, chacun normalisé par son erreur
  std::vector<std::vector<double>> Jt;
  std::vector<double> rt;
  for (const auto& b : BLOCS) {
    const auto& r = r0.at(b);
    if (r.empty()) continue;
    const double s = std::max(rms(r), 1e-12) * std::sqrt(static_cast<double>(r.size()));
    for (size_t i = 0; i < r.size(); ++i) {
      std::vector<double> l(noms.size());
      for (size_t k = 0; k < noms.size(); ++k) l[k] = J[b][k][i] / s;
      Jt.push_back(l);
      rt.push_back(r[i] / s);
    }
  }
  const size_t n = noms.size();
  std::vector<std::vector<double>> A(n, std::vector<double>(n, 0.0));
  for (const auto& l : Jt)
    for (size_t a = 0; a < n; ++a)
      for (size_t b = 0; b < n; ++b) A[a][b] += l[a] * l[b];
  std::vector<std::vector<double>> inv;
  I.incertitude_rel.assign(n, NaN);
  I.correlation.assign(n, std::vector<double>(n, NaN));
  if (lm::inverse_JtJ(Jt, inv)) {
    double rr = 0;
    for (double x : rt) rr += x * x;
    const double f = rr / std::max<double>(static_cast<double>(rt.size()) - n, 1);
    for (size_t k = 0; k < n; ++k) I.incertitude_rel[k] = std::sqrt(inv[k][k] * f);
    for (size_t a = 0; a < n; ++a)
      for (size_t b = 0; b < n; ++b) I.correlation[a][b] = inv[a][b] * f / (I.incertitude_rel[a] * I.incertitude_rel[b]);
  }
  const auto w = valeurs_propres(A);
  if (!w.empty()) {
    const double wmax = *std::max_element(w.begin(), w.end()), wmin = *std::min_element(w.begin(), w.end());
    I.conditionnement = wmax / std::max(wmin, 1e-300);
  }
  return I;
}

std::vector<Sensibilite> sensibilite(const std::vector<const Essai*>& essais, const Modele& m,
                                     const std::vector<std::string>& noms, double pas, const Journal& jr,
                                     const std::atomic<bool>* annuler) {
  std::vector<Sensibilite> out;
  for (const auto& n : noms) {
    Sensibilite s;
    s.nom = n;
    s.valeur = valeur(m.materiau, n);
    s.moins = synthese(evaluer(m.avec({{n, s.valeur * (1 - pas)}}), essais, P_TOUT, false, nullptr, annuler));
    s.plus = synthese(evaluer(m.avec({{n, s.valeur * (1 + pas)}}), essais, P_TOUT, false, nullptr, annuler));
    dire(jr, "  " + n + " fait");
    out.push_back(s);
  }
  return out;
}

namespace {
Couverture couv(double d, const std::vector<const LigneEvaluation*>& L) {
  Couverture c;
  std::vector<double> r;
  for (const auto* o : L)
    if (o->ecart_mm) r.push_back(std::fabs(*o->e_apres_mesure_mm - o->e_apres_prevu_mm));
  c.n = static_cast<int>(r.size());
  if (!r.empty()) {
    double a = 0, b = 0;
    for (double x : r) {
      a += x <= d;
      b += x <= 2 * d;
    }
    c.dans_plage = a / r.size();
    c.dans_2_plages = b / r.size();
  }
  return c;
}
}  // namespace

Intervalles intervalles(const Validation& v, const Projet& pr) {
  Intervalles I;
  I.demi_largeur = pr.demi_largeur_epaisseur_mm;
  std::vector<const LigneEvaluation*> LA;
  for (size_t k = 0; k < v.plis.size() && k < 3; ++k)
    for (const auto& o : v.plis[k].lignes) LA.push_back(&o);
  I.n_pieces = static_cast<int>(LA.size());
  std::vector<double> r;
  for (const auto* o : LA)
    if (o->ecart_mm) r.push_back(-*o->ecart_mm);
  I.n = static_cast<int>(r.size());
  if (!r.empty()) {
    std::vector<double> s = r;
    std::sort(s.begin(), s.end());
    I.ecart_median = s.size() % 2 ? s[s.size() / 2] : 0.5 * (s[s.size() / 2 - 1] + s[s.size() / 2]);
    I.ecart_rms = rms(r);
  }
  I.couverture["phase_A"] = couv(I.demi_largeur, LA);
  if (v.plis.size() > 3) {
    std::vector<const LigneEvaluation*> L;
    for (const auto& o : v.plis[3].lignes) L.push_back(&o);
    I.couverture["autres_planches"] = couv(I.demi_largeur, L);
  }
  if (!v.autres_vitesses.empty()) {
    std::vector<const LigneEvaluation*> L;
    for (const auto& o : v.autres_vitesses) L.push_back(&o);
    I.couverture["autres_vitesses"] = couv(I.demi_largeur, L);
  }
  return I;
}

}  // namespace densif6
