#include "densif/calibration/residus.hpp"

#include "densif/numerique/levenberg_marquardt.hpp"

#include <algorithm>
#include <atomic>
#include <cmath>
#include <exception>
#include <functional>
#include <limits>
#include <map>
#include <mutex>
#include <stdexcept>
#include <thread>

namespace densif::calibration {
namespace {

using Fixer = std::function<void(Modele&, double)>;

const std::map<std::string, Fixer>& table() {
  static const std::map<std::string, Fixer> t = {
      {"Es_v_MPa", [](Modele& m, double v) { m.p.en_place.Es_v_MPa = v; }},
      {"kappa", [](Modele& m, double v) { m.p.kappa = v; }},
      {"delta", [](Modele& m, double v) { m.p.dispersion_effondrement = v; }},
      {"alpha", [](Modele& m, double v) { m.p.alpha_densification = v; }},
      {"r", [](Modele& m, double v) { m.p.en_place.r = v; }},
      {"w_C", [](Modele& m, double v) { m.p.en_place.w_C = v; }},
      {"Tg_sec_C", [](Modele& m, double v) { m.p.en_place.Tg_sec_C = v; }},
      {"dispersion", [](Modele& m, double v) { m.p.dispersion_densite = v; }},
      {"D_v", [](Modele& m, double v) { m.p.diffusivite_vapeur_m2_s = v; }},
      {"m", [](Modele& m, double v) { m.p.exposant_densification = v; }},
      {"C_visc", [](Modele& m, double v) { m.o.C_visc = v; }},
      {"s_r", [](Modele& m, double v) { m.p.en_place.s_r = v; }},
      {"k_lig", [](Modele& m, double v) { m.p.en_place.k = v; }},
      {"D_vt", [](Modele& m, double v) { m.p.diffusivite_vapeur_transverse_m2_s = v; }},
      {"n_rho",
       [](Modele& m, double v) {
         m.p.exposant_densite = v;
         m.p.exposant_densite_actif = v != 3.0;
       }},
      {"beta", [](Modele& m, double v) { m.p.beta_effondrement = v; }},
      {"eps_t", [](Modele& m, double v) { m.p.eps_t_effondrement = v; }},
      {"R_c", [](Modele& m, double v) { m.reglages.resistance_contact_m2K_W = v; }},
      {"R_pose",
       [](Modele& m, double v) {
         m.reglages.contact_pose_resistance = true;
         m.reglages.resistance_pose_m2K_W = v;
       }},
      {"D_dens", [](Modele& m, double v) { m.p.D_densification = v; }},
      {"l_bande", [](Modele& m, double v) { m.p.longueur_bande_mm = v; }},
      {"chi", [](Modele& m, double v) { m.p.exposant_contact_paroi = v; }},
      {"pic", [](Modele& m, double v) { m.p.pic_effondrement = v; }},
      {"biot",
       [](Modele& m, double v) {
         m.p.coefficient_biot = v;
         if (m.o.visqueux) m.o.biot = v;
       }},
      {"nu_A", [](Modele& m, double v) { m.o.expansion_laterale = v; }},
      {"s_v",
       [](Modele& m, double v) {
         if (!m.p.en_place.s_calibree) throw std::invalid_argument("s_v : paroi_en_place.ramollissement_vitreux_par_C absent");
         m.p.en_place.s = -v;
       }},
      {"psi", [](Modele& m, double v) { m.p.psi = v; }},
      {"theta_cl", [](Modele& m, double v) { m.p.fermeture_lumens = v; }},
      {"tau_f", [](Modele& m, double v) { if (m.o.visqueux) m.o.temps_fixation_s = v; }},
      {"mu_ms", [](Modele& m, double v) { if (m.o.visqueux) m.o.mecanosorption = v; }},
      {"beta_sh", [](Modele& m, double v) { if (m.o.visqueux) m.o.retrait_par_pct = v; }},
      {"psi_r", [](Modele& m, double v) { m.p.psi_r = v; }},
      {"chi_D", [](Modele& m, double v) { m.p.chi_D = v; }},
      {"s_E",
       [](Modele& m, double v) {
         m.p.s_E = v;
         m.p.s_E_present = true;
       }},
      {"s_rE",
       [](Modele& m, double v) {
         m.p.s_rE = v;
         m.p.s_rE_present = true;
       }},
  };
  return t;
}

std::vector<double> ecarts_log(const std::vector<double>& u, const resolution::Resultat& r, const DonneesPiece& d) {
  std::vector<double> eps_b(r.course_bois_mm.size());
  for (std::size_t i = 0; i < eps_b.size(); ++i) eps_b[i] = r.course_bois_mm[i] / d.piece.e0_mm;
  std::vector<double> out(u.size());
  for (std::size_t i = 0; i < u.size(); ++i) {
    const double e = interp(u[i], r.course_mm, eps_b);
    const double s = interp(u[i], r.course_mm, r.sigma_MPa);
    out[i] = std::log10(std::max(s, 1e-6) / interp(e, d.eps_mes, d.sig_mes));
  }
  return out;
}

}  // namespace

void appliquer(Modele& m, const std::string& nom, double valeur) {
  const auto it = table().find(nom);
  if (it == table().end())
    throw std::invalid_argument("paramètre de calibration inconnu ou non porté en C++ : " + nom);
  it->second(m, valeur);
}

const std::vector<std::string>& noms_parametres() {
  static const std::vector<std::string> n = [] {
    std::vector<std::string> v;
    for (const auto& [k, f] : table()) v.push_back(k);
    return v;
  }();
  return n;
}

double interp(double x, const std::vector<double>& xp, const std::vector<double>& fp) {
  const std::size_t n = xp.size();
  if (n == 0) throw std::invalid_argument("interp : tableau vide");
  if (x == xp[n - 1]) return fp[n - 1];
  if (x > xp[n - 1]) return fp[n - 1];
  if (x < xp[0]) return fp[0];
  const std::size_t j = static_cast<std::size_t>(std::upper_bound(xp.begin(), xp.end(), x) - xp.begin()) - 1;
  if (j >= n - 1) return fp[n - 1];
  if (xp[j] == x) return fp[j];
  const double pente = (fp[j + 1] - fp[j]) / (xp[j + 1] - xp[j]);
  double r = pente * (x - xp[j]) + fp[j];
  if (std::isnan(r)) {
    r = pente * (x - xp[j + 1]) + fp[j + 1];
    if (std::isnan(r) && fp[j] == fp[j + 1]) r = fp[j];
  }
  return r;
}

std::vector<double> ecarts_piece(const DonneesPiece& d, const Modele& m) {
  if (!m.o.visqueux) throw std::invalid_argument("calibration sans viscosité (températures figées) : non portée en C++");
  resolution::Simulation s(d.piece, resolution::phases(d.conditions, m.reglages, d.maintien), m.p, m.o);
  s.simuler();
  const resolution::Resultat& r = s.resultat();
  std::vector<double> out = ecarts_log(d.u_mm, r, d);
  if (!d.maintien) return out;
  const double s_fin = r.sigma_MPa.back();
  std::vector<double> rp(r.sigma_maintien_MPa.size());
  for (std::size_t i = 0; i < rp.size(); ++i) rp[i] = r.sigma_maintien_MPa[i] / s_fin;
  for (std::size_t i = 0; i < d.grille_maintien_s.size(); ++i) {
    const double x = interp(d.grille_maintien_s[i], r.t_maintien_s, rp);
    out.push_back(m.poids_maintiens * std::log10(std::max(x, 1e-6) / std::max(d.r_mes[i], 1e-6)));
  }
  return out;
}

namespace {
// Exécute travail(k) pour k = 0..n_taches-1 sur n_fils fils ; première exception relancée.
void en_parallele(std::size_t n_taches, int n_fils, const std::function<void(std::size_t)>& travail) {
  std::atomic<std::size_t> suivant{0};
  std::exception_ptr erreur;
  std::mutex verrou;
  auto boucle = [&]() {
    for (std::size_t k = suivant++; k < n_taches; k = suivant++) {
      try {
        travail(k);
      } catch (...) {
        std::lock_guard<std::mutex> g(verrou);
        if (!erreur) erreur = std::current_exception();
      }
    }
  };
  const int n = std::max(1, std::min<int>(n_fils, static_cast<int>(n_taches)));
  if (n == 1) {
    boucle();
  } else {
    std::vector<std::thread> fils;
    for (int k = 0; k < n; ++k) fils.emplace_back(boucle);
    for (auto& f : fils) f.join();
  }
  if (erreur) std::rethrow_exception(erreur);
}
}  // namespace

std::vector<std::vector<double>> residus_lot(const std::vector<DonneesPiece>& pieces, const Modele& base,
                                             const std::vector<std::string>& noms,
                                             const std::vector<std::vector<double>>& X, int n_fils) {
  std::vector<Modele> modeles(X.size(), base);
  for (std::size_t k = 0; k < X.size(); ++k) {
    if (X[k].size() != noms.size()) throw std::invalid_argument("residus : un nom par paramètre");
    for (std::size_t i = 0; i < noms.size(); ++i) appliquer(modeles[k], noms[i], std::exp(X[k][i]));
  }
  const std::size_t np = pieces.size();
  std::vector<std::vector<double>> parts(X.size() * np);
  en_parallele(parts.size(), n_fils, [&](std::size_t t) { parts[t] = ecarts_piece(pieces[t % np], modeles[t / np]); });
  std::vector<std::vector<double>> out(X.size());
  for (std::size_t k = 0; k < X.size(); ++k)
    for (std::size_t i = 0; i < np; ++i) out[k].insert(out[k].end(), parts[k * np + i].begin(), parts[k * np + i].end());
  return out;
}

std::vector<double> residus(const std::vector<DonneesPiece>& pieces, const Modele& base,
                            const std::vector<std::string>& noms, const std::vector<double>& x, int n_fils) {
  return residus_lot(pieces, base, noms, {x}, n_fils)[0];
}

std::vector<double> grille(double lo, double hi, int n) {
  const int k = n / 3;
  std::vector<double> g;
  const double p1 = (0.05 - lo) / k;
  for (int i = 0; i < k; ++i) g.push_back(i * p1 + lo);
  const int m = n - k;
  const double p2 = (hi - 0.05) / (m - 1);
  for (int i = 0; i < m; ++i) g.push_back(i == m - 1 ? hi : i * p2 + 0.05);
  return g;
}

void preparer(std::vector<DonneesPiece>& pieces, const Modele& m, double eps_lo, double eps_hi, int n_instants,
              int n_fils) {
  en_parallele(pieces.size(), n_fils, [&](std::size_t k) {
    DonneesPiece& d = pieces[k];
    resolution::Simulation s(d.piece, resolution::phases(d.conditions, m.reglages, false), m.p, m.o);
    s.simuler();
    const auto& r = s.resultat();
    std::vector<double> eb(r.course_bois_mm.size());
    for (std::size_t i = 0; i < eb.size(); ++i) eb[i] = r.course_bois_mm[i] / d.piece.e0_mm;
    const auto g = grille(eps_lo, std::min(eps_hi, eb.back() - 1e-3), n_instants);
    d.u_mm.clear();
    for (double x : g) {
      std::size_t i = static_cast<std::size_t>(std::lower_bound(eb.begin(), eb.end(), x) - eb.begin());
      i = std::min(i, r.t_s.size() - 1);
      d.u_mm.push_back(r.course_mm[i]);
    }
  });
}

ResultatCalibration calibrer(const std::vector<DonneesPiece>& pieces, const Modele& base,
                             const std::vector<std::string>& noms, std::vector<double> x0,
                             const std::vector<double>& bas, const std::vector<double>& haut, int n_fils,
                             int max_evaluations, const std::function<void(int, double)>& avancement) {
  const std::size_t n = noms.size();
  for (std::size_t j = 0; j < n; ++j) x0[j] = std::min(std::max(x0[j], bas[j] + 1e-6), haut[j] - 1e-6);
  numerique::OptionsLM opt;
  opt.max_evaluations = max_evaluations;
  const auto lm = numerique::levenberg_marquardt(
      [&](const std::vector<numerique::Point>& X) { return residus_lot(pieces, base, noms, X, n_fils); }, x0, bas,
      haut, opt, avancement);
  ResultatCalibration c;
  c.x = lm.x;
  c.residus = lm.residus;
  c.iterations = lm.iterations;
  c.evaluations = lm.evaluations;
  c.arret = lm.arret;
  const double m = static_cast<double>(lm.residus.size());
  double ss = 0.0;
  for (double v : lm.residus) ss += v * v;
  const double s2 = ss / std::max(m - static_cast<double>(n), 1.0);
  c.rms_log10 = std::sqrt(s2);
  std::vector<std::vector<double>> inv;
  c.incertitude_rel.assign(n, std::nan(""));
  if (numerique::inverse_JtJ(lm.jacobien, inv)) {
    c.covariance_ok = true;
    for (std::size_t j = 0; j < n; ++j) c.incertitude_rel[j] = std::sqrt(s2 * inv[j][j]);
    c.correlations.assign(n, std::vector<double>(n));
    for (std::size_t a = 0; a < n; ++a)
      for (std::size_t b = 0; b < n; ++b) c.correlations[a][b] = s2 * inv[a][b] / (c.incertitude_rel[a] * c.incertitude_rel[b]);
  }
  return c;
}

std::vector<EvaluationPiece> evaluer(const std::vector<DonneesPiece>& pieces, const Modele& m, double eps_lo,
                                     double eps_hi, int n_fils) {
  std::vector<EvaluationPiece> out(pieces.size());
  en_parallele(pieces.size(), n_fils, [&](std::size_t k) {
    const DonneesPiece& d = pieces[k];
    resolution::OptionsIntegrateur o = m.o;
    if (d.piece.v_mm_min > 100) o.dt_s = 0.01;
    resolution::Simulation s(d.piece, resolution::phases(d.conditions, m.reglages, false), m.p, o);
    s.simuler();
    const auto& r = s.resultat();
    EvaluationPiece& ev = out[k];
    ev.sigma_MPa = r.sigma_MPa;
    for (double c : r.course_bois_mm) ev.eps_bois.push_back(c / d.piece.e0_mm);
    ev.grille_eps = grille(eps_lo, std::min({eps_hi, ev.eps_bois.back() - 1e-3, d.eps_mes.back()}), 28);
    double s2 = 0.0, s1 = 0.0;
    for (double g : ev.grille_eps) {
      const double x = std::log10(interp(g, ev.eps_bois, ev.sigma_MPa) / interp(g, d.eps_mes, d.sig_mes));
      ev.ecarts.push_back(x);
      s2 += x * x;
      s1 += x;
    }
    ev.rms_log = std::sqrt(s2 / static_cast<double>(ev.ecarts.size()));
    ev.biais_log = s1 / static_cast<double>(ev.ecarts.size());
  });
  return out;
}

std::vector<std::vector<double>> relaxations(const std::vector<DonneesPiece>& pieces, const Modele& m, int n_fils) {
  std::vector<std::vector<double>> out(pieces.size());
  en_parallele(pieces.size(), n_fils, [&](std::size_t k) {
    const DonneesPiece& d = pieces[k];
    if (d.grille_maintien_s.empty()) return;
    resolution::Simulation s(d.piece, resolution::phases(d.conditions, m.reglages, true), m.p, m.o);
    s.simuler();
    const auto& r = s.resultat();
    std::vector<double> rp(r.sigma_maintien_MPa.size());
    for (std::size_t i = 0; i < rp.size(); ++i) rp[i] = r.sigma_maintien_MPa[i] / r.sigma_MPa.back();
    for (double g : d.grille_maintien_s) out[k].push_back(interp(g, r.t_maintien_s, rp));
  });
  return out;
}

std::vector<resolution::EtatOuverture> etats_ouverture(const std::vector<DonneesPiece>& pieces, const Modele& m,
                                                       const resolution::ConstantesOuverture& k, int n_fils) {
  std::vector<resolution::EtatOuverture> out(pieces.size());
  en_parallele(pieces.size(), n_fils, [&](std::size_t j) {
    const DonneesPiece& d = pieces[j];
    resolution::ConditionsEssai c = d.conditions;
    c.t_maintien_min = std::max(c.t_maintien_min, k.maintien_minimal_s / 60.0);
    resolution::Simulation s(d.piece, resolution::phases(c, m.reglages, true), m.p, m.o);
    s.simuler();
    const auto& r = s.resultat();
    resolution::EtatOuverture& e = out[j];
    e.sigma_max_MPa = r.sigma_MPa.back();
    e.sigma_ouv_MPa = r.sigma_maintien_MPa.empty() ? e.sigma_max_MPa : r.sigma_maintien_MPa.back();
    e.r_ouv = e.sigma_ouv_MPa / std::max(e.sigma_max_MPa, 1e-9);
    e.h0_mm = s.plaque().h0_mm;
    e.eps_couches = s.eps();
    e.M_couches = s.plaque().M;
    e.T_couches = s.plaque().T_C;
    for (std::size_t i = 0; i < e.h0_mm.size(); ++i) e.u_bois_mm += e.h0_mm[i] * e.eps_couches[i];
  });
  return out;
}

ResultatLambda calibrer_lambda(const std::vector<DonneesPiece>& pieces, const std::vector<resolution::EtatOuverture>& etats,
                               const std::vector<double>& e_apres, const resolution::ConstantesOuverture& k) {
  const double fd = resolution::kww(k.t_suivi_s + k.t_sortie_s, k.tau, k.beta);
  auto lambda_pour = [&](const resolution::ConstantesOuverture& kk, double* err) {
    std::vector<double> X, Y;
    for (std::size_t j = 0; j < pieces.size(); ++j) {
      if (std::isnan(e_apres[j])) continue;
      const auto [ri, rd] = resolution::parts(pieces[j].piece.aire0_mm2(), etats[j], kk, 1.0);
      X.push_back(ri + rd * fd);
      Y.push_back(e_apres[j] - (pieces[j].piece.e0_mm - etats[j].u_bois_mm));
    }
    double xy = 0.0, xx = 0.0;
    for (std::size_t i = 0; i < X.size(); ++i) {
      xy += X[i] * Y[i];
      xx += X[i] * X[i];
    }
    const double lam = xy / xx;
    if (err) {
      double s = 0.0;
      for (std::size_t i = 0; i < X.size(); ++i) s += (lam * X[i] - Y[i]) * (lam * X[i] - Y[i]);
      *err = std::sqrt(s / static_cast<double>(X.size()));
    }
    return lam;
  };
  ResultatLambda r;
  for (double e : e_apres) r.n_pieces += std::isnan(e) ? 0 : 1;
  if (r.n_pieces == 0) {
    r.lambda = k.lambda;
    r.M_c_pct = k.M_c_pct;
    return r;
  }
  if (k.forme_humidite == "M_plus_Mc") {  // calibrer_M_c : grille 0, 0.5 … 9.5 puis 10, 12 … 30 %
    std::vector<double> grille;
    for (int i = 0; i < 20; ++i) grille.push_back(0.5 * i);
    for (int i = 0; i < 11; ++i) grille.push_back(10.0 + 2.0 * i);
    double meilleur = std::numeric_limits<double>::infinity();
    for (double Mc : grille) {
      resolution::ConstantesOuverture k2 = k;
      k2.M_c_pct = Mc;
      double err = 0.0;
      const double lam = lambda_pour(k2, &err);
      if (err < meilleur) {
        meilleur = err;
        r.M_c_pct = Mc;
        r.lambda = lam;
      }
    }
  } else {
    r.M_c_pct = k.M_c_pct;
    r.lambda = lambda_pour(k, nullptr);
  }
  return r;
}

}  // namespace densif::calibration
