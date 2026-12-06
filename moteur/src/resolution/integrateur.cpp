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
  for (avancer_phase(); !termine(); avancer_phase()) pas();
}

void Simulation::pas() {
  avancer_phase();
  if (termine()) return;
  const Phase& f = phases_[i_phase_];
  const std::size_t n = o_.n_couches;
  const std::vector<double>& h0 = plaque_.h0_mm;
  double dt = f.nom != "maintien" ? o_.dt_s : std::min(o_.dt_s * (1.0 + (t_ - f.t_debut_s) / 2.0), o_.dt_maintien_max_s);
  dt = std::min(dt, f.t_fin_s() - t_);
  t_ += dt;
  const double u = f.course(t_);
  if (f.nom == "charge" || f.nom == "maintien") {
    auto t0 = Horloge::now();
    std::vector<double> T_meca = plaque_.T_C, M_meca = plaque_.M;
    if (o_.mode_moyenne) {
      double sw = 0.0, sT = 0.0, sM = 0.0;
      for (std::size_t i = 0; i < n; ++i) {
        sT += plaque_.T_C[i] * h0[i];
        sM += plaque_.M[i] * h0[i];
        sw += h0[i];
      }
      T_meca.assign(n, sT / sw);
      M_meca.assign(n, sM / sw);
    }
    mecanique::EtatsCouches et = mecanique::etats_couches(T_meca, M_meca, rr_, p_, h0, M_gonfl_);
    chronos_.secondes[Chronos::modules] += ecoule(t0);
    t0 = Horloge::now();
    double s = 0.0;
    if (o_.visqueux) {
      if (o_.biot > 0) {
        et.p_pores.resize(n);
        for (std::size_t i = 0; i < n; ++i)
          et.p_pores[i] = hydrique::pression_pores_MPa(T_meca[i], M_meca[i], eps_[i], eD_pores_, o_.biot);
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
  for (std::size_t i = 0; i < n; ++i) plaque_.h_mm[i] = h0[i] * (1.0 - eps_[i]);
  if (o_.expansion_laterale != 0.0 && f.nom == "charge")
    fA_ = 1.0 + o_.expansion_laterale * produit(h0, eps_) / piece_.e0_mm;
  auto t0 = Horloge::now();
  thermique::pas_implicite(plaque_, f.bas, f.haut, dt, &p_);
  chronos_.secondes[Chronos::thermique] += ecoule(t0);
  if (o_.sechage) {  // la vapeur s'échappe par les lumens encore ouverts de chaque couche
    t0 = Horloge::now();
    const std::vector<double> M_av = plaque_.M;
    std::vector<double> tau(n);
    const double eD = 1.0 - p_.alpha_densification * rr_;
    for (std::size_t i = 0; i < n; ++i) tau[i] = tau_v_ / hydrique::facteur_porosite(eps_[i], eD);
    hydrique::secher(plaque_, p_, dt, tau);
    if (o_.visqueux)
      for (std::size_t i = 0; i < n; ++i) {
        dM_prec_[i] = std::fabs(plaque_.M[i] - M_av[i]);
        dM_signe_[i] = M_av[i] - plaque_.M[i];
      }
    chronos_.secondes[Chronos::sechage] += ecoule(t0);
  }
  ++chronos_.pas;
}

}  // namespace densif::resolution
