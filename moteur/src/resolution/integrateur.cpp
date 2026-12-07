#include "densif/resolution/integrateur.hpp"

#include <algorithm>
#include <chrono>
#include <cmath>
#include <stdexcept>

#include "densif/hydrique/sechage.hpp"
#include "densif/materiau/solide_cellulaire.hpp"
#include "densif/mecanique/couches_serie.hpp"
#include "densif/mecanique/viscosite.hpp"

namespace densif::resolution {
namespace {

using Horloge = std::chrono::steady_clock;

double ecoule(Horloge::time_point t0) {
  return std::chrono::duration<double>(Horloge::now() - t0).count();
}

double produit(const std::vector<double>& a, const std::vector<double>& b) {
  double s = 0.0;
  for (std::size_t i = 0; i < a.size(); ++i) s += a[i] * b[i];
  return s;
}

}  // namespace

Simulation::Simulation(const Piece& piece, std::vector<Phase> phases, const materiau::Parametres& p,
                       const OptionsIntegrateur& o)
    : piece_(piece), phases_(std::move(phases)), p_(p), o_(o) {
  if (phases_.empty()) throw std::invalid_argument("Simulation : aucune phase");
  const std::size_t n = o_.n_couches;
  rr_ = piece_.rho0 / p_.rho_paroi;
  plaque_ = thermique::Plaque::uniforme(piece_.e0_mm, piece_.rho0, piece_.M0_pct, piece_.T_initiale_C, n);
  A_ = piece_.aire0_mm2();
  if (o_.sechage) tau_v_ = hydrique::temps_echappement_s(piece_.W0_mm, piece_.L0_mm, p_.diffusivite_vapeur_m2_s);
  eD_pores_ = 1.0 - p_.alpha_densification * rr_;
  if (o_.E_ms_vitreux) E_ms_ = materiau::module_elastique(p_.en_place.Es_v_MPa, rr_, p_);
  eps_.assign(n, 0.0);
  ps_.assign(n, 0.0);
  sw_.assign(n, 0.0);
  s_fix_.assign(n, 0.0);
  pp_prec_.assign(n, 0.0);
  dM_prec_.assign(n, 0.0);
  dM_signe_.assign(n, 0.0);
  if (o_.gonflement_initial) M_gonfl_ = plaque_.M;
  t_ = phases_[0].t_debut_s;
}

const std::string& Simulation::phase() const {
  static const std::string fin = "fin";
  return termine() ? fin : phases_[i_phase_].nom;
}

std::vector<double> Simulation::z0_mm() const {
  std::vector<double> z(plaque_.h0_mm.size());
  double c = 0.0;
  for (std::size_t i = 0; i < z.size(); ++i) {
    c += plaque_.h0_mm[i];
    z[i] = c - 0.5 * plaque_.h0_mm[i];
  }
  return z;
}

void Simulation::avancer_phase() {
  while (i_phase_ < phases_.size() && !(t_ < phases_[i_phase_].t_fin_s() - 1e-9)) ++i_phase_;
}

void Simulation::simuler() {
  if (bloc_ != Etape::debut) pas();  // termine le pas commencé
  for (avancer_phase(); !termine(); avancer_phase()) pas();
}

Simulation::Etape Simulation::commencer_pas() {
  avancer_phase();
  if (termine()) return Etape::debut;
  const Phase& f = phases_[i_phase_];
  double dt = f.nom != "maintien" ? o_.dt_s : std::min(o_.dt_s * (1.0 + (t_ - f.t_debut_s) / 2.0), o_.dt_maintien_max_s);
  dt = std::min(dt, f.t_fin_s() - t_);
  t_ += dt;
  dt_ = dt;
  u_ = f.course(t_);
  return (f.nom == "charge" || f.nom == "maintien") ? Etape::modules : Etape::thermique;
}

Simulation::Etape Simulation::apres(Etape e) const {
  switch (e) {
    case Etape::modules: return Etape::mecanique;
    case Etape::mecanique: return Etape::thermique;
    case Etape::thermique: return o_.sechage ? Etape::sechage : Etape::debut;
    default: return Etape::debut;
  }
}

void Simulation::bloc_modules() {
  const std::size_t n = o_.n_couches;
  const std::vector<double>& h0 = plaque_.h0_mm;
  auto t0 = Horloge::now();
  T_meca_ = plaque_.T_C;
  M_meca_ = plaque_.M;
  if (o_.mode_moyenne) {
    double sw = 0.0, sT = 0.0, sM = 0.0;
    for (std::size_t i = 0; i < n; ++i) {
      sT += plaque_.T_C[i] * h0[i];
      sM += plaque_.M[i] * h0[i];
      sw += h0[i];
    }
    T_meca_.assign(n, sT / sw);
    M_meca_.assign(n, sM / sw);
  }
  et_ = mecanique::etats_couches(T_meca_, M_meca_, rr_, p_, h0, M_gonfl_);
  chronos_.secondes[Chronos::modules] += ecoule(t0);
}

void Simulation::bloc_mecanique() {
  const Phase& f = phases_[i_phase_];
  const std::size_t n = o_.n_couches;
  const std::vector<double>& h0 = plaque_.h0_mm;
  const double dt = dt_, u = u_;
  mecanique::EtatsCouches& et = et_;
  auto t0 = Horloge::now();
  double s = 0.0;
  if (o_.visqueux) {
    if (o_.biot > 0) {
      et.p_pores.resize(n);
      for (std::size_t i = 0; i < n; ++i)
        et.p_pores[i] = hydrique::pression_pores_MPa(T_meca_[i], M_meca_[i], eps_[i], eD_pores_, o_.biot);
      et.p_pores_prec = pp_prec_;
      pp_prec_ = et.p_pores;
    }
    if (o_.retrait_par_pct > 0) {
      et.d_libre.resize(n);
      for (std::size_t i = 0; i < n; ++i) et.d_libre[i] = o_.retrait_par_pct * dM_signe_[i];
    }
    if (o_.mecanosorption > 0 && s_prec_ > 0) {
      et.d_ms.resize(n);
      for (std::size_t i = 0; i < n; ++i)
        et.d_ms[i] = o_.mecanosorption * s_prec_ / (E_ms_ != 0.0 ? E_ms_ : std::max(et.E[i], 1e-6)) * dM_prec_[i] / 100.0;
    }
    mecanique::ResultatPas r;
    if (o_.deux_branches) {
      r = mecanique::pas_deux_branches(u, h0, eps_, ps_, sw_, et, A_ * fA_, o_.k_N_mm, dt, o_.C_visc, q_,
                                       mecanique::EPS_REF_PAR_S, 60, 1e-10, s_fix_);
      sw_ = r.sw;
      if (o_.temps_fixation_s > 0) s_fix_ = mecanique::fixation(r.eps, s_fix_, et, dt, o_.temps_fixation_s);
    } else {
      r = mecanique::pas(u, h0, eps_, ps_, s_prec_, et, A_ * fA_, o_.k_N_mm, dt, o_.C_visc, q_);
    }
    s = r.sigma;
    ps_ = std::move(r.ep);
    eps_ = std::move(r.eps);
    q_ = std::move(r.q);
    chronos_.iterations_newton += r.iterations;
    s_prec_ = s;
  } else {
    auto r = mecanique::contrainte_pour_course(u, h0, et, A_ * fA_, o_.k_N_mm);
    s = r.first;
    eps_ = std::move(r.second);
    s_prec_ = s;
  }
  chronos_.secondes[Chronos::mecanique] += ecoule(t0);
  if (f.nom == "charge") {
    res_.t_s.push_back(t_);
    res_.course_mm.push_back(u);
    res_.course_bois_mm.push_back(produit(h0, eps_));
    res_.sigma_MPa.push_back(s * fA_);
    res_.eps_couches.push_back(eps_);
    res_.T_couches.push_back(plaque_.T_C);
    res_.M_couches.push_back(plaque_.M);
  } else {
    res_.t_maintien_s.push_back(t_ - f.t_debut_s);
    res_.sigma_maintien_MPa.push_back(s * fA_);
  }
}

void Simulation::bloc_thermique() {
  const Phase& f = phases_[i_phase_];
  const std::size_t n = o_.n_couches;
  const std::vector<double>& h0 = plaque_.h0_mm;
  for (std::size_t i = 0; i < n; ++i) plaque_.h_mm[i] = h0[i] * (1.0 - eps_[i]);
  if (o_.expansion_laterale != 0.0 && f.nom == "charge")
    fA_ = 1.0 + o_.expansion_laterale * produit(h0, eps_) / piece_.e0_mm;
  auto t0 = Horloge::now();
  thermique::pas_implicite(plaque_, f.bas, f.haut, dt_, &p_);
  chronos_.secondes[Chronos::thermique] += ecoule(t0);
}

std::vector<double> Simulation::pores_ouverts() const {
  const double eD = 1.0 - p_.alpha_densification * rr_;
  std::vector<double> f(eps_.size());
  for (std::size_t i = 0; i < eps_.size(); ++i) f[i] = hydrique::facteur_porosite(eps_[i], eD);
  return f;
}

void Simulation::bloc_sechage() {  // la vapeur s'échappe par les lumens encore ouverts de chaque couche
  const std::size_t n = o_.n_couches;
  auto t0 = Horloge::now();
  const std::vector<double> M_av = plaque_.M;
  std::vector<double> tau(n);
  const double eD = 1.0 - p_.alpha_densification * rr_;
  for (std::size_t i = 0; i < n; ++i) tau[i] = tau_v_ / hydrique::facteur_porosite(eps_[i], eD);
  hydrique::secher(plaque_, p_, dt_, tau);
  if (o_.visqueux)
    for (std::size_t i = 0; i < n; ++i) {
      dM_prec_[i] = std::fabs(plaque_.M[i] - M_av[i]);
      dM_signe_[i] = M_av[i] - plaque_.M[i];
    }
  chronos_.secondes[Chronos::sechage] += ecoule(t0);
}

namespace {
const char* nom_etape(int e) {
  static const char* noms[] = {"", "modules", "mecanique", "thermique", "sechage"};
  return noms[e];
}
}  // namespace

std::string Simulation::prochain_bloc() const {
  if (bloc_ != Etape::debut) return nom_etape(static_cast<int>(bloc_));
  // sans pas commencé : premier bloc du prochain pas (sans modifier l'état)
  std::size_t i = i_phase_;
  while (i < phases_.size() && !(t_ < phases_[i].t_fin_s() - 1e-9)) ++i;
  if (i >= phases_.size()) return "";
  return (phases_[i].nom == "charge" || phases_[i].nom == "maintien") ? "modules" : "thermique";
}

std::string Simulation::sous_calcul() {
  if (bloc_ == Etape::debut) {
    bloc_ = commencer_pas();
    if (bloc_ == Etape::debut) return "";
  }
  const Etape e = bloc_;
  switch (e) {
    case Etape::modules: bloc_modules(); break;
    case Etape::mecanique: bloc_mecanique(); break;
    case Etape::thermique: bloc_thermique(); break;
    case Etape::sechage: bloc_sechage(); break;
    default: break;
  }
  bloc_ = apres(e);
  if (bloc_ == Etape::debut) ++chronos_.pas;
  return nom_etape(static_cast<int>(e));
}

void Simulation::pas() {
  if (bloc_ == Etape::debut && (avancer_phase(), termine())) return;
  do {
    sous_calcul();
  } while (bloc_ != Etape::debut);
}

void Simulation::ouvrir(const ConstantesOuverture& k) {
  if (!o_.visqueux) return;
  const std::size_t n = o_.n_couches;
  const std::vector<double>& h0 = plaque_.h0_mm;
  if (!o_.deux_branches) {  // E11 : décharge couche par couche, depuis l'état des couches à l'ouverture
    if (res_.sigma_MPa.empty()) return;
    const double s_max = res_.sigma_MPa.back();
    const double s_ouv = res_.sigma_maintien_MPa.empty() ? s_max : res_.sigma_maintien_MPa.back();
    ouv_couches_ = resolution::ouverture_couches(piece_.rho0, A_, h0, eps_, plaque_.M, s_max, s_ouv, k);
    ouverture_couches_ok_ = true;
    return;
  }
  // E5 : remontée à course imposée, suivi à faible force, sortie à l'air ambiant (deux branches, fixation)
  const Phase* charge = nullptr;
  for (const auto& f : phases_)
    if (f.nom == "charge") charge = &f;
  if (!charge) return;
  const thermique::ConditionLimite contact = charge->bas;
  const thermique::ConditionLimite air = thermique::ConditionLimite::convection(k.T_ambiante_C, k.h_air_ambiant_W_m2K);
  const double v = piece_.v_mm_min / 60.0, dt = o_.dt_s, A = A_;
  const double souple = o_.k_N_mm > 0 ? A / o_.k_N_mm : 0.0;
  double u = produit(h0, eps_) + s_prec_ * souple;
  const double eD = 1.0 - p_.alpha_densification * rr_;
  auto etat = [&]() { return mecanique::etats_couches(plaque_.T_C, plaque_.M, rr_, p_, h0, M_gonfl_); };
  auto thermique_pas = [&](double pas, const thermique::ConditionLimite& b, const thermique::ConditionLimite& h) {
    for (std::size_t i = 0; i < n; ++i) plaque_.h_mm[i] = h0[i] * (1.0 - eps_[i]);
    thermique::pas_implicite(plaque_, b, h, pas, &p_);
    if (o_.sechage) {
      std::vector<double> tau(n);
      for (std::size_t i = 0; i < n; ++i) tau[i] = tau_v_ / hydrique::facteur_porosite(eps_[i], eD);
      hydrique::secher(plaque_, p_, pas, tau);
    }
  };
  auto fix = [&](const mecanique::EtatsCouches& et, double pas) {
    if (o_.temps_fixation_s > 0) s_fix_ = mecanique::fixation(eps_, s_fix_, et, pas, o_.temps_fixation_s);
  };
  auto avancer = [&](double sig, const mecanique::EtatsCouches& et, double pas) {
    auto r = mecanique::pas_force_deux(sig, eps_, ps_, sw_, s_fix_, et, pas, o_.C_visc);
    ps_ = std::move(r.ep);
    eps_ = std::move(r.eps);
    sw_ = std::move(r.sw);
  };
  OuvertureDeux& o = ouv_deux_;
  double s = s_prec_;
  while (s * A > k.F_suivi_N && u > 0) {  // 1. remontée à course imposée
    u -= v * dt;
    const auto et = etat();
    double lo = 0.0, hi = s;
    for (int j = 0; j < 40; ++j) {
      const double m = 0.5 * (lo + hi);
      const auto r = mecanique::pas_force_deux(m, eps_, ps_, sw_, s_fix_, et, dt, o_.C_visc);
      if (produit(h0, r.eps) + m * souple > u)
        hi = m;
      else
        lo = m;
    }
    s = 0.5 * (lo + hi);
    avancer(s, et, dt);
    fix(et, dt);
    o.course_bois_mm.push_back(produit(h0, eps_));
    o.force_N.push_back(s * A);
    thermique_pas(dt, contact, contact);
  }
  auto epaisseur = [&]() {
    double e = 0.0;
    for (std::size_t i = 0; i < n; ++i) e += h0[i] * (1.0 - eps_[i]);
    return e;
  };
  s = k.F_suivi_N / A;
  double tt = 0.0, pas = dt;
  while (tt < k.t_suivi_s - 1e-9) {  // 2. suivi à faible force
    pas = std::min({pas * 1.2, 1.0, k.t_suivi_s - tt});
    tt += pas;
    const auto et = etat();
    avancer(s, et, pas);
    fix(et, pas);
    o.t_suivi_s.push_back(tt);
    o.epaisseur_suivi_mm.push_back(epaisseur());
    thermique_pas(pas, contact, contact);
  }
  tt = 0.0;
  while (tt < k.t_sortie_s - 1e-9) {  // 3. sortie libre à l'air ambiant
    pas = std::min(0.5, k.t_sortie_s - tt);
    tt += pas;
    const auto et = etat();
    avancer(0.0, et, pas);
    fix(et, pas);
    thermique_pas(pas, air, air);
  }
  o.epaisseur_finale_mm = epaisseur();
  o.eps_p_final = ps_;
  ouverture_deux_ok_ = true;
}

}  // namespace densif::resolution
