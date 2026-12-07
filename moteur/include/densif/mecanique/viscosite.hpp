#pragma once
// Viscosité des couches (densif5/mecanique/viscosite.py) : élasto-viscoplasticité d'Eyring, une branche (E4) ou deux
// branches en parallèle (parois visqueuses ‖ contacts élastiques, E4h–E5). Newton sur (σ, q_i = ln Δε_p,i).
#include <vector>

#include "densif/mecanique/etats_couches.hpp"

namespace densif::mecanique {

constexpr double EPS_REF_PAR_S = 1.0 / 60.0;

using Vec = std::vector<double>;

struct ValeurPente {
  Vec v, dv;
};

ValeurPente amorce_contact(const Vec& x, const Vec& delta_cl);
ValeurPente squelette(const Vec& p, const EtatsCouches& et);
// Repères du squelette de chaque couche (mêmes expressions que squelette) : fin de la partie élastique
// ε_y = σ_c (1 − δ) / E, début de la densification ε_1 = ε_D (1 − D^(−1/m)), parois en contact ε_D.
struct Reperes {
  Vec ey, e1, eD;
};
Reperes reperes_squelette(const EtatsCouches& et);
Vec module_decharge(const Vec& p, const EtatsCouches& et);
ValeurPente limite(const Vec& ep, const EtatsCouches& et);
ValeurPente contact(const Vec& eps, const EtatsCouches& et, const Vec& s_fix);
Vec fixation(const Vec& eps, const Vec& s_fix, const EtatsCouches& et, double dt_s, double tau_s);
ValeurPente seuil_parois(const Vec& ep, const EtatsCouches& et);

struct ResultatPas {
  double sigma = 0.0;
  Vec ep, eps, q, sw;
  int iterations = 0;
};

// Un pas implicite à course imposée, une branche. q0 vide : départ par défaut. Modifie et.ep_voisin si pic > 0.
ResultatPas pas(double u_mm, const Vec& h0_mm, Vec eps_prec, Vec ep_prec, double s_prec, EtatsCouches& et,
                double aire_mm2, double k_N_mm, double dt_s, double C, const Vec& q0 = {},
                double eps_ref = EPS_REF_PAR_S, int it_max = 60, double tol = 1e-10);

// Un pas implicite à course imposée, deux branches. s_fix : une valeur par couche (ou une seule).
ResultatPas pas_deux_branches(double u_mm, const Vec& h0_mm, const Vec& eps_prec, const Vec& ep_prec,
                              const Vec& sw_prec, const EtatsCouches& et, double aire_mm2, double k_N_mm, double dt_s,
                              double C, const Vec& q0 = {}, double eps_ref = EPS_REF_PAR_S, int it_max = 60,
                              double tol = 1e-10, const Vec& s_fix = {0.0});

// Un pas à contrainte imposée, deux branches (E5, décharge et ouverture). Renvoie ep, eps et sw.
ResultatPas pas_force_deux(double sig, const Vec& eps_prec, const Vec& ep_prec, const Vec& sw_prec, const Vec& s_fix,
                           const EtatsCouches& et, double dt_s, double C, double eps_ref = EPS_REF_PAR_S, int it = 60);

}  // namespace densif::mecanique
