// Portage de densif6/resolution/integrateur.py (simuler_noyau, _etat_couches, _pas_eau, _reponse) et de
// resolution/simulation.py (protocole, préparation, Resultat). Même ordre des opérations que le Python : les
// résultats se comparent nombre à nombre (tests_croisement6).
#include "densif6/simulation.hpp"

#include <algorithm>
#include <chrono>
#include <cmath>
#include <stdexcept>

namespace densif6 {

namespace {
double maintenant() {
  using namespace std::chrono;
  return duration<double>(steady_clock::now().time_since_epoch()).count();
}
}  // namespace

const char* nom_segment(int type) {
  switch (type) {
    case POSE: return "pose";
    case CHARGE: return "charge";
    case MAINTIEN: return "maintien";
    case REMONTEE: return "remontée";
    case FORCE: return "force";
    case SORTIE: return "sortie";
    default: return "?";
  }
}

const char* Simulation::nom_bloc(int b) {
  switch (b) {
    case PAS_DE_TEMPS: return "pas de temps";
    case EAU: return "eau";
    case CHALEUR: return "chaleur";
    case PROPRIETES: return "propriétés";
    case MECANIQUE: return "mécanique";
    case MEMOIRE: return "mémoire";
    default: return "?";
  }
}

int Simulation::station_du_bloc(int b) {
  // Stations du parcours (contenu6/parcours) : 1 chauffer, 2 sécher, 3 ramollir et 4 la paroi (propriétés),
  // 5 les cellules et 6 écraser (mécanique), 7 pas suivant, 8 maintenir et ouvrir (mémoire). Affichage seulement.
  switch (b) {
    case PAS_DE_TEMPS: return 7;
    case EAU: return 2;
    case CHALEUR: return 1;
    case PROPRIETES: return 3;
    case MECANIQUE: return 6;
    case MEMOIRE: return 8;
    default: return 0;
  }
}

Modele Modele::avec(const std::map<std::string, double>& valeurs) const {
  Modele m = *this;
  for (const auto& kv : valeurs) {
    auto it = m.materiau.find(kv.first);
    if (it == m.materiau.end()) throw std::out_of_range("Paramètre « " + kv.first + " » absent de materiau_v6.json");
    it->second = kv.second;
  }
  m.preparer();
  return m;
}

std::vector<Segment> protocole_standard(const Essai& e, const Projet& pr, double taux) {
  if (taux < 0.0) taux = (e.taux_compression && *e.taux_compression != 0.0) ? *e.taux_compression : 0.60;
  const double tm = std::max(e.t_maintien_min * 60.0, pr.maintien_minimal_s);
  std::vector<Segment> s(6);
  s[0].type = POSE;
  s[0].duree_s = pr.mise_en_place_s;
  s[1].type = CHARGE;
  s[1].taux = taux;
  s[1].vitesse_mm_min = e.v_mm_min;
  s[2].type = MAINTIEN;
  s[2].duree_s = tm;
  s[3].type = REMONTEE;
  s[3].vitesse_mm_min = pr.vitesse_ouverture_mm_min;
  s[3].force_N = pr.force_suivi_N;
  s[4].type = FORCE;
  s[4].force_N = pr.force_suivi_N;
  s[4].duree_s = pr.duree_suivi_s;
  s[5].type = SORTIE;
  s[5].duree_s = pr.delai_pied_a_coulisse_s;
  return s;
}

// ---------------------------------------------------------------------------------------------------------------
// Conditionnement (physique/conditionnement.py)

double diffusivite_eau_liee(double T_C, double M_pct) {
  return 7e-6 * std::exp(-(38500.0 - 290.0 * M_pct) / (R_GAZ * (T_C + 273.15)));
}

namespace {
// secondes depuis 1970 d'une date ISO « AAAA-MM-JJTHH:MM[:SS[.ffffff]] » (heure locale naïve, comme datetime)
double secondes_iso(const std::string& s) {
  int Y = 0, Mo = 0, D = 0, h = 0, mi = 0;
  double sec = 0;
  if (s.size() < 10) throw std::invalid_argument("date illisible : " + s);
  Y = std::stoi(s.substr(0, 4));
  Mo = std::stoi(s.substr(5, 2));
  D = std::stoi(s.substr(8, 2));
  if (s.size() >= 16) {
    h = std::stoi(s.substr(11, 2));
    mi = std::stoi(s.substr(14, 2));
  }
  if (s.size() >= 19) sec = std::stoi(s.substr(17, 2));
  if (s.size() > 20 && s[19] == '.') {
    double f = 0, m = 0.1;
    for (size_t k = 20; k < s.size() && s[k] >= '0' && s[k] <= '9'; ++k, m *= 0.1) f += (s[k] - '0') * m;
    sec += f;
  }
  // jours depuis 1970-01-01 (algorithme de H. Hinnant)
  const int y = Y - (Mo <= 2 ? 1 : 0);
  const int era = (y >= 0 ? y : y - 399) / 400;
  const unsigned yoe = static_cast<unsigned>(y - era * 400);
  const unsigned doy = (153 * (Mo + (Mo > 2 ? -3 : 9)) + 2) / 5 + D - 1;
  const unsigned doe = yoe * 365 + yoe / 4 - yoe / 100 + doy;
  const long jours = static_cast<long>(era) * 146097 + static_cast<long>(doe) - 719468;
  return static_cast<double>(jours) * 86400.0 + h * 3600.0 + mi * 60.0 + sec;
}

// scipy.linalg.solve_banded((1, 1)) → LAPACK gtsv ; matrice à diagonale dominante : pas d'échange de lignes.
void pas_fick(std::vector<double>& M, double Ms, double D, double h, double dt_s) {
  const size_t n = M.size();
  const double a = D * dt_s / (h * h);
  std::vector<double> d(n, 1 + 2 * a), du(n, -a), dl(n, -a);
  d[0] = 1 + a;
  d[n - 1] = 1 + 3 * a;
  std::vector<double>& b = M;
  b[n - 1] += 2 * a * Ms;
  for (size_t i = 0; i + 1 < n; ++i) {
    const double fact = dl[i] / d[i];
    d[i + 1] = d[i + 1] - fact * du[i];
    b[i + 1] = b[i + 1] - fact * b[i];
  }
  b[n - 1] = b[n - 1] / d[n - 1];
  if (n > 1) b[n - 2] = (b[n - 2] - du[n - 2] * b[n - 1]) / d[n - 2];
  for (size_t ii = n - 2; ii-- > 0;) b[ii] = (b[ii] - du[ii] * b[ii + 1] - 0.0 * b[ii + 2]) / d[ii];
}

std::vector<double> evoluer(const std::vector<double>& M0, double Ms, double D, double h, double duree_s,
                            int n_pas = 30) {
  std::vector<double> M = M0;
  if (duree_s <= 0) return M;
  const double d = duree_s / n_pas;
  for (int k = 0; k < n_pas; ++k) pas_fick(M, Ms, D, h, d);
  return M;
}
}  // namespace

std::vector<double> profil_demi(const std::vector<std::pair<std::string, double>>& historique, double M0,
                                double e0_mm, double T_cond_C, double facteur_D, int n, double M_max,
                                const LoiDiffusion& D_transv) {
  if (historique.size() < 2) return {};
  const double h = 0.5 * e0_mm * 1e-3 / n;
  std::vector<double> t, Mm;
  for (const auto& kv : historique) {
    t.push_back(secondes_iso(kv.first));
    Mm.push_back(kv.second);
  }
  std::vector<double> M(static_cast<size_t>(n), Mm[0]);
  for (size_t k = 1; k < t.size(); ++k) {
    const double d = t[k] - t[k - 1];
    const double Mmoy = 0.5 * (Mm[k - 1] + Mm[k]);
    const double D = D_transv ? D_transv(T_cond_C, Mmoy / 100.0) : facteur_D * diffusivite_eau_liee(T_cond_C, Mmoy);
    double lo = 0.0, hi = M_max;
    for (int it = 0; it < 40; ++it) {
      const double mid = 0.5 * (lo + hi);
      if (moyenne_np(evoluer(M, mid, D, h, d)) < Mm[k]) lo = mid;
      else hi = mid;
    }
    M = evoluer(M, 0.5 * (lo + hi), D, h, d);
  }
  const double dec = M0 - moyenne_np(M);
  for (double& v : M) v = v + dec;
  return M;
}

std::vector<double> profil_couches(const Essai& e, const std::vector<double>& z_rel, double facteur_D,
                                   const LoiDiffusion& D_transv) {
  if (!e.M0_pct) return {};
  const std::vector<double> pd = profil_demi(e.historique_M, *e.M0_pct, e.e0_mm, e.T_initiale_C, facteur_D, 20, 30.0,
                                             D_transv);
  if (pd.empty()) return {};
  const size_t n = pd.size();
  std::vector<double> x(n);
  for (size_t k = 0; k < n; ++k) x[k] = (static_cast<double>(k) + 0.5) / static_cast<double>(n);
  std::vector<double> out(z_rel.size());
  for (size_t i = 0; i < z_rel.size(); ++i) {
    const double r = std::fabs(2 * z_rel[i] - 1.0);
    double v = interp(r, x.data(), pd.data(), n);
    v = std::min(std::max(v, 0.0), 30.0);
    out[i] = v / 100.0;
  }
  return out;
}

// ---------------------------------------------------------------------------------------------------------------
// Simulation

Simulation::Simulation(const Modele& m, const Essai& e, std::vector<Segment> segments, int n_couches,
                       double dt_charge, bool enregistrement_complet)
    : complet_(enregistrement_complet) {
  const Projet& pr = m.projet;
  if (!e.rho0 || !e.M0_pct) throw std::invalid_argument("essai " + e.code + " : masse volumique ou humidité inconnue");
  // entrées impossibles refusées ici : au-delà, elles donneraient des NaN dans toutes les couches
  auto positif = [&](double v, const char* nom) {
    if (!(std::isfinite(v) && v > 0.0)) throw std::invalid_argument("essai " + e.code + " : " + nom + " doit être positif");
  };
  positif(e.e0_mm, "l'épaisseur");
  positif(e.L0_mm, "la longueur");
  positif(e.W0_mm, "la largeur");
  positif(*e.rho0, "la masse volumique");
  if (*e.rho0 >= valeur(m.materiau, "cellules.rho_paroi"))
    throw std::invalid_argument("essai " + e.code + " : masse volumique supérieure à celle de la paroi");
  if (!(std::isfinite(*e.M0_pct) && *e.M0_pct >= 0.0))
    throw std::invalid_argument("essai " + e.code + " : l'humidité ne peut pas être négative");
  if (!std::isfinite(e.T_initiale_C) || !std::isfinite(e.T_plateaux_C))
    throw std::invalid_argument("essai " + e.code + " : température illisible");
  segs_ = segments.empty() ? protocole_standard(e, pr) : std::move(segments);
  const int n = n_couches > 0 ? n_couches : pr.n_couches;
  el_ = elements(m.materiau, m.options, *e.rho0);
  p_ = m.p.empty() ? construire(m.materiau, m.options) : m.p;
  h0_ = maillage(e.e0_mm * 1e-3, n, pr.maillage);
  double v_ch = -1.0;
  for (const auto& s : segs_)
    if (s.type == CHARGE) v_ch = std::max(v_ch, s.vitesse_mm_min);
  if (v_ch < 0) v_ch = 20.0;
  if (m.options.get("temps_selon_vitesse", false)) {
    p_[P_t_el] *= 20.0 / v_ch;
    p_[P_t_eff] *= 20.0 / v_ch;
  }
  tab_ = &table_selon(m.options.get("isotherme_prolongee", false));
  N_ = static_cast<int>(h0_.size());
  NE_ = static_cast<int>(el_.poids.size());
  const double v = v_ch / 60.0;
  double dtc = dt_charge;
  if (!(dtc > 0)) dtc = std::min(std::max(pr.increment_charge * e.e0_mm / v, 0.002), 1.0);
  dts_ = {dtc, pr.dt_maintien_max_s, pr.dt_ouverture_s, pr.dt_pose_s};
  // tableau des segments
  e0_mm_ = e.e0_mm;
  double duree = 0.0;
  for (const auto& s : segs_) {
    std::array<double, 3> l{static_cast<double>(s.type), 0.0, 0.0};
    switch (s.type) {
      case POSE:
      case MAINTIEN:
      case SORTIE: l[1] = s.duree_s; break;
      case CHARGE:
        l[1] = s.taux * e0_mm_;
        l[2] = s.vitesse_mm_min / 60.0;
        break;
      case REMONTEE:
        l[1] = s.vitesse_mm_min / 60.0;
        l[2] = s.force_N;
        break;
      case FORCE:
        l[1] = s.force_N;
        l[2] = s.duree_s;
        break;
      default: throw std::invalid_argument("type de segment inconnu");
    }
    seg_.push_back(l);
  }
  // durée prévue : Σ durées (dans l'ordre des segments), puis Σ des charges
  {
    double a = 0.0;
    for (const auto& s : segs_)
      if (s.type == POSE || s.type == MAINTIEN || s.type == SORTIE || s.type == FORCE) a += s.duree_s;
    double b = 0.0;
    for (const auto& s : segs_)
      if (s.type == CHARGE) b += s.taux * e0_mm_ / (s.vitesse_mm_min / 60.0);
    duree = (0 + a) + (0 + b);
  }
  duree_prevue_ = duree > 0 ? duree : 1.0;
  n_max_ = static_cast<long>(duree / std::min(dtc, dts_[2]) + 20000);
  const double k = pr.raideur_kN_mm;
  k_N_mm_ = k != 0.0 ? k * 1000.0 : 0.0;
  // humidité initiale
  std::vector<double> M_init(static_cast<size_t>(N_), *e.M0_pct / 100.0);
  if (m.options.get("profil_humidite_initial", false)) {
    std::vector<double> cs(h0_.size());
    double c = 0.0;
    for (size_t i = 0; i < h0_.size(); ++i) {
      c += h0_[i];
      cs[i] = c;
    }
    const double tot = somme_np(h0_.data(), h0_.size());
    std::vector<double> zc(h0_.size());
    for (size_t i = 0; i < h0_.size(); ++i) zc[i] = (cs[i] - 0.5 * h0_[i]) / tot;
    const double fd = contient(m.materiau, "eau.facteur_diffusion_transverse")
                          ? valeur(m.materiau, "eau.facteur_diffusion_transverse")
                          : 1.0;
    LoiDiffusion D_transv;
    if (m.options.get("diffusion_transverse", false)) {
      const double rs = p_[P_rho_s], tiso = p_[P_T_iso_max], frad = p_[P_f_rad], rho0 = *e.rho0;
      D_transv = [this, rs, tiso, frad, rho0](double T_C, double M) {
        const double va = 1.0 - rho0 / rs * (1.0 + M * rs / 1000.0);
        return frad * diffusivite_transverse(M, T_C, va, rs, p_.data(), *tab_, tiso);
      };
    }
    std::vector<double> pc = profil_couches(e, zc, fd, D_transv);
    if (!pc.empty()) M_init = pc;
  }
  rho0_ = *e.rho0;
  A_mm2_ = e.aire0_mm2();
  Lm_ = e.L0_mm * 1e-3;
  Wm_ = e.W0_mm * 1e-3;
  T_plateau_ = e.T_plateaux_C;
  T_air_enc_ = e.T_plateaux_C;
  h_air_enc_ = pr.h_air_W_m2K;
  T_amb_ = pr.T_ambiante_C;
  h_amb_ = pr.h_air_ambiant_W_m2K;

  // --- état initial (simuler_noyau) ---
  const size_t NN = static_cast<size_t>(N_), NNE = static_cast<size_t>(N_) * NE_;
  h0mm_.resize(NN);
  for (size_t i = 0; i < NN; ++i) h0mm_[i] = h0_[i] * 1e3;
  T_.assign(NN, e.T_initiale_C);
  M_ = M_init;
  M_init_ = M_init;
  for (auto* v : {&defl_, &dvL_, &dvH_, &flex_, &flex_new_, &dflex_, &esh_, &msec_, &FoL_, &FoW_, &kD_, &Ew_})
    v->assign(NN, 0.0);
  x_.assign(NNE, 0.0);
  dmem_.assign(NNE, 0.0);
  dmode_.assign(NNE * 3, 0.0);
  w_mode_ = {1.0 / 6.0, 2.0 / 3.0, 1.0 / 6.0};
  m_mode_ = {std::exp(-std::sqrt(3.0) * p_[P_s_fix]), 1.0, std::exp(std::sqrt(3.0) * p_[P_s_fix])};
  dsto_.assign(NNE, 0.0);
  ems_.assign(NNE, 0.0);
  cperm_.assign(NNE, 0.0);
  eps_c_.assign(NN, 0.0);
  x_new_.assign(NNE, 0.0);
  eps_new_.assign(NN, 0.0);
  dM_.assign(NN, 0.0);
  sc_.assign(NNE, 0.0);
  psic_.assign(NNE, 0.0);
  eD_.assign(NNE, 0.0);
  E0_.assign(NNE, 0.0);
  sv_.assign(NNE, 0.0);
  eD_v_.assign(NNE, 0.0);
  taur_.assign(NN, 0.0);
  Cap_.assign(NN, 0.0);
  hc_.assign(NN, 0.0);
  kc_.assign(NN, 0.0);
  const double Ev_ref = module_paroi_vitreux_ref(p_.data());
  Estar_v_.resize(static_cast<size_t>(NE_));
  for (int e2 = 0; e2 < NE_; ++e2) Estar_v_[e2] = p_[P_C_E] * Ev_ref * std::pow(el_.rr[e2], p_[P_n_E]);
  fixe_sechage_ = p_[P_opt_fix_sechage] > 0.5;
  fixation_ = p_[P_opt_memoire] > 0.5;
  h_m_enc_ = h_air_enc_ / 1200.0;
  h_m_amb_ = h_amb_ / 1200.0;
  etat_couches(dts_[0]);

  // résultat : en-tête
  r_.segments = segs_;
  for (const auto& s : segs_) r_.types.push_back(s.type);
  r_.N = N_;
  r_.e0_mm = e0_mm_;
  r_.el = el_;
  const size_t nseg = segs_.size();
  r_.fin_T.assign(nseg * NN, 0.0);
  r_.fin_M.assign(nseg * NN, 0.0);
  r_.fin_eps.assign(nseg * NN, 0.0);
  r_.fin_memoire.assign(nseg * NN, 0.0);
  r_.fin_ecrasement.assign(nseg * NN, 0.0);
  r_.fin_mecanosorption.assign(nseg * NN, 0.0);
  r_.fin_M_moyenne.assign(nseg * NN, 0.0);
  r_.fin_scal.assign(nseg, {0.0, 0.0, 0.0, 0.0});
  r_.h0_mm = h0mm_;
  r_.M_debut = M_init_;
  {
    const double tot = somme_np(h0_.data(), h0_.size());
    for (double h : h0_) r_.poids_couches.push_back(h / tot);
  }
  {
    std::vector<double> zf(NN + 1, 0.0);
    double c = 0.0;
    for (size_t i = 0; i < NN; ++i) {
      c += h0_[i];
      zf[i + 1] = c;
    }
    for (auto& z : zf) z *= 1e3;
    r_.z0_mm.resize(NN);
    for (size_t i = 0; i < NN; ++i) r_.z0_mm[i] = 0.5 * (zf[i + 1] + zf[i]);
  }
  const size_t reserve = static_cast<size_t>(std::min<long>(n_max_, 200000));
  r_.t.reserve(reserve);
  js_ = 0;
  if (nseg == 0) fini_ = true;
  else preparer_segment();
}

void Simulation::etat_couches(double dt) {
  const double* p = p_.data();
  const double EN = module_paroi_caoutchouc(p);
  const double Ev = module_paroi_vitreux_ref(p);
  for (int i = 0; i < N_; ++i) {
    const double TsL = T_[i] - tg_lignine_C(M_[i], p);
    const double TsH = T_[i] - tg_hemicelluloses_C(M_[i], p);
    double Ew;
    if (p[P_opt_visco_mem] > 0.5) {
      // élément de Maxwell par constituant (option) : part de la flexion dont la contrainte vitreuse n'a pas relaxé
      const double uL = dt / tau_mobilite_s(T_[i], TsL, p);
      const double uH = dt / tau_mobilite_s(T_[i], TsH, p);
      double df = dflex_[i];
      if (defl_[i] + df < 1e-9) df = 1e-9;
      const double s = defl_[i] + df;
      const double zL = (dvL_[i] * std::exp(-std::min(uL, 700.0)) + df * retention(uL)) / s;
      const double zH = (dvH_[i] * std::exp(-std::min(uH, 700.0)) + df * retention(uH)) / s;
      Ew = module_paroi_memoire(TsL, TsH, zL, zH, p);
    } else {
      Ew = module_paroi(TsL, TsH, T_[i], p[P_t_eff], p);
    }
    Ew_[i] = Ew;
    const double Ew_el = module_paroi(TsL, TsH, T_[i], p[P_t_el], p);
    const double ENi = EN < Ew ? EN : Ew;
    const double sys_ =
        p[P_opt_seuil_eyring] > 0.5 ? seuil_eyring(Ew, ENi, Ev, T_[i], p) : seuil_paroi(TsL, TsH, p);
    taur_[i] = tau_mobilite_s(T_[i], TsL, p);
    for (int e = 0; e < NE_; ++e) {
      const ProprietesCellule c = proprietes(el_.tl[e], el_.rr[e], Ew, ENi, sys_, M_[i], T_[i], Ew_el, p);
      const size_t k = static_cast<size_t>(i) * NE_ + e;
      sc_[k] = c.s_c;
      psic_[k] = c.psi_c;
      // le volume libéré par les parois qui sèchent est rendu par la couche entière (retrait esh) : ε_D réduit d'autant
      eD_[k] = c.eD - esh_[i] > 0.05 ? c.eD - esh_[i] : 0.05;
      E0_[k] = c.E0;
      sv_[k] = c.sv;
    }
  }
}

void Simulation::preparer_segment() {
  ty_ = static_cast<int>(seg_[js_][0]);
  t0_ = t_;
  fini_seg_ = false;
  n_pas_seg_ = 0;
  if (ty_ == CHARGE && u_ == 0.0 && p_[P_a_retrait] > 0.0) {
    // la traverse touche la pièce là où elle est (retirée depuis la mesure de e0) : course comptée depuis ce contact
    u_contact_ = ub_ > 0.0 ? ub_ : 0.0;
    u_ = u_contact_;
    r_.u_contact_mm = u_contact_;
  }
}

void Simulation::fin_segment() {
  const size_t NN = static_cast<size_t>(N_);
  r_.fin_scal[js_] = {t_, u_, ub_, sig_};
  for (int i = 0; i < N_; ++i) {
    const size_t o = js_ * NN + i;
    r_.fin_T[o] = T_[i];
    r_.fin_M[o] = M_[i];
    r_.fin_M_moyenne[o] = M_moyenne(i);
    r_.fin_eps[o] = eps_c_[i];
    double a1 = 0.0, a2 = 0.0, a3 = 0.0;
    for (int e = 0; e < NE_; ++e) {
      const size_t k = static_cast<size_t>(i) * NE_ + e;
      a1 += el_.poids[e] * dmem_[k];
      a2 += el_.poids[e] * x_[k];
      a3 += el_.poids[e] * ems_[k];
    }
    r_.fin_memoire[o] = a1;
    r_.fin_ecrasement[o] = a2;
    r_.fin_mecanosorption[o] = a3;
  }
  ++js_;
  if (js_ >= static_cast<int>(seg_.size())) fini_ = true;
  else preparer_segment();
}

double Simulation::reponse(double sig, std::vector<double>& x_out, std::vector<double>& eps_out, double* dtot_out) {
  const double* p = p_.data();
  double tot = 0.0, dtot = 0.0;
  ++chronos_.n_reponses;
  // déformation élastique de la couche ACTUELLE rapportée à h0 : exposant n + 1 (v6.5)
  const double nE = p[P_opt_el_actuelle] > 0.5 ? p[P_n_E] + 1.0 : p[P_n_E];
  for (int i = 0; i < N_; ++i) {
    double el = 0.0, de = 0.0;
    for (int e = 0; e < NE_; ++e) {
      const size_t k = static_cast<size_t>(i) * NE_ + e;
      const Valeur2 r = ecrasement(sig, x_[k], dmem_[k], dsto_[k], dt_, sc_[k], psic_[k], eD_[k], sv_[k],
                                   sc_[k] / E0_[k], taur_[i], p);
      const double xn = r.a, dx = r.b;
      const double Eu = module_actuel(E0_[k], xn, nE);
      double u = 1.0 - xn;
      if (u < 0.02) u = 0.02;
      const double g = xn < eD_[k] ? xn / eD_[k] : 1.0;
      double lk = p[P_lam_ct];
      if (p[P_opt_ct_memoire] > 0.5) {
        double fm = dsto_[k] > 1e-12 ? dmem_[k] / dsto_[k] : 1.0;
        if (fm > 1.0) fm = 1.0;
        lk = lk * fm;
      }
      const double ct = lk * g * std::log(1.0 + sig / p[P_sig0_ct]);
      el += el_.poids[e] * (sig / Eu + xn + ems_[k] + ct + cperm_[k]);
      de += el_.poids[e] * (1.0 / Eu + dx * (1.0 - nE * sig / (Eu * u)) + lk * g / (p[P_sig0_ct] + sig) +
                            dx * lk * std::log(1.0 + sig / p[P_sig0_ct]) / eD_[k]);
      x_out[k] = xn;
    }
    flex_new_[i] = el;
    el += esh_[i];
    eps_out[i] = el;
    tot += h0mm_[i] * el;
    dtot += h0mm_[i] * de;
  }
  if (dtot_out) *dtot_out = dtot;
  return tot;
}

void Simulation::bloc_pas_de_temps() {
  while (!fini_) {
    const auto& s = seg_[js_];
    double dt = 0.0;
    if (ty_ == POSE) {
      dt = dts_[3];
      if (t_ + dt >= t0_ + s[1] - 1e-9) {
        dt = t0_ + s[1] - t_;
        fini_seg_ = true;
      }
    } else if (ty_ == CHARGE) {
      dt = dts_[0];
      double du = s[2] * dt;
      if (u_ + du >= s[1] + u_contact_ - 1e-12) {
        du = s[1] + u_contact_ - u_;
        dt = du / s[2];
        fini_seg_ = true;
      }
    } else if (ty_ == MAINTIEN || ty_ == FORCE || ty_ == SORTIE) {
      const double dur = ty_ != FORCE ? s[1] : s[2];
      dt = dts_[2] * (1.0 + (t_ - t0_) / 2.0);
      if (dt > dts_[1]) dt = dts_[1];
      if (t_ + dt >= t0_ + dur - 1e-9) {
        dt = t0_ + dur - t_;
        fini_seg_ = true;
      }
    } else {
      dt = dts_[2];
    }
    if (dt <= 0.0) {
      fin_segment();
      continue;
    }
    dt_ = dt;
    t_ += dt;
    ++n_pas_seg_;
    bloc_ = EAU;
    return;
  }
}

void Simulation::bloc_eau() {
  const double* p = p_.data();
  const bool par_couche = p[P_opt_vaisseaux_couche] > 0.5;
  for (int i = 0; i < N_; ++i)
    for (int e = 0; e < NE_; ++e)
      eD_v_[static_cast<size_t>(i) * NE_ + e] = par_couche ? eD_[static_cast<size_t>(i) * NE_ + e] : eD_[e];
  const bool faces_air_bas = ty_ == SORTIE;
  const bool faces_air_haut = ty_ == POSE || ty_ == SORTIE;
  const double h_m = ty_ == SORTIE ? h_m_amb_ : h_m_enc_;
  const double dt = dt_;
  const double Tiso = p[P_T_iso_max];
  const double rv_inf = p[P_rho_v_amb];
  const double fv = el_.fraction_vaisseaux, rrv = el_.rr_vaisseaux, rr_bois = el_.rr_bois;
  for (int i = 0; i < N_ && p[P_opt_sechage] > 0.5; ++i) {
    double num = 0.0, den = 0.0;
    for (int e = 0; e < NE_; ++e) {
      if (el_.pop[e] == 0) {
        const size_t k = static_cast<size_t>(i) * NE_ + e;
        num += el_.poids[e] * x_[k] / eD_v_[k];
        den += el_.poids[e];
      }
    }
    double o = den > 0 ? 1.0 - num / den : 0.0;
    if (o < 0.0) o = 0.0;
    if (p[P_opt_fermeture] < 0.5) o = 1.0;  // ablation : vaisseaux toujours ouverts
    const double phiL = fv * (1.0 - rrv) * o;
    double phiT = 1.0 - rr_bois / std::max(1.0 - eps_c_[i], 1e-3);
    if (phiT < 0.0) phiT = 0.0;
    const double Dva = diffusivite_vapeur_air(T_[i], p);
    double lam_diff = PI2 * Dva * (phiL / (Lm_ * Lm_) + p[P_f_T] * phiT / (Wm_ * Wm_));
    double lam_W = 0.0;
    if (p[P_opt_diff_transv] > 0.5) {
      // vers les bords en travers du fil : même diffusion que dans l'épaisseur
      const double va = 1.0 - rr_bois * (1.0 + M_[i] * p[P_rho_s] / 1000.0) / std::max(1.0 - eps_c_[i], 0.05);
      double gL = PI2, gW = PI2;  // premier mode (temps longs)
      const double DW = diffusivite_transverse(M_[i], T_[i], va, p[P_rho_s], p, *tab_, Tiso);
      if (p[P_opt_courts] > 0.5) {
        // solution exacte de la plaque : M est l'humidité du milieu ; les bords secs ne comptent que dans le bilan d'eau
        const double m1 = M_[i] > 0.004 ? M_[i] - 0.004 : 0.0;
        const double pente = (rho_vapeur(M_[i] + 0.004, T_[i], *tab_, Tiso) - rho_vapeur(m1, T_[i], *tab_, Tiso)) /
                             (M_[i] + 0.004 - m1);
        double dFo = Dva * phiL * std::max(pente, 0.0) / rho0_ / (Lm_ * Lm_) * dt;
        gL = taux_coeur(FoL_[i], dFo);
        FoL_[i] += dFo;
        dFo = DW / (Wm_ * Wm_) * dt;
        gW = taux_coeur(FoW_[i], dFo);
        FoW_[i] += dFo;
      }
      lam_diff = gL * Dva * phiL / (Lm_ * Lm_);
      lam_W = rho0_ * gW / (Wm_ * Wm_) * DW;
    }
    const double lam_D = PI2 * p[P_K_L] * std::pow(o, p[P_n_ferm]) * P_ATM / (p[P_mu_g] * Lm_ * Lm_);
    double surf = 0.0;
    if (i == 0 && faces_air_bas) surf += h_m / h0_[i];
    if (i == N_ - 1 && faces_air_haut) surf += h_m / h0_[i];
    const double Cv = rho0_ * (1.0 + M_[i]) * chaleur_massique(T_[i], M_[i], p);
    const double Lat = p[P_f_latente] * chaleur_desorption_J_kg(T_[i], M_[i], p);
    const double beta = Lat * rho0_ / Cv;
    // F(ΔM) = ΔM − dt R(M − ΔM, T − β ΔM)/ρ0 : F' ≥ 1, racine entre 0 et −F(0) ; fausse position (Illinois)
    const double lam = lam_diff + surf, c_eau = dt / rho0_, Mi = M_[i], Ti = T_[i];
    auto bilan = [&](double d) {
      const double Tn = Ti - beta * d;
      const double rv = rho_vapeur(Mi - d, Tn, *tab_, Tiso);
      double R = lam * (rv - rv_inf) + lam_W * (Mi - d);
      const double ex = rv - rho_vapeur_patm(Tn);
      if (ex > 0.0) R += lam_D * ex;
      return d - c_eau * R;
    };
    const double f0 = bilan(0.0);
    double dm = -f0;
    if (std::fabs(f0) > 1e-15) {
      double xa = 0.0, fa = f0;
      double xb = -f0 < Mi ? -f0 : Mi;
      double fb = bilan(xb);
      int cote = 0;
      dm = xb;
      for (int it = 0; it < 80; ++it) {
        if (fb == fa || std::fabs(fb) < 1e-16) {
          dm = xb;
          break;
        }
        const double xc = xb - fb * (xb - xa) / (fb - fa);
        const double fc = bilan(xc);
        dm = xc;
        if (std::fabs(fc) < 1e-15 || std::fabs(xb - xa) < 1e-16) break;
        if (fc * fb < 0.0) {
          xa = xb;
          fa = fb;
          cote = 0;
        } else {
          if (cote == 1) fa *= 0.5;
          cote = 1;
        }
        xb = xc;
        fb = fc;
      }
    }
    if (dm > M_[i]) dm = M_[i];
    M_[i] -= dm;
    T_[i] -= beta * dm;
    dM_[i] = dm;
  }
  // humidité qui diffuse d'une couche à l'autre (même loi que pendant le conditionnement ; plateaux étanches)
  if (p[P_opt_diff_transv] > 0.5 && p[P_opt_migration] > 0.5) {
    for (int i = 0; i < N_; ++i) {
      const double va = 1.0 - rr_bois * (1.0 + M_[i] * p[P_rho_s] / 1000.0) / std::max(1.0 - eps_c_[i], 0.05);
      msec_[i] = rho0_ * h0_[i];
      hc_[i] = h0_[i] * std::max(1.0 - eps_c_[i], 0.05);
      kD_[i] = p[P_f_rad] * (diffusivite_transverse(M_[i], T_[i], va, p[P_rho_s], p, *tab_, Tiso) * rho0_ /
                             std::max(1.0 - eps_c_[i], 0.05));
    }
    conduction_implicite(M_, msec_, hc_, kD_, dt_, 2, 0.0, 0.0, 2, 0.0, 0.0);
  }
  for (int i = 0; i < N_; ++i) esh_[i] = p[P_a_retrait] * (M_init_[i] - M_[i]);
}

double Simulation::M_moyenne(int i) const {
  return M_[i] * (p_[P_opt_courts] > 0.5 ? part_bord(FoL_[i]) * part_bord(FoW_[i]) : 1.0);
}

void Simulation::bloc_chaleur() {
  const double* p = p_.data();
  for (int i = 0; i < N_; ++i) {
    Cap_[i] = rho0_ * h0_[i] * (1.0 + M_[i]) * chaleur_massique(T_[i], M_[i], p);
    hc_[i] = h0_[i] * (1.0 - eps_c_[i]);
    kc_[i] = conductivite(rho0_ / std::max(1.0 - eps_c_[i], 0.05), M_[i], p);
  }
  if (ty_ == POSE)
    conduction_implicite(T_, Cap_, hc_, kc_, dt_, 0, T_plateau_, 0.0, 1, T_air_enc_, h_air_enc_);
  else if (ty_ == SORTIE)
    conduction_implicite(T_, Cap_, hc_, kc_, dt_, 1, T_amb_, h_amb_, 1, T_amb_, h_amb_);
  else
    conduction_implicite(T_, Cap_, hc_, kc_, dt_, 0, T_plateau_, 0.0, 0, T_plateau_, 0.0);
}

void Simulation::bloc_proprietes() {
  const double* p = p_.data();
  etat_couches(dt_);
  if (p[P_opt_mecano] > 0.5 && sig_ > 0.0) {
    for (int i = 0; i < N_; ++i)
      for (int e = 0; e < NE_; ++e)
        ems_[static_cast<size_t>(i) * NE_ + e] += p[P_mu] * sig_ / Estar_v_[e] * std::fabs(dM_[i]);
  }
}

void Simulation::bloc_mecanique() {
  const auto& s = seg_[js_];
  const double sig_old = sig_;
  if (ty_ == POSE || ty_ == SORTIE) {
    sig_ = 0.0;
    ub_ = reponse(0.0, x_new_, eps_new_, nullptr);
  } else if (ty_ == FORCE) {
    sig_ = s[1] / A_mm2_;
    ub_ = reponse(sig_, x_new_, eps_new_, nullptr);
    u_ = k_N_mm_ > 0 ? ub_ + s[1] / k_N_mm_ : ub_;
  } else {
    if (ty_ == CHARGE) u_ += s[2] * dt_;
    else if (ty_ == REMONTEE) u_ -= s[1] * dt_;
    const double cm = k_N_mm_ > 0 ? A_mm2_ / k_N_mm_ : 0.0;
    const double g0 = reponse(0.0, x_new_, eps_new_, nullptr);
    if (g0 >= u_) {
      sig_ = 0.0;
      ub_ = g0;
    } else {
      double lo = 0.0, hi = -1.0;
      double sg = sig_old + dsig_prec_ > 0 ? sig_old + dsig_prec_ : (sig_old > 0 ? sig_old : 0.1);
      for (int it = 0; it < 100; ++it) {
        double dtot = 0.0;
        const double tot = reponse(sg, x_new_, eps_new_, &dtot);
        ++chronos_.n_newton;
        const double G = tot + sg * cm - u_;
        if (G > 0.0) hi = sg;
        else lo = sg;
        if (std::fabs(G) < 1e-7) break;
        double sn = sg - G / (dtot + cm);
        if (hi < 0.0) {
          if (sn <= lo) sn = 2.0 * sg + 0.1;
        } else if (sn <= lo || sn >= hi) {
          sn = 0.5 * (lo + hi);
        }
        sg = sn;
      }
      sig_ = sg;
      ub_ = reponse(sig_, x_new_, eps_new_, nullptr);
    }
  }
  dsig_prec_ = ty_ == ty_prec_ ? sig_ - sig_old : 0.0;
  ty_prec_ = ty_;
  const double* p = p_.data();
  if (p[P_opt_visco_mem] > 0.5) {
    for (int i = 0; i < N_; ++i) {
      const double df = flex_new_[i] - flex_[i];
      flex_[i] = flex_new_[i];
      const double uL = dt_ / tau_mobilite_s(T_[i], T_[i] - tg_lignine_C(M_[i], p), p);
      const double uH = dt_ / tau_mobilite_s(T_[i], T_[i] - tg_hemicelluloses_C(M_[i], p), p);
      if (df >= 0.0) {
        defl_[i] += df;
        dvL_[i] = dvL_[i] * std::exp(-std::min(uL, 700.0)) + df * retention(uL);
        dvH_[i] = dvH_[i] * std::exp(-std::min(uH, 700.0)) + df * retention(uH);
        dflex_[i] = df;
      } else {  // les parois se redressent
        const double f = defl_[i] > -df ? 1.0 + df / defl_[i] : 0.0;
        defl_[i] *= f;
        dvL_[i] *= f * std::exp(-std::min(uL, 700.0));
        dvH_[i] *= f * std::exp(-std::min(uH, 700.0));
        dflex_[i] = 0.0;
      }
    }
  }
}

void Simulation::bloc_memoire() {
  const double* p = p_.data();
  double dmode_av[3];
  for (int i = 0; i < N_; ++i) {
    double kf = 0.0;
    if (fixation_) {
      const double aw = activite(M_[i], T_[i], *tab_, p[P_T_iso_max]);
      kf = 1.0 / tau_fixation_s(T_[i], aw, p);
      if (p[P_R_reseau] > 0.0) kf += 1.0 / (p[P_R_reseau] * taur_[i]);
    }
    for (int e = 0; e < NE_; ++e) {
      const size_t k = static_cast<size_t>(i) * NE_ + e;
      double* dm = &dmode_[k * 3];
      const double D = x_new_[k] - x_[k];
      const double psi = part_elastique(x_[k], sc_[k], psic_[k], eD_[k], p);
      const double c = D > 0.0 ? psi : 1.0;
      const double dtot0 = dm[0] + dm[1] + dm[2];
      double ds = dsto_[k] + c * D;
      if (ds < 0.0) ds = 0.0;
      for (int q = 0; q < 3; ++q) {
        double dq;
        if (D > 0.0) dq = dm[q] + c * D * w_mode_[q];
        else if (dtot0 > 1e-15) dq = dm[q] * (1.0 + D / dtot0);
        else dq = 0.0;
        dmode_av[q] = dq > 0.0 ? dq : 0.0;
        dq *= std::exp(-dt_ * kf * m_mode_[q]);
        if (dq < 0.0) dq = 0.0;
        dm[q] = dq;
      }
      double d = dm[0] + dm[1] + dm[2];
      if (fixe_sechage_ && dM_[i] != 0.0 && ds > 1e-12 && d > 0.0) {
        const double sd = contact(x_new_[k], sc_[k], eD_[k], p).a;
        const double kn = p[P_opt_collage_total] > 0.5 ? p[P_opt_contacts_elastiques] : 1.0;
        const double sB = (kn * psic_[k] * sc_[k] + p[P_opt_contacts_elastiques] * sd) * d / ds;
        const double red = p[P_mu] * sB / Estar_v_[e] * std::fabs(dM_[i]);
        const double f = red < d ? 1.0 - red / d : 0.0;
        for (int q = 0; q < 3; ++q) dm[q] *= f;
        d *= f;
      }
      if (d > ds) {
        for (int q = 0; q < 3; ++q) dm[q] *= ds / d;
        d = ds;
      }
      if (p[P_opt_ct_memoire] > 0.5 && ds > 1e-12 && sig_ > 0.0) {
        double dav = 0.0;
        for (int q = 0; q < 3; ++q) dav += dmode_av[q];
        const double fa = dav < ds ? dav / ds : 1.0;
        const double fb = d < ds ? d / ds : 1.0;
        if (fb < fa) {
          const double gx = x_new_[k] < eD_[k] ? x_new_[k] / eD_[k] : 1.0;
          cperm_[k] += p[P_lam_ct] * gx * std::log(1.0 + sig_ / p[P_sig0_ct]) * (fa - fb);
        }
      }
      dmem_[k] = d;
      dsto_[k] = ds;
      x_[k] = x_new_[k];
    }
    eps_c_[i] = eps_new_[i];
  }
  // enregistrement
  if (static_cast<long>(r_.t.size()) < n_max_) {
    r_.t.push_back(t_);
    r_.course_mm.push_back(u_);
    r_.course_bois_mm.push_back(ub_);
    r_.sigma_MPa.push_back(sig_);
    r_.iseg.push_back(js_);
    r_.T.insert(r_.T.end(), T_.begin(), T_.end());
    r_.M.insert(r_.M.end(), M_.begin(), M_.end());
    if (complet_) {
      r_.eps.insert(r_.eps.end(), eps_c_.begin(), eps_c_.end());
      for (int i = 0; i < N_; ++i) {
        double a1 = 0.0, a2 = 0.0;
        for (int e = 0; e < NE_; ++e) {
          const size_t k = static_cast<size_t>(i) * NE_ + e;
          a1 += el_.poids[e] * dmem_[k];
          a2 += el_.poids[e] * x_[k];
        }
        r_.memoire.push_back(a1);
        r_.ecrasement.push_back(a2);
      }
    }
  }
  if (ty_ == REMONTEE && (sig_ * A_mm2_ <= seg_[js_][2] || sig_ <= 0.0)) fini_seg_ = true;
  if (n_pas_seg_ > 200000) fini_seg_ = true;
  ++chronos_.n_pas;
}

int Simulation::sous_calcul() {
  if (fini_) return -1;
  const int b = bloc_;
  const double t0 = maintenant();
  switch (b) {
    case PAS_DE_TEMPS:
      bloc_pas_de_temps();
      break;
    case EAU:
      bloc_eau();
      bloc_ = CHALEUR;
      break;
    case CHALEUR:
      bloc_chaleur();
      bloc_ = PROPRIETES;
      break;
    case PROPRIETES:
      bloc_proprietes();
      bloc_ = MECANIQUE;
      break;
    case MECANIQUE:
      bloc_mecanique();
      bloc_ = MEMOIRE;
      break;
    case MEMOIRE:
      bloc_memoire();
      bloc_ = PAS_DE_TEMPS;
      if (fini_seg_) fin_segment();
      break;
    default: break;
  }
  chronos_.secondes[b] += maintenant() - t0;
  return b;
}

bool Simulation::pas() {
  if (fini_) return false;
  do {
    sous_calcul();
  } while (!fini_ && bloc_ != PAS_DE_TEMPS);
  return true;
}

void Simulation::simuler(const std::atomic<bool>* annuler) {
  long k = 0;
  while (!fini_) {
    pas();
    if (annuler && (++k & 63) == 0 && annuler->load()) throw std::runtime_error("calcul annulé");
  }
}

double Simulation::progression() const {
  if (fini_) return 1.0;
  return std::min(1.0, t_ / duree_prevue_);
}

Etat Simulation::etat() const {
  const double* p = p_.data();
  Etat s;
  s.t = t_;
  s.dt = dt_;
  s.u = u_;
  s.ub = ub_;
  s.sigma = sig_;
  s.segment = js_;
  s.type_segment = fini_ ? (seg_.empty() ? 0 : static_cast<int>(seg_.back()[0])) : ty_;
  s.n_pas = static_cast<int>(chronos_.n_pas);
  s.fini = fini_;
  s.bloc_suivant = bloc_;
  s.z_mm = r_.z0_mm;
  s.h0_mm = h0mm_;
  const size_t NN = static_cast<size_t>(N_);
  auto taille = [&](std::vector<double>& v) { v.assign(NN, 0.0); };
  for (auto* v : {&s.h_mm, &s.TgL, &s.TgH, &s.TsL, &s.TsH, &s.tau, &s.Ew, &s.Ew_el, &s.EN, &s.sys, &s.aw, &s.tau_fix,
                  &s.s_c, &s.psi_c, &s.eD, &s.E0, &s.sv, &s.x, &s.memoire, &s.memoire_stockee, &s.mecanosorption,
                  &s.rho, &s.M_moyenne, &s.retrait})
    taille(*v);
  s.T = T_;
  s.M = M_;
  s.eps = eps_c_;
  s.dM = dM_;
  const double EN = module_paroi_caoutchouc(p);
  const double Ev = module_paroi_vitreux_ref(p);
  for (int i = 0; i < N_; ++i) {
    s.h_mm[i] = h0mm_[i] * (1.0 - eps_c_[i]);
    s.TgL[i] = tg_lignine_C(M_[i], p);
    s.TgH[i] = tg_hemicelluloses_C(M_[i], p);
    s.TsL[i] = T_[i] - s.TgL[i];
    s.TsH[i] = T_[i] - s.TgH[i];
    s.tau[i] = taur_[i];
    s.Ew[i] = p[P_opt_visco_mem] > 0.5 ? Ew_[i] : module_paroi(s.TsL[i], s.TsH[i], T_[i], p[P_t_eff], p);
    s.M_moyenne[i] = M_moyenne(i);
    s.retrait[i] = esh_[i];
    s.Ew_el[i] = module_paroi(s.TsL[i], s.TsH[i], T_[i], p[P_t_el], p);
    s.EN[i] = EN < s.Ew[i] ? EN : s.Ew[i];
    s.sys[i] = p[P_opt_seuil_eyring] > 0.5 ? seuil_eyring(s.Ew[i], s.EN[i], Ev, T_[i], p)
                                           : seuil_paroi(s.TsL[i], s.TsH[i], p);
    s.aw[i] = activite(M_[i], T_[i], *tab_, p[P_T_iso_max]);
    s.tau_fix[i] = tau_fixation_s(T_[i], s.aw[i], p);
    s.rho[i] = rho0_ / std::max(1.0 - eps_c_[i], 0.05);
    for (int e = 0; e < NE_; ++e) {
      const size_t k = static_cast<size_t>(i) * NE_ + e;
      const double w = el_.poids[e];
      s.s_c[i] += w * sc_[k];
      s.psi_c[i] += w * psic_[k];
      s.eD[i] += w * eD_[k];
      s.E0[i] += w * E0_[k];
      s.sv[i] += w * sv_[k];
      s.x[i] += w * x_[k];
      s.memoire[i] += w * dmem_[k];
      s.memoire_stockee[i] += w * dsto_[k];
      s.mecanosorption[i] += w * ems_[k];
    }
  }
  return s;
}

Resultat Simulation::resultat() const { return r_; }

Resultat simuler(const Modele& m, const Essai& e, const std::vector<Segment>& segments, int n_couches,
                 double dt_charge, bool enregistrement_complet) {
  Simulation s(m, e, segments, n_couches, dt_charge, enregistrement_complet);
  s.simuler();
  return s.resultat();
}

// ---------------------------------------------------------------------------------------------------------------
// Resultat

std::vector<int> Resultat::indices(int type) const {
  std::vector<int> out;
  for (size_t j = 0; j < types.size(); ++j)
    if (types[j] == type) out.push_back(static_cast<int>(j));
  return out;
}

bool Resultat::a_segment(int type) const { return !indices(type).empty(); }

namespace {
bool dans(int v, const std::vector<int>& l) { return std::find(l.begin(), l.end(), v) != l.end(); }
}  // namespace

void Resultat::charge(std::vector<double>& eps_out, std::vector<double>& sig_out) const {
  const auto js = indices(CHARGE);
  eps_out.clear();
  sig_out.clear();
  for (size_t k = 0; k < t.size(); ++k)
    if (dans(iseg[k], js)) {
      eps_out.push_back((course_bois_mm[k] - u_contact_mm) / e0_mm);  // depuis le contact, comme la mesure
      sig_out.push_back(sigma_MPa[k]);
    }
}

void Resultat::maintien(std::vector<double>& t_out, std::vector<double>& sig_out) const {
  const auto js = indices(MAINTIEN);
  const auto jcs = indices(CHARGE);
  if (jcs.empty()) throw std::logic_error("pas de charge dans le protocole");
  const int jc = jcs.back();
  const double t0 = fin_scal[jc][0];
  t_out.assign(1, 0.0);
  sig_out.assign(1, fin_scal[jc][3]);
  for (size_t k = 0; k < t.size(); ++k)
    if (dans(iseg[k], js)) {
      t_out.push_back(t[k] - t0);
      sig_out.push_back(sigma_MPa[k]);
    }
}

double Resultat::epaisseur_apres_mm() const {
  const auto js = indices(SORTIE);
  if (js.empty()) throw std::logic_error("pas de sortie dans le protocole");
  return e0_mm - fin_scal[js.back()][2];
}

Resultat::Ouverture Resultat::ouverture(double aire_mm2) const {
  const auto jms = indices(MAINTIEN), jrs = indices(REMONTEE), jfs = indices(FORCE), jcs = indices(CHARGE);
  if (jms.empty() || jrs.empty() || jcs.empty()) throw std::logic_error("protocole sans ouverture");
  const int jm = jms.back(), jr = jrs.back();
  int jf = -1;
  for (int j : jfs)
    if (j > jr) {
      jf = j;
      break;
    }
  if (jf < 0) throw std::logic_error("protocole sans suivi à force imposée");
  Ouverture o;
  const double ub_ouv = fin_scal[jm][2];
  const double ub_suivi = fin_scal[jr][2];
  o.instantane_mm = ub_ouv - ub_suivi;
  o.differe_mm = ub_suivi - fin_scal[jf][2];
  o.rem_d.push_back(0.0);
  o.rem_F.push_back(fin_scal[jm][3] * aire_mm2);
  o.suivi_t.push_back(0.0);
  o.suivi_delta.push_back(0.0);
  for (size_t k = 0; k < t.size(); ++k) {
    if (dans(iseg[k], jrs)) {
      o.rem_d.push_back(ub_ouv - course_bois_mm[k]);
      o.rem_F.push_back(sigma_MPa[k] * aire_mm2);
    }
    if (iseg[k] == jf) {
      o.suivi_t.push_back(t[k] - fin_scal[jr][0]);
      o.suivi_delta.push_back(ub_suivi - course_bois_mm[k]);
    }
  }
  o.e_apres_mm = a_segment(SORTIE) ? epaisseur_apres_mm() : std::nan("");
  o.e_min_mm = e0_mm - ub_ouv;
  o.r_ouv = fin_scal[jm][3] / std::max(fin_scal[jcs.back()][3], 1e-9);
  return o;
}

}  // namespace densif6
