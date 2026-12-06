#include "densif/resolution/cycles.hpp"

#include <algorithm>
#include <cmath>
#include <numeric>
#include <stdexcept>
#include <string>

#include "densif/hydrique/sechage.hpp"
#include "densif/materiau/solide_cellulaire.hpp"
#include "densif/mecanique/viscosite.hpp"

namespace densif::resolution {
namespace {

using Vec = std::vector<double>;
using Type = Segment::Type;

double somme(const Vec& v) { return std::accumulate(v.begin(), v.end(), 0.0); }
double produit(const Vec& a, const Vec& b) {
  double s = 0.0;
  for (std::size_t i = 0; i < a.size(); ++i) s += a[i] * b[i];
  return s;
}

struct Decharge {
  double s_o = 0.0, a_u = 1.0, t_u = 0.0, s_u = 0.0;
  Vec Ai, Ad;
  bool recharge = false;  // recouvrance figée (recharge à venir)
  Vec Rm;
  double smin = 0.0;
};

class Moteur {
 public:
  Moteur(const Piece& pc, const Phase& mp, const thermique::ConditionLimite& contact, const materiau::Parametres& p,
         const OptionsIntegrateur& o, const ConstantesOuverture& k)
      : pc_(pc), mp_(mp), contact_(contact), p_(p), o_(o), k_(k) {}

  ResultatCycles simuler(const std::vector<Segment>& segments);

 private:
  Vec zero() const { return Vec(n_, 0.0); }
  mecanique::EtatsCouches etat() const {
    return mecanique::etats_couches(pl_.T_C, pl_.M, rr_, p_, pl_.h0_mm, M_gonfl_);
  }
  void thermique_sechage(double pas, const thermique::ConditionLimite& b, const thermique::ConditionLimite& h,
                         const Vec& Rc);
  Vec recouvre(double sig, double t) const;
  void noter(double t, double u, double sig, int iseg, const Vec& Rc);
  double pas_meca(double u, double pas);
  void fluage_force(double sig, double pas);
  double pas_recharge(double u, double pas, double t, Vec& Rc);
  PhotoSegment photo(int iseg, double t, const Vec& Rc) const;

  Piece pc_;
  Phase mp_;
  thermique::ConditionLimite contact_;
  materiau::Parametres p_;
  OptionsIntegrateur o_;
  ConstantesOuverture k_;
  std::size_t n_ = 0;
  double rr_ = 0.0, A_ = 0.0, souple_ = 0.0, tau_v_ = 0.0, eD0_ = 0.0, E_ms_ = 0.0, s_s_ = 0.0;
  thermique::Plaque pl_;
  Vec eps_, ps_, q_, dM_prec_, M_gonfl_;
  double s_prec_ = 0.0, s_meca_ = 0.0, s_max_ = 0.0;
  bool charge_ = true;
  bool dech_ok_ = false;
  Decharge dech_;
  ResultatCycles R_;
};

void Moteur::thermique_sechage(double pas, const thermique::ConditionLimite& b, const thermique::ConditionLimite& h,
                               const Vec& Rc) {
  for (std::size_t i = 0; i < n_; ++i) pl_.h_mm[i] = pl_.h0_mm[i] * (1.0 - eps_[i]) + Rc[i];
  thermique::pas_implicite(pl_, b, h, pas, &p_);
  if (o_.sechage) {
    const Vec M_av = pl_.M;
    Vec tau(n_);
    for (std::size_t i = 0; i < n_; ++i) {
      const double eps_eff = std::max(eps_[i] - Rc[i] / pl_.h0_mm[i], 0.0);
      tau[i] = tau_v_ / hydrique::facteur_porosite(eps_eff, eD0_);
    }
    hydrique::secher(pl_, p_, pas, tau);
    for (std::size_t i = 0; i < n_; ++i) dM_prec_[i] = std::fabs(pl_.M[i] - M_av[i]);
  }
}

Vec Moteur::recouvre(double sig, double t) const {
  const Decharge& d = dech_;
  const double pexp = k_.p;
  Vec r(n_, 0.0);
  if (d.recharge) {  // recharge : la recouvrance accumulée se referme
    if (sig >= d.s_o || d.s_o <= d.smin) return r;
    const double x = std::log(d.s_o / std::max(sig, d.smin)) / std::log(d.s_o / d.smin);
    const double f = std::pow(x, pexp);
    for (std::size_t i = 0; i < n_; ++i) r[i] = d.Rm[i] * f;
    return r;
  }
  if (d.s_o <= s_s_) return r;
  const double x = std::log(d.s_o / std::max(sig, s_s_)) / std::log(d.s_o / s_s_);
  const double fi = std::pow(std::min(x, 1.0), pexp);
  const double fd = kww(t - d.t_u, k_.tau, k_.beta);
  for (std::size_t i = 0; i < n_; ++i) r[i] = d.Ai[i] * fi + d.Ad[i] * d.a_u * fd;
  return r;
}

void Moteur::noter(double t, double u, double sig, int iseg, const Vec& Rc) {
  R_.t_s.push_back(t);
  R_.course_mm.push_back(u);
  R_.sigma_MPa.push_back(sig);
  R_.segment.push_back(iseg);
  R_.ecrasement_mm.push_back(produit(pl_.h0_mm, eps_) - somme(Rc));
}

double Moteur::pas_meca(double u, double pas) {
  mecanique::EtatsCouches et = etat();
  if (o_.mecanosorption > 0 && s_prec_ > 0) {
    et.d_ms.resize(n_);
    for (std::size_t i = 0; i < n_; ++i)
      et.d_ms[i] = o_.mecanosorption * s_prec_ / (E_ms_ != 0.0 ? E_ms_ : std::max(et.E[i], 1e-6)) * dM_prec_[i] / 100.0;
  }
  auto r = mecanique::pas(u, pl_.h0_mm, eps_, ps_, s_prec_, et, A_, o_.k_N_mm, pas, o_.C_visc, q_);
  ps_ = std::move(r.ep);
  eps_ = std::move(r.eps);
  q_ = std::move(r.q);
  s_prec_ = r.sigma;
  s_max_ = std::max(s_max_, r.sigma);
  return r.sigma;
}

void Moteur::fluage_force(double sig, double pas) {
  const mecanique::EtatsCouches et = etat();
  const auto sy = mecanique::limite(ps_, et).v;
  for (std::size_t i = 0; i < n_; ++i) {
    double d = mecanique::EPS_REF_PAR_S * pas * std::exp(std::min((sig / std::max(sy[i], 1e-9) - 1.0) / o_.C_visc, 50.0));
    if (o_.mecanosorption > 0)
      d = d + o_.mecanosorption * sig / (E_ms_ != 0.0 ? E_ms_ : std::max(et.E[i], 1e-6)) * dM_prec_[i] / 100.0;
    d = std::min(d, 0.5 * std::max(et.eD[i] - 1e-6 - ps_[i], 0.0));
    eps_[i] = eps_[i] + d;
    ps_[i] = ps_[i] + d;
  }
}

double Moteur::pas_recharge(double u, double pas, double t, Vec& Rc) {
  mecanique::EtatsCouches et = etat();
  auto essai = [&](double s_, Vec& Rk) {
    Rk = recouvre(s_, t);
    return mecanique::pas(u + somme(Rk), pl_.h0_mm, eps_, ps_, s_meca_, et, A_, o_.k_N_mm, pas, o_.C_visc, q_);
  };
  Vec Rk;
  double lo = dech_.smin;
  const double s_hi = essai(lo, Rk).sigma;
  double hi = std::max(s_hi, lo);
  for (int j = 0; j < 60; ++j) {
    const double mid = 0.5 * (lo + hi);
    const double s_m = essai(mid, Rk).sigma;
    if (s_m > mid)
      lo = mid;
    else
      hi = mid;
    if (hi - lo < 1e-9 * (1.0 + hi)) break;
  }
  auto r = essai(0.5 * (lo + hi), Rc);
  ps_ = std::move(r.ep);
  eps_ = std::move(r.eps);
  q_ = std::move(r.q);
  const double s = r.sigma;
  s_meca_ = s_prec_ = s;
  if (s >= dech_.s_o) {
    charge_ = true;
    dech_ok_ = false;
    dech_ = Decharge{};
    s_max_ = std::max(s_max_, s);
    Rc = zero();
  }
  return s;
}

PhotoSegment Moteur::photo(int iseg, double t, const Vec& Rc) const {
  PhotoSegment ph;
  ph.segment = iseg;
  ph.t_s = t;
  ph.T_C = pl_.T_C;
  ph.M = pl_.M;
  ph.eps = eps_;
  for (std::size_t i = 0; i < n_; ++i) {
    const double h = pl_.h0_mm[i] * (1.0 - eps_[i]) + Rc[i];
    ph.h_mm.push_back(h);
    ph.rho_kg_m3.push_back(pc_.rho0 * pl_.h0_mm[i] / std::max(h, 1e-12));
  }
  return ph;
}

ResultatCycles Moteur::simuler(const std::vector<Segment>& segments) {
  verifier_segments(segments);
  n_ = o_.n_couches;
  const double dt = o_.dt_s, dt_m = o_.dt_maintien_max_s;
  A_ = pc_.aire0_mm2();
  souple_ = o_.k_N_mm > 0 ? A_ / o_.k_N_mm : 0.0;
  rr_ = pc_.rho0 / p_.rho_paroi;
  pl_ = thermique::Plaque::uniforme(pc_.e0_mm, pc_.rho0, pc_.M0_pct, pc_.T_initiale_C, n_);
  if (o_.sechage) tau_v_ = hydrique::temps_echappement_s(pc_.W0_mm, pc_.L0_mm, p_.diffusivite_vapeur_m2_s);
  eD0_ = 1.0 - p_.alpha_densification * rr_;
  if (o_.E_ms_vitreux) E_ms_ = materiau::module_elastique(p_.en_place.Es_v_MPa, rr_, p_);
  if (o_.gonflement_initial) M_gonfl_ = pl_.M;
  s_s_ = k_.F_suivi_N / A_;
  const double lam = k_.lambda, pexp = k_.p;
  eps_ = ps_ = dM_prec_ = zero();
  q_.clear();
  s_prec_ = s_meca_ = s_max_ = 0.0;
  charge_ = true;
  dech_ok_ = false;
  R_ = ResultatCycles{};
  R_.e0_mm = pc_.e0_mm;
  {
    double c = 0.0;
    for (double h : pl_.h0_mm) {
      c += h;
      R_.z0_mm.push_back(c - 0.5 * h);
    }
  }
  const Vec z = zero();
  // ---- mise en place (aucune compression) ----
  double t = mp_.nom.empty() ? 0.0 : mp_.t_debut_s;
  if (!mp_.nom.empty())
    while (t < mp_.t_fin_s() - 1e-9) {
      const double pas = std::min(dt, mp_.t_fin_s() - t);
      t += pas;
      thermique_sechage(pas, mp_.bas, mp_.haut, z);
    }
  t = 0.0;
  double u = 0.0;
  for (std::size_t is = 0; is < segments.size(); ++is) {
    const Segment& sg = segments[is];
    const int iseg = static_cast<int>(is);
    if (sg.type == Type::charge) {
      const double v = (sg.vitesse_mm_min >= 0 ? sg.vitesse_mm_min : pc_.v_mm_min) / 60.0;
      const double u_fin = sg.taux * pc_.e0_mm;
      if (u_fin <= u + 1e-12) continue;
      const double t0 = t, u0 = u, duree = (u_fin - u0) / v;
      while (t < t0 + duree - 1e-9) {
        const double pas = std::min(dt, t0 + duree - t);
        t += pas;
        u = u0 + v * (t - t0);
        Vec Rc = z;
        double s;
        if (!charge_)
          s = pas_recharge(u, pas, t, Rc);
        else
          s = pas_meca(u, pas);
        noter(t, u, s, iseg, Rc);
        thermique_sechage(pas, contact_, contact_, Rc);
      }
    } else if (sg.type == Type::maintien) {
      if (!charge_ && !dech_.recharge) {
        dech_.Rm = recouvre(dech_.s_u, t);
        dech_.smin = std::max(dech_.s_u, s_s_);
        dech_.recharge = true;
      }
      const double t0 = t, duree = sg.duree_s;
      while (t < t0 + duree - 1e-9) {
        const double pas = std::min(std::min(dt * (1.0 + (t - t0) / 2.0), dt_m), t0 + duree - t);
        t += pas;
        Vec Rc = z;
        double s;
        if (charge_)
          s = pas_meca(u, pas);
        else
          s = pas_recharge(u, pas, t, Rc);
        noter(t, u, s, iseg, Rc);
        thermique_sechage(pas, contact_, contact_, Rc);
      }
    } else if (sg.type == Type::decharge) {
      if (!charge_ && (!dech_ok_ || !dech_.recharge))
        throw std::invalid_argument("segment " + std::to_string(is + 1) + " : décharge d'une pièce déjà déchargée");
      if (!charge_) {  // recharge partielle : la recouvrance restante est intégrée à la géométrie courante
        const Vec Rr = recouvre(s_prec_, t);
        for (std::size_t i = 0; i < n_; ++i) {
          const double Rn = Rr[i] / pl_.h0_mm[i];
          eps_[i] = eps_[i] - Rn;
          ps_[i] = std::max(ps_[i] - Rn, 0.0);
        }
        charge_ = true;
        dech_ok_ = false;
        dech_ = Decharge{};
      }
      const double s_o = s_prec_;
      const double s_u = std::max(sg.force_N / A_, 0.0);
      const double r = s_o / std::max(s_max_, 1e-12);
      EtatOuverture st;
      st.u_bois_mm = produit(pl_.h0_mm, eps_);
      st.r_ouv = r;
      st.sigma_ouv_MPa = s_o;
      st.sigma_max_MPa = s_max_;
      const double g = k_.contact_log != 0.0 ? g_contact(A_, st, k_) : 1.0;
      Decharge d;
      d.s_o = s_o;
      d.Ai.resize(n_);
      d.Ad.resize(n_);
      const double fq = std::pow(std::max(r, 1e-12), k_.q - 1.0);
      for (std::size_t i = 0; i < n_; ++i) {
        const double base = lam * r * pl_.h0_mm[i] * eps_[i] * poids_humidite(pl_.M[i], k_);
        d.Ai[i] = k_.phi * g * base;
        d.Ad[i] = (1.0 - k_.phi) * base * fq;
      }
      d.a_u = s_o <= s_s_ ? 1.0
                          : std::pow(std::min(std::log(s_o / std::max(s_u, s_s_)) / std::log(s_o / s_s_), 1.0), pexp);
      s_meca_ = s_o;
      d.t_u = t;
      d.s_u = s_u;
      dech_ = d;
      dech_ok_ = true;
      charge_ = false;
      s_prec_ = s_u;
      // remontée du plateau (instantanée à l'échelle de l'essai) : points de la loi de contact (np.geomspace, 25)
      const double a = std::log10(s_o), b = std::log10(std::max(s_u, 1e-6));
      const double pas_log = (b - a) / 24.0;
      for (int j = 1; j < 25; ++j) {
        const double s_ = j == 24 ? std::max(s_u, 1e-6) : std::pow(10.0, j * pas_log + a);
        const Vec Rc = recouvre(s_, t);
        u = produit(pl_.h0_mm, eps_) - somme(Rc) + s_ * souple_;
        noter(t, u, s_, iseg, Rc);
      }
    } else if (sg.type == Type::maintien_force) {
      if (charge_)
        throw std::invalid_argument("segment " + std::to_string(is + 1) +
                                    " : « maintien_force » après une décharge seulement");
      const double t0 = t, duree = sg.duree_s;
      while (t < t0 + duree - 1e-9) {
        const double pas = std::min(std::min(dt * (1.0 + (t - t0) / 2.0), dt_m), t0 + duree - t);
        t += pas;
        fluage_force(dech_.s_u, pas);
        const Vec Rc = recouvre(dech_.s_u, t);
        u = produit(pl_.h0_mm, eps_) - somme(Rc) + dech_.s_u * souple_;
        noter(t, u, dech_.s_u, iseg, Rc);
        thermique_sechage(pas, contact_, contact_, Rc);
      }
    } else {  // sortie
      if (charge_) {  // sortie directe : décharge complète (la loi sature sous σ_s)
        std::vector<Segment> s2(segments.begin(), segments.begin() + is);
        Segment d;
        d.type = Type::decharge;
        d.force_N = 0.0;
        s2.push_back(d);
        s2.insert(s2.end(), segments.begin() + is, segments.end());
        return simuler(s2);
      }
      const double t_m = t + sg.delai_s;
      const Vec Rc = recouvre(dech_.s_u, t_m);
      R_.a_epaisseur_finale = true;
      R_.epaisseur_finale_mm = pc_.e0_mm - produit(pl_.h0_mm, eps_) + somme(Rc);
      R_.fin_segments.push_back(photo(iseg, t_m, Rc));
      return R_;
    }
    // recharge à venir : figer la recouvrance accumulée (instantanée + différée)
    if (!charge_ && dech_ok_ && !dech_.recharge && is + 1 < segments.size() &&
        segments[is + 1].type == Type::charge) {
      dech_.Rm = recouvre(dech_.s_u, t);
      dech_.smin = std::max(dech_.s_u, s_s_);
      dech_.recharge = true;
    }
    R_.fin_segments.push_back(photo(iseg, t, !charge_ ? recouvre(s_prec_, t) : z));
  }
  R_.a_epaisseur_finale = false;
  return R_;
}

}  // namespace

void verifier_segments(const std::vector<Segment>& segments) {
  for (std::size_t i = 0; i + 1 < segments.size(); ++i)
    if (segments[i].type == Type::sortie) throw std::invalid_argument("« sortie » doit être le dernier segment");
}

ResultatCycles simuler_cycles(const Piece& piece, const Phase& mise_en_place, const thermique::ConditionLimite& contact,
                              const std::vector<Segment>& segments, const materiau::Parametres& p,
                              const OptionsIntegrateur& o, const ConstantesOuverture& k) {
  Moteur m(piece, mise_en_place, contact, p, o, k);
  return m.simuler(segments);
}

}  // namespace densif::resolution
