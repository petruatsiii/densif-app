#pragma once
// Couches en série, chargement monotone sans viscosité (densif5/mecanique/couches_serie.py, E3).
#include <utility>
#include <vector>

#include "densif/mecanique/etats_couches.hpp"

namespace densif::mecanique {

// ε_i(σ) pour toutes les couches (avec la dispersion de densité éventuelle, 7 sous-populations).
std::vector<double> deformations(double sigma, const EtatsCouches& et);
// σ (MPa) et ε_i tels que Σ h0_i ε_i + σ A / k = u (dichotomie, 60 itérations). k <= 0 : presse infiniment raide.
std::pair<double, std::vector<double>> contrainte_pour_course(double u_mm, const std::vector<double>& h0_mm,
                                                              const EtatsCouches& et, double aire_mm2, double k_N_mm,
                                                              double s_max = 1e3);

}  // namespace densif::mecanique
