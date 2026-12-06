#pragma once
// Solide cellulaire (densif5/mecanique/elastique.py et effondrement.py, Gibson & Ashby 1997). MPa.
#include "densif/materiau/parametres.hpp"

namespace densif::materiau {

// E* = C_E Es ρr³, ou C_E Es ρr_ref³ (ρr/ρr_ref)^n_ρ si solide_cellulaire.exposant_densite ≠ 3.
double module_elastique(double Es_MPa, double rho_rel, const Parametres& p);
// Contrainte d'effondrement σ_c selon le mécanisme (proportionnel, flambement, plastique, minimum).
double contrainte_effondrement(double Es_MPa, double rho_rel, const Parametres& p, Effondrement mecanisme);
inline double contrainte_effondrement(double Es_MPa, double rho_rel, const Parametres& p) {
  return contrainte_effondrement(Es_MPa, rho_rel, p, p.effondrement);
}
double rapport_contrainte_module(double rho_rel, const Parametres& p, Effondrement mecanisme);

}  // namespace densif::materiau
