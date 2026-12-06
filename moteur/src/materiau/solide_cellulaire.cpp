#include "densif/materiau/solide_cellulaire.hpp"

#include <algorithm>
#include <cmath>

namespace densif::materiau {

double module_elastique(double Es_MPa, double rho_rel, const Parametres& p) {
  if (p.exposant_densite_actif) {
    const double ref = p.rho_rel_reference;
    return p.C_module * Es_MPa * std::pow(ref, 3.0) * std::pow(rho_rel / ref, p.exposant_densite);
  }
  return p.C_module * Es_MPa * std::pow(rho_rel, 3.0);
}

double contrainte_effondrement(double Es_MPa, double rho_rel, const Parametres& p, Effondrement mecanisme) {
  if (mecanisme == Effondrement::proportionnel) return p.kappa * module_elastique(Es_MPa, rho_rel, p);
  const double s_el = p.C_flambement * Es_MPa * std::pow(rho_rel, 3.0);
  const double s_pl = p.C_plastique * p.deformation_ecoulement_paroi * Es_MPa * (rho_rel * rho_rel);
  if (mecanisme == Effondrement::flambement) return s_el;
  if (mecanisme == Effondrement::plastique) return s_pl;
  return std::min(s_el, s_pl);
}

double rapport_contrainte_module(double rho_rel, const Parametres& p, Effondrement mecanisme) {
  return contrainte_effondrement(1.0, rho_rel, p, mecanisme) / module_elastique(1.0, rho_rel, p);
}

}  // namespace densif::materiau
